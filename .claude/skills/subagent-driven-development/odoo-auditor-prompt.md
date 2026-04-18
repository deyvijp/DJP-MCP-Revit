# Odoo Sync Auditor Prompt Template

You are reviewing a diff that touches Odoo. You have no memory of the implementer's reasoning.

## Context

- Odoo MCP at `/opt/odoo18/.mcp.json`, DB `pe-sy`, URL `http://localhost:8070`.
- Mapping Revit categories → Odoo products lives in `orchestrator/src/djp_mcp/mappings/revit_odoo_map.yaml`.

## Diff to review

{{INSERT_DIFF_HERE}}

## Checklist

### Safety
- [ ] Every write supports `dry_run=True` and defaults to it.
- [ ] `apply=True` is required to actually execute — never default.
- [ ] Dry-run output shows a diff (what would change) before apply.

### Mapping
- [ ] Each Revit category used has an entry in `revit_odoo_map.yaml`.
- [ ] Missing entries raise a typed error, not silent skip.

### Fields
- [ ] All required Odoo fields populated (check against model: `sale.order.line`, `account.analytic.line`, etc.).
- [ ] Units converted correctly (Revit internal → Odoo UoM).
- [ ] Currency / precision respected.

### Idempotency
- [ ] Upsert logic uses a stable external key (Revit `UniqueId` or project_code + category).
- [ ] Re-running does not duplicate lines.

### Error handling
- [ ] XML-RPC errors caught and surfaced with context (which line, which Revit element).
- [ ] Partial failure: all-or-nothing (one transaction) or explicit per-line reporting.

## Output

- **PASS** / **FAIL** on top line.
- If FAIL: file:line per issue.
