"""FastMCP primitives — high-level architectural tools.

Each primitive wraps the deterministic layout engine (`layout_engine.py`) and
either (a) previews the plan (dry-run, default) or (b) executes it via batch
commands to the Revit plugin.

The engine encapsulates all the "architect reasoning" we learned in chat:
wet-wall principle, door opens outward on bathrooms, R-007 min widths,
Neufert clearances, etc. The LLM uses these tools instead of orchestrating
15+ low-level calls.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from fastmcp import Context, FastMCP
from pydantic import Field

from djp_mcp.bsp_layout import RoomRequest, plan_house
from djp_mcp.layout_engine import (
    Bbox2D,
    LayoutPlan,
    plan_bathroom,
    plan_bedroom,
)
from djp_mcp.revit_client import RevitClient


def _error_dict(exc: Exception) -> dict[str, Any]:
    return {"ok": False, "reason": type(exc).__name__, "hint": str(exc)}


def register_primitive_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """High-level 'create bathroom / bedroom / kitchen' tools."""

    @mcp.tool(name="revit_propose_bathroom")
    async def propose_bathroom(
        ctx: Context,
        x_min: Annotated[float, Field(description="Bathroom bbox x_min (m).")],
        y_min: Annotated[float, Field(description="Bathroom bbox y_min (m).")],
        x_max: Annotated[float, Field(description="Bathroom bbox x_max (m).")],
        y_max: Annotated[float, Field(description="Bathroom bbox y_max (m).")],
        entry_side: Annotated[
            Literal["north", "south", "east", "west"],
            Field(description="Cardinal side the entry door is on."),
        ] = "south",
        country: Annotated[
            str,
            Field(description="ISO country for normativas (RD default)."),
        ] = "RD",
        variant: Annotated[
            Literal["completo", "medio"],
            Field(description="completo = WC+lavabo+ducha; medio = WC+lavabo."),
        ] = "completo",
        height_m: Annotated[
            float, Field(gt=0, description="Wall height (m).")
        ] = 2.7,
        wall_type_perimeter: Annotated[
            str, Field(description="Revit wall type for perimeter (15CM bloque).")
        ] = "15CM",
        wall_type_partition: Annotated[
            str, Field(description="Revit wall type for interior partitions (drywall).")
        ] = "Partición con capa de yeso",
    ) -> dict[str, Any]:
        """Plan a bathroom using wet-wall + functional-order principles.

        **DRY-RUN PREVIEW ONLY — this tool never writes to Revit.**
        To commit the proposal, pass the same arguments to
        `revit_apply_bathroom` (which re-plans deterministically and executes).

        Produces a **preview** (no writes) of:
        - 4 perimeter walls
        - Partition wall for shower stall
        - Door (opens outward, R-007 width)
        - Window (on facade wall opposite to wet wall, sill 1.60 m)
        - Fixtures: shower in corner, toilet centered, lavabo near door
        - RoomTag position in clear zone
        - Clearance violations (if any)
        - Score 0-100

        Each element has a `why_here` field explaining the design decision.

        Example:
            revit_propose_bathroom(x_min=0, y_min=0, x_max=2.4, y_max=3.0,
                                   entry_side="south", variant="completo")
            # Inspect plan.violations / plan.score, then:
            revit_apply_bathroom(x_min=0, y_min=0, x_max=2.4, y_max=3.0,
                                 entry_side="south", variant="completo",
                                 level_name="Nivel 2", name="Baño Master")
        """
        await ctx.info(
            f"revit_propose_bathroom bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"entry={entry_side} variant={variant}"
        )
        try:
            plan = plan_bathroom(
                Bbox2D(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max),
                entry_side=entry_side,
                country=country,
                variant=variant,
                height_m=height_m,
                wall_type_perimeter=wall_type_perimeter,
                wall_type_partition=wall_type_partition,
            )
            return {"ok": True, "plan": plan.to_dict()}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_apply_bathroom")
    async def apply_bathroom(
        ctx: Context,
        x_min: Annotated[float, Field(description="Bathroom bbox x_min (m). Same as propose.")],
        y_min: Annotated[float, Field(description="Bathroom bbox y_min (m). Same as propose.")],
        x_max: Annotated[float, Field(description="Bathroom bbox x_max (m). Same as propose.")],
        y_max: Annotated[float, Field(description="Bathroom bbox y_max (m). Same as propose.")],
        entry_side: Annotated[
            Literal["north", "south", "east", "west"],
            Field(description="Cardinal side the entry door is on."),
        ] = "south",
        country: Annotated[
            str,
            Field(description="ISO country for normativas (RD default)."),
        ] = "RD",
        variant: Annotated[
            Literal["completo", "medio"],
            Field(description="completo = WC+lavabo+ducha; medio = WC+lavabo."),
        ] = "completo",
        height_m: Annotated[
            float, Field(gt=0, description="Wall height (m).")
        ] = 2.7,
        wall_type_perimeter: Annotated[
            str,
            Field(description="Revit wall type for perimeter (15CM bloque)."),
        ] = "15CM",
        wall_type_partition: Annotated[
            str,
            Field(description="Revit wall type for interior partitions (drywall)."),
        ] = "Partición con capa de yeso",
        level_name: Annotated[
            str, Field(description="Revit Level to build on.")
        ] = "Nivel 2",
        name: Annotated[
            str, Field(description="Room name for the bathroom.")
        ] = "Baño",
    ) -> dict[str, Any]:
        """Plan + execute a bathroom in ONE call.

        Sequence (atomic per-step, not per-whole):
        1. Re-plan (deterministic, same as `revit_propose_bathroom`).
        2. `Batch.CreateWalls` — 4 perimeter walls (15CM) + partition stall.
        3. `Modify.AllowWallJoin` on each perimeter wall to mitre corners.
        4. `Architecture.CreateDoor` + `Modify.FlipElement` (outward swing).
        5. `Architecture.PlaceFamilyInstance` x3 (ducha, inodoro, lavabo)
           picking types via `Query.ListFamilySymbols` lookup.
        6. `Architecture.PlaceFamilyInstance` for window on facade wall.
        7. `Architecture.CreateRoom` at the clear-zone tag position.
        8. (Optional) `Annotation.CreateLinearDimension` x2 for overall dims.

        Returns all created element ids + final plan for verification.
        """
        await ctx.info(
            f"revit_apply_bathroom bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"entry={entry_side} variant={variant} level={level_name}"
        )

        try:
            plan = plan_bathroom(
                Bbox2D(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max),
                entry_side=entry_side,
                country=country,
                variant=variant,
                height_m=height_m,
                wall_type_perimeter=wall_type_perimeter,
                wall_type_partition=wall_type_partition,
            )
        except Exception as exc:
            return _error_dict(exc)

        if any(v.severity == "error" for v in plan.violations):
            return {
                "ok": False,
                "reason": "plan has errors",
                "violations": [{"code": v.code, "message": v.message} for v in plan.violations],
            }

        created: dict[str, Any] = {
            "walls": [],
            "partition_walls": [],
            "door": None,
            "fixtures": [],
            "window": None,
            "room": None,
        }
        wall_role_to_id: dict[str, int] = {}

        # ── 1. Perimeter walls (Batch, atomic) + partitions.
        wall_specs = []
        for w in plan.perimeter_walls:
            wall_specs.append(
                {
                    "start": {"x": w.start.x, "y": w.start.y},
                    "end": {"x": w.end.x, "y": w.end.y},
                    "height_m": height_m,
                    "level_name": level_name,
                    "wall_type_name": w.wall_type,
                }
            )

        try:
            batch_res = await revit.call(
                "Batch.CreateWalls",
                {"walls": wall_specs, "stop_on_error": True, "dry_run": False,
                 "allow_corner_join": True},
            )
        except Exception as exc:
            return _error_dict(exc)

        for idx, result in enumerate(batch_res.get("results", [])):
            if result.get("ok"):
                role = plan.perimeter_walls[idx].role
                wid = result["element_id"]
                wall_role_to_id[role] = wid
                created["walls"].append({"role": role, "id": wid})

        # Partitions (stall ducha) — individual because batch does disallow-join.
        for partw in plan.partition_walls:
            try:
                res = await revit.call(
                    "Architecture.CreateWall",
                    {
                        "start": {"x": partw.start.x, "y": partw.start.y},
                        "end": {"x": partw.end.x, "y": partw.end.y},
                        "height_m": height_m,
                        "level_name": level_name,
                        "wall_type_name": partw.wall_type,
                        "dry_run": False,
                    },
                )
                created["partition_walls"].append({"role": partw.role, "id": res["element_id"]})
            except Exception as exc:
                return {**_error_dict(exc), "partial_created": created}

        # ── 2. Door + flip.
        door_opening = next((o for o in plan.openings if o.kind == "door"), None)
        if door_opening is not None:
            host_id = wall_role_to_id.get(door_opening.host_wall_role)
            if host_id is None:
                return {
                    "ok": False,
                    "reason": f"host wall role {door_opening.host_wall_role} missing",
                }
            try:
                door_res = await revit.call(
                    "Architecture.CreateDoor",
                    {
                        "wall_id": host_id,
                        "offset_m": door_opening.offset_from_wall_start_m,
                        "type_name": door_opening.type_hint,
                        "dry_run": False,
                    },
                )
                door_id = door_res["element_id"]
                created["door"] = {"id": door_id, "wall_id": host_id}

                if door_opening.flip_facing:
                    await revit.call(
                        "Modify.FlipElement",
                        {"element_id": door_id, "axis": "facing", "dry_run": False},
                    )
            except Exception as exc:
                return {**_error_dict(exc), "partial_created": created}

        # ── 3. Fixtures.
        family_cache: dict[str, int] = {}

        async def _symbol_id_for(family_hint: str, category: str) -> int | None:
            """Find the first FamilySymbol whose family_name contains the hint."""
            key = f"{category}:{family_hint}"
            if key in family_cache:
                return family_cache[key]
            try:
                r = await revit.call(
                    "Query.ListFamilySymbols", {"category": category}
                )
            except Exception:
                return None
            hint_lower = family_hint.lower()
            for sym in r.get("symbols", []):
                fname = (sym.get("family_name") or "").lower()
                if hint_lower in fname:
                    family_cache[key] = sym["id"]
                    return sym["id"]
            return None

        for fx in plan.fixtures:
            sym_id = await _symbol_id_for(fx.family_hint, "OST_PlumbingFixtures")
            if sym_id is None:
                created["fixtures"].append(
                    {"name": fx.name, "ok": False, "reason": f"family '{fx.family_hint}' not found"}
                )
                continue
            try:
                res = await revit.call(
                    "Architecture.PlaceFamilyInstance",
                    {
                        "type_id": sym_id,
                        "x": fx.center.x,
                        "y": fx.center.y,
                        "rotation_deg": fx.rotation_deg,
                        "level_name": level_name,
                        "dry_run": False,
                    },
                )
                created["fixtures"].append(
                    {"name": fx.name, "ok": True, "id": res["element_id"]}
                )
            except Exception as exc:
                created["fixtures"].append(
                    {"name": fx.name, "ok": False, "reason": str(exc)}
                )

        # ── 4. Window.
        window_opening = next((o for o in plan.openings if o.kind == "window"), None)
        if window_opening is not None:
            host_id = wall_role_to_id.get(window_opening.host_wall_role)
            if host_id is not None:
                win_sym = await _symbol_id_for("ventana simple con contraventana", "OST_Windows")
                if win_sym is None:
                    win_sym = await _symbol_id_for("ventana simple", "OST_Windows")
                if win_sym is not None:
                    # Host wall start: we need the actual start of the perimeter wall.
                    role = window_opening.host_wall_role
                    wall_spec = next(
                        (w for w in plan.perimeter_walls if w.role == role),
                        None,
                    )
                    if wall_spec is not None:
                        # Window x,y: place at the midpoint of the wall along its length.
                        dx = wall_spec.end.x - wall_spec.start.x
                        dy = wall_spec.end.y - wall_spec.start.y
                        length = (dx * dx + dy * dy) ** 0.5
                        t = window_opening.offset_from_wall_start_m / length if length > 0 else 0.5
                        wx = wall_spec.start.x + dx * t
                        wy = wall_spec.start.y + dy * t
                        try:
                            res = await revit.call(
                                "Architecture.PlaceFamilyInstance",
                                {
                                    "type_id": win_sym,
                                    "x": wx,
                                    "y": wy,
                                    "host_wall_id": host_id,
                                    "sill_height_m": window_opening.sill_height_m,
                                    "level_name": level_name,
                                    "dry_run": False,
                                },
                            )
                            created["window"] = {"id": res["element_id"]}
                        except Exception as exc:
                            created["window"] = {"ok": False, "reason": str(exc)}

        # ── 5. Room + tag.
        if plan.room_tag_position:
            try:
                room_res = await revit.call(
                    "Architecture.CreateRoom",
                    {
                        "name": name,
                        "x": plan.room_tag_position.x,
                        "y": plan.room_tag_position.y,
                        "level_name": level_name,
                        "dry_run": False,
                    },
                )
                created["room"] = {
                    "id": room_res.get("room_id"),
                    "tag_id": room_res.get("tag_id"),
                }
            except Exception as exc:
                created["room"] = {"ok": False, "reason": str(exc)}

        return {
            "ok": True,
            "created": created,
            "plan_summary": {
                "score": plan.score,
                "violations": [
                    {"code": v.code, "message": v.message, "severity": v.severity}
                    for v in plan.violations
                ],
                "notes": plan.notes,
            },
        }


def register_bedroom_tools(mcp: FastMCP, revit: RevitClient) -> None:
    """Bedroom primitives — propose + apply.

    Skills enforced:
    - Cabecera on solid wall, opposite to entry side.
    - Nightstands flanking bed (Neufert).
    - Closet empotrado on lateral wall, at corner opposite to cabecera
      (so door-on-entry hides the closet when opened).
    - Window on perpendicular wall (not over bed).
    - Door offset from closet-side corner (hinge on closet wall).
    """

    @mcp.tool(name="revit_propose_bedroom")
    async def propose_bedroom(
        ctx: Context,
        x_min: Annotated[float, Field(description="Bedroom bbox x_min (m).")],
        y_min: Annotated[float, Field(description="Bedroom bbox y_min (m).")],
        x_max: Annotated[float, Field(description="Bedroom bbox x_max (m).")],
        y_max: Annotated[float, Field(description="Bedroom bbox y_max (m).")],
        entry_side: Annotated[
            Literal["north", "south", "east", "west"],
            Field(description="Cardinal side where the entry door is."),
        ] = "south",
        is_principal: Annotated[
            bool,
            Field(description="True = master bedroom (king bed, larger min area)."),
        ] = True,
        bed_size: Annotated[
            Literal["king", "queen", "single"],
            Field(description="Bed size hint; drives clearances and min room area."),
        ] = "king",
        with_closet: Annotated[
            bool, Field(description="Include empotrado closet partitions.")
        ] = True,
        country: Annotated[
            str,
            Field(description="ISO country for normativas (RD default)."),
        ] = "RD",
        height_m: Annotated[
            float, Field(gt=0, description="Wall height (m).")
        ] = 2.7,
    ) -> dict[str, Any]:
        """Plan a bedroom (preview only — no Revit writes).

        **DRY-RUN PREVIEW ONLY — this tool never writes to Revit.**
        To commit the proposal, pass the same arguments to
        `revit_apply_bedroom` (which re-plans deterministically and executes).

        Returns a LayoutPlan with cabecera wall, bed centered, flanking
        nightstands, window opposite cabecera, door on entry wall, closet
        L-shape on lateral. Each element has `why_here` justification.

        Example:
            revit_propose_bedroom(x_min=0, y_min=0, x_max=4.0, y_max=3.5,
                                  entry_side="south", is_principal=True,
                                  bed_size="king")
            # Inspect plan.violations / plan.score, then:
            revit_apply_bedroom(x_min=0, y_min=0, x_max=4.0, y_max=3.5,
                                entry_side="south", is_principal=True,
                                bed_size="king", level_name="Nivel 2",
                                name="Dormitorio Principal")
        """
        await ctx.info(
            f"revit_propose_bedroom bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"entry={entry_side} is_principal={is_principal} bed={bed_size}"
        )
        try:
            plan = plan_bedroom(
                Bbox2D(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max),
                entry_side=entry_side,
                country=country,
                is_principal=is_principal,
                bed_size=bed_size,
                with_closet=with_closet,
                height_m=height_m,
            )
            return {"ok": True, "plan": plan.to_dict()}
        except Exception as exc:
            return _error_dict(exc)

    @mcp.tool(name="revit_apply_bedroom")
    async def apply_bedroom(
        ctx: Context,
        x_min: Annotated[float, Field(description="Bedroom bbox x_min (m). Same as propose.")],
        y_min: Annotated[float, Field(description="Bedroom bbox y_min (m). Same as propose.")],
        x_max: Annotated[float, Field(description="Bedroom bbox x_max (m). Same as propose.")],
        y_max: Annotated[float, Field(description="Bedroom bbox y_max (m). Same as propose.")],
        entry_side: Annotated[
            Literal["north", "south", "east", "west"],
            Field(description="Cardinal side where the entry door is."),
        ] = "south",
        is_principal: Annotated[
            bool,
            Field(description="True = master bedroom (king bed, larger min area)."),
        ] = True,
        bed_size: Annotated[
            Literal["king", "queen", "single"],
            Field(description="Bed size hint; drives clearances and min room area."),
        ] = "king",
        with_closet: Annotated[
            bool,
            Field(description="Include empotrado closet partitions."),
        ] = True,
        country: Annotated[
            str,
            Field(description="ISO country for normativas (RD default)."),
        ] = "RD",
        height_m: Annotated[
            float, Field(gt=0, description="Wall height (m).")
        ] = 2.7,
        level_name: Annotated[
            str, Field(description="Revit Level to build on.")
        ] = "Nivel 2",
        name: Annotated[
            str, Field(description="Room name for the bedroom.")
        ] = "Dormitorio",
    ) -> dict[str, Any]:
        """Plan + execute a bedroom. Uses Batch.CreateWalls + AllowWallJoin,
        places bed, nightstands, door (with optional flip), window, room tag.
        """
        await ctx.info(
            f"revit_apply_bedroom bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"entry={entry_side} is_principal={is_principal}"
        )
        try:
            plan = plan_bedroom(
                Bbox2D(x_min, y_min, x_max, y_max),
                entry_side=entry_side,
                country=country,
                is_principal=is_principal,
                bed_size=bed_size,
                with_closet=with_closet,
                height_m=height_m,
            )
        except Exception as exc:
            return _error_dict(exc)

        if any(v.severity == "error" for v in plan.violations):
            return {
                "ok": False,
                "reason": "plan has errors",
                "violations": [
                    {"code": v.code, "message": v.message} for v in plan.violations
                ],
            }

        return await _execute_plan(
            plan, revit, level_name=level_name, name=name, height_m=height_m,
            furniture_category="OST_Furniture",
        )


async def _execute_plan(
    plan: LayoutPlan,
    revit: RevitClient,
    *,
    level_name: str,
    name: str,
    height_m: float,
    furniture_category: str = "OST_PlumbingFixtures",
) -> dict[str, Any]:
    """Shared executor: perimeter walls (batch + join) → partitions → door (+flip)
    → fixtures → window → room tag. Used by both bathroom and bedroom apply tools.
    """
    created: dict[str, Any] = {
        "walls": [], "partition_walls": [], "door": None,
        "fixtures": [], "window": None, "room": None,
    }
    wall_role_to_id: dict[str, int] = {}

    wall_specs = [
        {
            "start": {"x": w.start.x, "y": w.start.y},
            "end": {"x": w.end.x, "y": w.end.y},
            "height_m": height_m,
            "level_name": level_name,
            "wall_type_name": w.wall_type,
        }
        for w in plan.perimeter_walls
    ]

    try:
        batch_res = await revit.call(
            "Batch.CreateWalls",
            {
                "walls": wall_specs,
                "stop_on_error": True,
                "dry_run": False,
                "allow_corner_join": True,
            },
        )
    except Exception as exc:
        return _error_dict(exc)

    for idx, result in enumerate(batch_res.get("results", [])):
        if result.get("ok"):
            role = plan.perimeter_walls[idx].role
            wid = result["element_id"]
            wall_role_to_id[role] = wid
            created["walls"].append({"role": role, "id": wid})

    for partw in plan.partition_walls:
        try:
            res = await revit.call(
                "Architecture.CreateWall",
                {
                    "start": {"x": partw.start.x, "y": partw.start.y},
                    "end": {"x": partw.end.x, "y": partw.end.y},
                    "height_m": height_m,
                    "level_name": level_name,
                    "wall_type_name": partw.wall_type,
                    "dry_run": False,
                },
            )
            created["partition_walls"].append(
                {"role": partw.role, "id": res["element_id"]}
            )
        except Exception as exc:
            return {**_error_dict(exc), "partial_created": created}

    door_opening = next((o for o in plan.openings if o.kind == "door"), None)
    if door_opening is not None:
        host_id = wall_role_to_id.get(door_opening.host_wall_role)
        if host_id is None:
            return {
                "ok": False,
                "reason": f"host wall role {door_opening.host_wall_role} missing",
            }
        try:
            door_res = await revit.call(
                "Architecture.CreateDoor",
                {
                    "wall_id": host_id,
                    "offset_m": door_opening.offset_from_wall_start_m,
                    "type_name": door_opening.type_hint,
                    "dry_run": False,
                },
            )
            door_id = door_res["element_id"]
            created["door"] = {"id": door_id, "wall_id": host_id}
            if door_opening.flip_facing:
                await revit.call(
                    "Modify.FlipElement",
                    {"element_id": door_id, "axis": "facing", "dry_run": False},
                )
        except Exception as exc:
            return {**_error_dict(exc), "partial_created": created}

    family_cache: dict[str, int] = {}

    async def _symbol_id_for(family_hint: str, category: str) -> int | None:
        key = f"{category}:{family_hint}"
        if key in family_cache:
            return family_cache[key]
        try:
            r = await revit.call("Query.ListFamilySymbols", {"category": category})
        except Exception:
            return None
        hint_lower = family_hint.lower()
        for sym in r.get("symbols", []):
            fname = (sym.get("family_name") or "").lower()
            if hint_lower in fname:
                family_cache[key] = sym["id"]
                return sym["id"]
        return None

    for fx in plan.fixtures:
        sym_id = await _symbol_id_for(fx.family_hint, furniture_category)
        if sym_id is None:
            created["fixtures"].append(
                {
                    "name": fx.name,
                    "ok": False,
                    "code": "FAMILY_NOT_FOUND",
                    "value_actual": (
                        f"hint='{fx.family_hint}' category={furniture_category}"
                    ),
                    "suggestion": (
                        "Use Query.ListFamilySymbols to discover loaded "
                        "families or load the .rfa via Revit UI manually."
                    ),
                    "reference": (
                        "Family loading docs — Revit API: "
                        "Document.LoadFamily / Manage tab → Load Family"
                    ),
                }
            )
            continue
        try:
            res = await revit.call(
                "Architecture.PlaceFamilyInstance",
                {
                    "type_id": sym_id,
                    "x": fx.center.x,
                    "y": fx.center.y,
                    "rotation_deg": fx.rotation_deg,
                    "level_name": level_name,
                    "dry_run": False,
                },
            )
            created["fixtures"].append({"name": fx.name, "ok": True, "id": res["element_id"]})
        except Exception as exc:
            created["fixtures"].append({"name": fx.name, "ok": False, "reason": str(exc)})

    window_opening = next((o for o in plan.openings if o.kind == "window"), None)
    if window_opening is not None:
        host_id = wall_role_to_id.get(window_opening.host_wall_role)
        if host_id is not None:
            win_sym = await _symbol_id_for("ventana doble con contraventanas", "OST_Windows")
            if win_sym is None:
                win_sym = await _symbol_id_for("ventana simple con contraventana", "OST_Windows")
            if win_sym is None:
                win_sym = await _symbol_id_for("ventana simple", "OST_Windows")
            if win_sym is None:
                created["window"] = {
                    "ok": False,
                    "code": "FAMILY_NOT_FOUND",
                    "value_actual": (
                        "hints=['ventana doble con contraventanas', "
                        "'ventana simple con contraventana', 'ventana simple'] "
                        "category=OST_Windows"
                    ),
                    "suggestion": (
                        "Use Query.ListFamilySymbols to discover loaded "
                        "families or load the .rfa via Revit UI manually."
                    ),
                    "reference": (
                        "Family loading docs — Revit API: "
                        "Document.LoadFamily / Manage tab → Load Family"
                    ),
                }
            if win_sym is not None:
                role = window_opening.host_wall_role
                wall_spec = next(
                    (w for w in plan.perimeter_walls if w.role == role), None,
                )
                if wall_spec is not None:
                    dx = wall_spec.end.x - wall_spec.start.x
                    dy = wall_spec.end.y - wall_spec.start.y
                    length = (dx * dx + dy * dy) ** 0.5
                    t = (
                        window_opening.offset_from_wall_start_m / length
                        if length > 0 else 0.5
                    )
                    wx = wall_spec.start.x + dx * t
                    wy = wall_spec.start.y + dy * t
                    try:
                        res = await revit.call(
                            "Architecture.PlaceFamilyInstance",
                            {
                                "type_id": win_sym,
                                "x": wx,
                                "y": wy,
                                "host_wall_id": host_id,
                                "sill_height_m": window_opening.sill_height_m,
                                "level_name": level_name,
                                "dry_run": False,
                            },
                        )
                        created["window"] = {"id": res["element_id"]}
                    except Exception as exc:
                        created["window"] = {"ok": False, "reason": str(exc)}

    if plan.room_tag_position:
        try:
            room_res = await revit.call(
                "Architecture.CreateRoom",
                {
                    "name": name,
                    "x": plan.room_tag_position.x,
                    "y": plan.room_tag_position.y,
                    "level_name": level_name,
                    "dry_run": False,
                },
            )
            created["room"] = {
                "id": room_res.get("room_id"),
                "tag_id": room_res.get("tag_id"),
            }
        except Exception as exc:
            created["room"] = {"ok": False, "reason": str(exc)}

    return {
        "ok": True,
        "created": created,
        "plan_summary": {
            "score": plan.score,
            "violations": [
                {"code": v.code, "message": v.message, "severity": v.severity}
                for v in plan.violations
            ],
            "notes": plan.notes,
        },
    }


# ─────────────────────────────────────────────────────────────────────────
# Whole-house BSP layout — DRY-RUN ONLY
# ─────────────────────────────────────────────────────────────────────────


def register_house_tools(mcp: FastMCP) -> None:
    """House-level BSP layout (multiple rooms in one footprint).

    Wraps :func:`djp_mcp.bsp_layout.plan_house`. **DRY-RUN ONLY** — no Revit
    writes. The LLM picks one variant and then calls the per-room
    ``revit_apply_*`` tools to commit each leaf. Output is JSON-serializable
    so the same payload feeds both Revit batch commands and a future
    NextJS canvas renderer.
    """

    @mcp.tool(name="revit_propose_house")
    async def propose_house(
        ctx: Context,
        x_min: Annotated[float, Field(description="Footprint x_min (m).")],
        y_min: Annotated[float, Field(description="Footprint y_min (m).")],
        x_max: Annotated[float, Field(description="Footprint x_max (m).")],
        y_max: Annotated[float, Field(description="Footprint y_max (m).")],
        rooms: Annotated[
            list[dict[str, Any]],
            Field(
                description=(
                    "List of rooms to fit inside the footprint. Each entry is "
                    "an object with the keys: name (str), kind (str — Normativa "
                    "key like 'dormitorio_principal' or 'bano_completo'), "
                    "min_area_m2 (float, optional — falls back to normativa), "
                    "min_short_side_m (float, optional override), "
                    "preferred_aspect_ratio (float, default 1.5), "
                    "priority (int, 1=highest, default 5), "
                    "needs_facade (bool, default True)."
                )
            ),
        ],
        country: Annotated[
            str, Field(description="ISO country for normativas (RD default).")
        ] = "RD",
        n_variants: Annotated[
            int,
            Field(
                ge=1,
                le=10,
                description="How many distinct layout variants to return.",
            ),
        ] = 3,
    ) -> dict[str, Any]:
        """Propose ``n_variants`` whole-house layouts using BSP partitioning.

        **DRY-RUN PREVIEW ONLY — this tool never writes to Revit.**

        Workflow:
        1. The LLM (or user) picks one variant from the returned list.
        2. For each leaf in the chosen variant, the LLM calls the matching
           per-room ``revit_apply_*`` tool (apply_bedroom / apply_bathroom)
           with the leaf's bbox + entry side.

        Each variant has:
        - ``rooms_summary``: lightweight per-room (id, kind, bbox, centroid)
          — feed straight into a NextJS canvas.
        - ``rooms``: full per-room ``LayoutPlan`` with walls, openings,
          fixtures, room tag, scoring.
        - ``perimeter_walls`` / ``partition_walls`` / ``openings`` for the
          house envelope.
        - ``score`` (0-100) + ``violations`` so the caller can filter.

        Example::

            revit_propose_house(
                x_min=0, y_min=0, x_max=4.6, y_max=11.65,
                rooms=[
                    {"name": "Dorm Principal", "kind": "dormitorio_principal",
                     "min_area_m2": 11, "priority": 1, "needs_facade": True},
                    {"name": "Sala", "kind": "sala_estar",
                     "min_area_m2": 10, "min_short_side_m": 2.3,
                     "priority": 2, "needs_facade": True},
                    ...
                ],
            )
        """
        await ctx.info(
            f"revit_propose_house bbox=({x_min},{y_min},{x_max},{y_max}) "
            f"rooms={len(rooms)} country={country} n_variants={n_variants}"
        )
        try:
            requests = [_room_request_from_dict(r) for r in rooms]
            plans = plan_house(
                Bbox2D(x_min=x_min, y_min=y_min, x_max=x_max, y_max=y_max),
                requests,
                country=country,
                n_variants=n_variants,
            )
        except Exception as exc:
            return _error_dict(exc)
        return {
            "ok": True,
            "dry_run": True,
            "variants": [p.to_dict() for p in plans],
            "hint": (
                "Pick one variant from `variants`. For each entry in "
                "variant.rooms_summary, call revit_apply_bedroom / "
                "revit_apply_bathroom with the same bbox to commit it."
            ),
        }


def _room_request_from_dict(payload: dict[str, Any]) -> RoomRequest:
    """Normalize a JSON-shaped room dict into a :class:`RoomRequest`."""
    if "name" not in payload or "kind" not in payload:
        raise ValueError(
            f"Room entry must have 'name' and 'kind'; got {sorted(payload.keys())}."
        )
    return RoomRequest(
        name=str(payload["name"]),
        kind=str(payload["kind"]),
        min_area_m2=float(payload.get("min_area_m2", 0.0) or 0.0),
        min_short_side_m=float(payload.get("min_short_side_m", 0.0) or 0.0),
        preferred_aspect_ratio=float(payload.get("preferred_aspect_ratio", 1.5)),
        priority=int(payload.get("priority", 5)),
        needs_facade=bool(payload.get("needs_facade", True)),
    )
