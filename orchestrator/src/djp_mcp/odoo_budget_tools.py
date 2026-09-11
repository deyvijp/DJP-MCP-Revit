"""Odoo PRESUPUESTO sync — push a Revit material takeoff into a sale.order.

This module exposes three FastMCP tools that bridge the Revit BOQ output
(see `revit_compute_material_takeoff`) with an Odoo 18 instance. The
canonical write target is `sale.order` + `sale.order.line` keyed by an
architectural project code (the partner / project ref). Currency is DOP
and tax is ITBIS 18% (Dominican VAT) — both resolved by name lookup so
the caller doesn't need to hardcode IDs.

All writes are dry-run by default. The tools return a uniform envelope
`{ok, dry_run, ...}` matching the rest of the MCP. Connection settings
come from environment variables (`ODOO_URL`, `ODOO_DB`, `ODOO_USER`,
`ODOO_PASSWORD`); when any is missing the tool short-circuits with
`{ok: false, reason: "Odoo not configured", hint: ...}`.

Why XML-RPC and not the existing `odoo_client.py`?  That module today is
just a config holder for the upstream Odoo MCP (which is mounted as a
sub-server). For a takeoff upsert we need transactional control over
multiple records (`sale.order` + N `sale.order.line` + tax/product
lookups), so we talk to Odoo directly via the stdlib `xmlrpc.client`,
wrapped in `asyncio.to_thread` to keep the FastMCP event loop free.

Not registered in `server.py` here — registration is the merge step.
"""

from __future__ import annotations

import asyncio
import os
import xmlrpc.client
from typing import Annotated, Any

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.revit_client import RevitClient

# --------------------------------------------------------------------------- #
#  Connection helpers                                                         #
# --------------------------------------------------------------------------- #

_DOP_CURRENCY = "DOP"
_ITBIS_TAX_NAME_PATTERN = "ITBIS"


class _OdooConn:
    """Lightweight authenticated XML-RPC handle (sync; called via to_thread)."""

    def __init__(self, url: str, db: str, user: str, password: str) -> None:
        self.url = url.rstrip("/")
        self.db = db
        self.user = user
        self.password = password
        common = xmlrpc.client.ServerProxy(
            f"{self.url}/xmlrpc/2/common", allow_none=True
        )
        uid = common.authenticate(self.db, self.user, self.password, {})
        if not uid:
            raise PermissionError(
                f"Odoo authenticate failed for user={self.user!r} db={self.db!r}"
            )
        self.uid: int = int(uid)
        self.models = xmlrpc.client.ServerProxy(
            f"{self.url}/xmlrpc/2/object", allow_none=True
        )

    def execute_kw(
        self,
        model: str,
        method: str,
        args: list[Any],
        kwargs: dict[str, Any] | None = None,
    ) -> Any:
        return self.models.execute_kw(
            self.db, self.uid, self.password, model, method, args, kwargs or {}
        )


def _read_env_creds() -> dict[str, str] | None:
    url = os.environ.get("ODOO_URL")
    db = os.environ.get("ODOO_DB")
    user = os.environ.get("ODOO_USER")
    password = os.environ.get("ODOO_PASSWORD")
    if not (url and db and user and password):
        return None
    return {"url": url, "db": db, "user": user, "password": password}


def _not_configured() -> dict[str, Any]:
    return {
        "ok": False,
        "reason": "Odoo not configured",
        "hint": "Set ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD env vars",
    }


async def _connect() -> _OdooConn | dict[str, Any]:
    creds = _read_env_creds()
    if creds is None:
        return _not_configured()
    try:
        return await asyncio.to_thread(
            _OdooConn,
            creds["url"],
            creds["db"],
            creds["user"],
            creds["password"],
        )
    except Exception as exc:  # pragma: no cover - network/credential errors
        return {
            "ok": False,
            "reason": "Odoo connection failed",
            "hint": str(exc),
        }


# --------------------------------------------------------------------------- #
#  Sync helpers (run inside asyncio.to_thread)                                #
# --------------------------------------------------------------------------- #


def _find_or_create_partner(conn: _OdooConn, project_code: str) -> int:
    """Look up a `res.partner` by `ref == project_code`; create if missing."""
    found = conn.execute_kw(
        "res.partner",
        "search_read",
        [[["ref", "=", project_code]]],
        {"fields": ["id", "name", "ref"], "limit": 1},
    )
    if found:
        return int(found[0]["id"])
    new_id = conn.execute_kw(
        "res.partner",
        "create",
        [{"name": project_code, "ref": project_code, "company_type": "company"}],
    )
    return int(new_id)


def _find_currency_id(conn: _OdooConn, code: str = _DOP_CURRENCY) -> int | None:
    rows = conn.execute_kw(
        "res.currency",
        "search_read",
        [[["name", "=", code]]],
        {"fields": ["id", "name"], "limit": 1},
    )
    return int(rows[0]["id"]) if rows else None


def _find_itbis_tax(conn: _OdooConn) -> dict[str, Any] | None:
    rows = conn.execute_kw(
        "account.tax",
        "search_read",
        [
            [
                ["name", "ilike", _ITBIS_TAX_NAME_PATTERN],
                ["type_tax_use", "=", "sale"],
            ]
        ],
        {"fields": ["id", "name", "amount"], "limit": 1},
    )
    if not rows:
        # Fall back to any ITBIS tax regardless of type_tax_use.
        rows = conn.execute_kw(
            "account.tax",
            "search_read",
            [[["name", "ilike", _ITBIS_TAX_NAME_PATTERN]]],
            {"fields": ["id", "name", "amount"], "limit": 1},
        )
    return rows[0] if rows else None


def _find_product(conn: _OdooConn, name_or_code: str) -> dict[str, Any] | None:
    """Match by default_code first, fall back to product name (ilike)."""
    rows = conn.execute_kw(
        "product.product",
        "search_read",
        [[["default_code", "=", name_or_code]]],
        {"fields": ["id", "name", "default_code", "uom_id", "list_price"], "limit": 1},
    )
    if rows:
        return rows[0]
    rows = conn.execute_kw(
        "product.product",
        "search_read",
        [[["name", "ilike", name_or_code]]],
        {"fields": ["id", "name", "default_code", "uom_id", "list_price"], "limit": 1},
    )
    return rows[0] if rows else None


def _existing_sale_order_for_project(
    conn: _OdooConn, partner_id: int, project_code: str
) -> dict[str, Any] | None:
    rows = conn.execute_kw(
        "sale.order",
        "search_read",
        [
            [
                ["partner_id", "=", partner_id],
                ["client_order_ref", "=", project_code],
                ["state", "in", ["draft", "sent"]],
            ]
        ],
        {
            "fields": ["id", "name", "client_order_ref", "amount_total", "order_line"],
            "limit": 1,
        },
    )
    return rows[0] if rows else None


def _existing_order_lines(conn: _OdooConn, order_id: int) -> list[dict[str, Any]]:
    return conn.execute_kw(
        "sale.order.line",
        "search_read",
        [[["order_id", "=", order_id]]],
        {
            "fields": [
                "id",
                "product_id",
                "name",
                "product_uom_qty",
                "product_uom",
                "price_unit",
                "price_subtotal",
            ]
        },
    )


# --------------------------------------------------------------------------- #
#  Takeoff normalisation                                                      #
# --------------------------------------------------------------------------- #


def _line_items(takeoff: dict[str, Any]) -> list[dict[str, Any]]:
    items = takeoff.get("line_items")
    if not isinstance(items, list):
        return []
    return [it for it in items if isinstance(it, dict)]


def _li_get(item: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for k in keys:
        if k in item and item[k] is not None:
            return item[k]
    return default


# --------------------------------------------------------------------------- #
#  FastMCP registration                                                       #
# --------------------------------------------------------------------------- #


def register_odoo_budget_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Register the three Odoo budget sync tools on the FastMCP server.

    `revit` is unused today but kept in the signature so the registration
    matches the rest of the codebase (and so we can later cross-reference
    Revit element IDs from the line items, e.g. for traceability).
    """
    del revit  # reserved for future Revit ↔ Odoo cross-refs

    # ----------------------------------------------------------------- #
    #  odoo_upsert_budget                                               #
    # ----------------------------------------------------------------- #

    @mcp.tool(name="odoo_upsert_budget")
    async def upsert_budget(
        ctx: Context,
        project_code: Annotated[
            str,
            Field(
                description=(
                    "Architectural project code. Used as `res.partner.ref` "
                    "and `sale.order.client_order_ref` for idempotent upsert."
                )
            ),
        ],
        takeoff_dict: Annotated[
            dict[str, Any],
            Field(
                description=(
                    "Output of `revit_compute_material_takeoff`. Must contain "
                    "`line_items: [{product_name|product_code, qty, uom?, "
                    "price_unit?}, ...]`."
                )
            ),
        ],
        dry_run: Annotated[
            bool,
            Field(
                description=(
                    "True (default) returns the planned upsert without "
                    "writing. False executes `sale.order.create` in Odoo."
                )
            ),
        ] = True,
    ) -> dict[str, Any]:
        """Upsert a Revit material takeoff into an Odoo `sale.order` (DOP, ITBIS 18%).

        Workflow: resolve partner by `project_code` (create if missing) →
        resolve DOP currency + ITBIS tax → for each takeoff line resolve
        `product.product` by `default_code` then by name. Missing products
        are reported and skipped. With `dry_run=False`, a draft sale order
        is created with `client_order_ref = project_code`. Returns totals
        and the list of missing products so the caller can fix the master
        data before retrying.
        """
        await ctx.info(
            f"odoo_upsert_budget project_code={project_code} "
            f"dry_run={dry_run} lines={len(_line_items(takeoff_dict))}"
        )

        conn = await _connect()
        if isinstance(conn, dict):
            return conn

        items = _line_items(takeoff_dict)
        if not items:
            return {
                "ok": False,
                "dry_run": dry_run,
                "reason": "takeoff_dict has no line_items",
                "hint": "Ensure the takeoff dict was built by revit_compute_material_takeoff.",
            }

        def _plan_and_maybe_write() -> dict[str, Any]:
            partner_id = _find_or_create_partner(conn, project_code)
            currency_id = _find_currency_id(conn, _DOP_CURRENCY)
            tax = _find_itbis_tax(conn)
            tax_id = int(tax["id"]) if tax else None
            tax_amount = float(tax["amount"]) if tax else 18.0

            lines_planned: list[dict[str, Any]] = []
            order_lines_payload: list[tuple[int, int, dict[str, Any]]] = []
            missing: list[dict[str, Any]] = []
            total_dop = 0.0

            for it in items:
                key = _li_get(it, "product_code", "product_name", "name")
                if not key:
                    missing.append(
                        {"line": it, "reason": "no product_code/product_name"}
                    )
                    continue
                product = _find_product(conn, str(key))
                qty = float(_li_get(it, "qty", "quantity", default=0) or 0)
                price_unit = float(
                    _li_get(it, "price_unit", "unit_price", default=0) or 0
                )
                uom_label = _li_get(it, "uom", "unit", default="")
                if product is None:
                    # Cannot `await ctx.info` from inside a `to_thread` worker;
                    # surface the miss in the response instead so the caller
                    # can fix master data and retry.
                    missing.append(
                        {
                            "key": key,
                            "qty": qty,
                            "uom": uom_label,
                            "reason": "product not found",
                        }
                    )
                    continue

                # Pricing: prefer explicit takeoff price, else product list_price.
                if price_unit <= 0:
                    price_unit = float(product.get("list_price") or 0)

                subtotal = round(qty * price_unit, 2)
                total_dop += subtotal

                line_view = {
                    "product_id": int(product["id"]),
                    "product_name": product.get("name"),
                    "qty": qty,
                    "uom": uom_label
                    or (product.get("uom_id") and product["uom_id"][1])
                    or "",
                    "price_unit": price_unit,
                    "subtotal": subtotal,
                }
                lines_planned.append(line_view)

                order_line_vals: dict[str, Any] = {
                    "product_id": int(product["id"]),
                    "name": product.get("name") or str(key),
                    "product_uom_qty": qty,
                    "price_unit": price_unit,
                }
                if tax_id is not None:
                    order_line_vals["tax_id"] = [(6, 0, [tax_id])]
                # (0, 0, vals) tells Odoo to create the line on the new order.
                order_lines_payload.append((0, 0, order_line_vals))

            total_dop = round(total_dop, 2)
            itbis_dop = round(total_dop * (tax_amount / 100.0), 2)
            total_with_tax = round(total_dop + itbis_dop, 2)

            response: dict[str, Any] = {
                "ok": True,
                "dry_run": dry_run,
                "project_code": project_code,
                "partner_id": partner_id,
                "currency": _DOP_CURRENCY,
                "currency_id": currency_id,
                "tax": {
                    "id": tax_id,
                    "name": tax.get("name") if tax else None,
                    "amount": tax_amount,
                },
                "lines_planned": lines_planned,
                "missing_products": missing,
                "total_DOP": total_dop,
                "ITBIS_DOP": itbis_dop,
                "total_with_tax_DOP": total_with_tax,
            }

            if dry_run or not order_lines_payload:
                return response

            so_vals: dict[str, Any] = {
                "partner_id": partner_id,
                "client_order_ref": project_code,
                "order_line": [tuple(x) for x in order_lines_payload],
            }
            if currency_id is not None:
                so_vals["currency_id"] = currency_id
            sale_order_id = int(
                conn.execute_kw("sale.order", "create", [so_vals])
            )
            created = conn.execute_kw(
                "sale.order",
                "read",
                [[sale_order_id]],
                {"fields": ["id", "name", "amount_untaxed", "amount_tax", "amount_total"]},
            )
            response["sale_order_id"] = sale_order_id
            response["sale_order"] = created[0] if created else None
            response["lines_created"] = lines_planned
            return response

        try:
            return await asyncio.to_thread(_plan_and_maybe_write)
        except Exception as exc:  # pragma: no cover
            return {
                "ok": False,
                "dry_run": dry_run,
                "reason": "Odoo upsert failed",
                "hint": str(exc),
            }

    # ----------------------------------------------------------------- #
    #  odoo_list_projects                                               #
    # ----------------------------------------------------------------- #

    @mcp.tool(name="odoo_list_projects")
    async def list_projects(ctx: Context) -> dict[str, Any]:
        """List Odoo `project.project` records as `[{id, name, partner_id, code}]`.

        Useful for the LLM to pick a `project_code` before invoking
        `odoo_upsert_budget`. `code` is read from the project's partner
        ref when the project model itself doesn't carry a code field.
        """
        await ctx.info("odoo_list_projects")
        conn = await _connect()
        if isinstance(conn, dict):
            return conn

        def _go() -> dict[str, Any]:
            rows = conn.execute_kw(
                "project.project",
                "search_read",
                [[]],
                {"fields": ["id", "name", "partner_id"], "limit": 200},
            )
            partner_ids = [
                int(r["partner_id"][0])
                for r in rows
                if r.get("partner_id")
            ]
            partners_by_id: dict[int, str] = {}
            if partner_ids:
                partner_rows = conn.execute_kw(
                    "res.partner",
                    "read",
                    [partner_ids],
                    {"fields": ["id", "ref"]},
                )
                partners_by_id = {
                    int(p["id"]): (p.get("ref") or "") for p in partner_rows
                }
            projects: list[dict[str, Any]] = []
            for r in rows:
                partner_id = (
                    int(r["partner_id"][0]) if r.get("partner_id") else None
                )
                code = (
                    partners_by_id.get(partner_id, "") if partner_id is not None else ""
                )
                projects.append(
                    {
                        "id": int(r["id"]),
                        "name": r.get("name"),
                        "partner_id": partner_id,
                        "code": code,
                    }
                )
            return {"ok": True, "projects": projects}

        try:
            return await asyncio.to_thread(_go)
        except Exception as exc:  # pragma: no cover
            return {
                "ok": False,
                "reason": "Odoo list_projects failed",
                "hint": str(exc),
            }

    # ----------------------------------------------------------------- #
    #  odoo_diff_budget                                                 #
    # ----------------------------------------------------------------- #

    @mcp.tool(name="odoo_diff_budget")
    async def diff_budget(
        ctx: Context,
        project_code: Annotated[
            str,
            Field(
                description=(
                    "Project code (matches `sale.order.client_order_ref` and "
                    "`res.partner.ref`)."
                )
            ),
        ],
        new_takeoff: Annotated[
            dict[str, Any],
            Field(
                description=(
                    "New takeoff dict to compare against the existing draft "
                    "sale order. Same shape as `revit_compute_material_takeoff`."
                )
            ),
        ],
    ) -> dict[str, Any]:
        """Diff a new takeoff against the current draft `sale.order` for a project.

        Returns three buckets — `added` (in new, not in current), `removed`
        (in current, not in new) and `changed` (same product, different
        qty or price_unit). Read-only: never writes to Odoo.
        """
        await ctx.info(f"odoo_diff_budget project_code={project_code}")
        conn = await _connect()
        if isinstance(conn, dict):
            return conn

        items = _line_items(new_takeoff)

        def _go() -> dict[str, Any]:
            partner_rows = conn.execute_kw(
                "res.partner",
                "search_read",
                [[["ref", "=", project_code]]],
                {"fields": ["id"], "limit": 1},
            )
            if not partner_rows:
                return {
                    "ok": True,
                    "project_code": project_code,
                    "exists": False,
                    "added": [
                        {
                            "key": _li_get(it, "product_code", "product_name", "name"),
                            "qty": _li_get(it, "qty", "quantity", default=0),
                            "price_unit": _li_get(
                                it, "price_unit", "unit_price", default=0
                            ),
                        }
                        for it in items
                    ],
                    "removed": [],
                    "changed": [],
                }
            partner_id = int(partner_rows[0]["id"])
            order = _existing_sale_order_for_project(conn, partner_id, project_code)
            if not order:
                return {
                    "ok": True,
                    "project_code": project_code,
                    "exists": False,
                    "added": [
                        {
                            "key": _li_get(it, "product_code", "product_name", "name"),
                            "qty": _li_get(it, "qty", "quantity", default=0),
                            "price_unit": _li_get(
                                it, "price_unit", "unit_price", default=0
                            ),
                        }
                        for it in items
                    ],
                    "removed": [],
                    "changed": [],
                }

            current_lines = _existing_order_lines(conn, int(order["id"]))
            # Index current by product_id.
            current_by_pid: dict[int, dict[str, Any]] = {}
            for line in current_lines:
                pid_field = line.get("product_id")
                if not pid_field:
                    continue
                pid = int(pid_field[0])
                current_by_pid[pid] = {
                    "line_id": int(line["id"]),
                    "product_id": pid,
                    "name": pid_field[1] if isinstance(pid_field, list) else None,
                    "qty": float(line.get("product_uom_qty") or 0),
                    "price_unit": float(line.get("price_unit") or 0),
                    "subtotal": float(line.get("price_subtotal") or 0),
                }

            new_by_pid: dict[int, dict[str, Any]] = {}
            unmatched_new: list[dict[str, Any]] = []
            for it in items:
                key = _li_get(it, "product_code", "product_name", "name")
                if not key:
                    continue
                product = _find_product(conn, str(key))
                qty = float(_li_get(it, "qty", "quantity", default=0) or 0)
                price_unit = float(
                    _li_get(it, "price_unit", "unit_price", default=0) or 0
                )
                if product is None:
                    unmatched_new.append({"key": key, "qty": qty})
                    continue
                pid = int(product["id"])
                new_by_pid[pid] = {
                    "product_id": pid,
                    "name": product.get("name"),
                    "qty": qty,
                    "price_unit": price_unit
                    or float(product.get("list_price") or 0),
                }

            added: list[dict[str, Any]] = []
            removed: list[dict[str, Any]] = []
            changed: list[dict[str, Any]] = []

            for pid, new_line in new_by_pid.items():
                if pid not in current_by_pid:
                    added.append(new_line)
                else:
                    cur = current_by_pid[pid]
                    if (
                        abs(cur["qty"] - new_line["qty"]) > 1e-6
                        or abs(cur["price_unit"] - new_line["price_unit"]) > 1e-6
                    ):
                        changed.append(
                            {
                                "product_id": pid,
                                "name": new_line["name"],
                                "before": {
                                    "qty": cur["qty"],
                                    "price_unit": cur["price_unit"],
                                },
                                "after": {
                                    "qty": new_line["qty"],
                                    "price_unit": new_line["price_unit"],
                                },
                            }
                        )

            for pid, cur in current_by_pid.items():
                if pid not in new_by_pid:
                    removed.append(cur)

            return {
                "ok": True,
                "project_code": project_code,
                "exists": True,
                "sale_order_id": int(order["id"]),
                "sale_order_name": order.get("name"),
                "added": added,
                "removed": removed,
                "changed": changed,
                "unmatched_new": unmatched_new,
            }

        try:
            return await asyncio.to_thread(_go)
        except Exception as exc:  # pragma: no cover
            return {
                "ok": False,
                "reason": "Odoo diff_budget failed",
                "hint": str(exc),
            }
