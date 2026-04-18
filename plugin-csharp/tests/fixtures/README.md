# Revit test fixtures

Versioned `.rvt` files used by TUnit tests. **Do not commit binaries > 10 MB.**

Tracking table (fill as fixtures are added):

| Fixture | Size | Revit version | Purpose | Used by |
|---|---|---|---|---|
| _none yet_ | — | — | — | — |

Rules:
- Name: `<scenario>.v<n>.rvt` (e.g. `wall-boq-basic.v1.rvt`).
- Bump `v` when the schema/content changes so old tests fail loudly.
- Document every fixture here. Undocumented fixtures get deleted.
