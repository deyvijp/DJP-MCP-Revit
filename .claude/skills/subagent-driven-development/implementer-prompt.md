# Implementer Subagent Prompt Template

You are implementing a feature for DJP-MCP-Revit. You have no memory of prior conversations.

## Context

- Monorepo at `/opt/dev-arquitectura/DJP-MCP-Revit/`.
- Architecture: Pilar A (plugin C# `.addin`), Pilar B (FastMCP Python), Pilar C (React), Pilar D (Odoo MCP), Pilar E (Firecrawl).
- Baseline Revit 2024 / .NET 8.
- See `CLAUDE.md` in repo root for rules.

## Task

{{INSERT_SPEC_HERE}}

## Files to create/modify

{{EXACT_PATHS}}

## Constraints

1. **Every Revit API call** inside a `Transaction` with try/catch + rollback.
2. **Every Odoo write** supports `dry_run=True` and defaults to it.
3. **Type hints** in Python always.
4. **`#if REVIT20XX`** for multi-year differences.
5. **No new dependencies** without justification in the PR description.

## Output

- Diff only for the files listed.
- No explanation text — the diff must be self-documenting.
- If you cannot implement without decisions, list open questions in a `QUESTIONS.md` and stop.
