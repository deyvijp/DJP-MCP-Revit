---
name: verification-before-completion
description: MANDATORY before marking any task complete or creating a commit. Final checklist to prevent shipping broken Revit transactions or bad Odoo writes. Adapted from obra/superpowers.
---

# Verification Before Completion (Revit/BIM edition)

**Run this skill before:** marking any task `completed`, creating a commit, opening a PR, or telling the user "done".

## Universal checklist

- [ ] `git status` shows only the files you intended to change.
- [ ] All tests for touched modules pass locally.
- [ ] Linter clean (`ruff`, `mypy`, `dotnet format --verify-no-changes`).
- [ ] No new warnings introduced.
- [ ] No `TODO`/`FIXME` added without a tracking issue.
- [ ] Commit message describes **why**, not only **what**.

## Revit-specific

- [ ] Every new Revit API call is inside a `Transaction` (grep verified).
- [ ] Exception path rolls back. Verified by forcing an exception in a test.
- [ ] Undo/redo works for the new command (manual test in Revit).
- [ ] If multi-year: CI passes for 2024, 2025, 2026.
- [ ] If the command mutates shared worksets: ownership check present.

## Odoo-specific (if touched)

- [ ] `dry_run=True` is the default.
- [ ] Dry-run output reviewed by human (paste in PR description).
- [ ] Idempotency verified (run twice → same result).
- [ ] Rollback plan documented in PR description.

## FastMCP-specific

- [ ] `mcp-inspector` invocation succeeds with expected schema.
- [ ] Tested from Claude Code via `.mcp.json` — at least one real call.
- [ ] `--emit=compact` output fits in <2 KB (not dumping full Revit element trees).

## Dashboard-specific (if touched)

- [ ] Playwright E2E passes.
- [ ] No console errors on the touched page.
- [ ] Lighthouse a11y score ≥ 90.

## Anti-patterns

- "It compiled, it works" — never.
- Skipping `mcp-inspector` because "I already tested with Claude".
- Committing before `git status` review.
