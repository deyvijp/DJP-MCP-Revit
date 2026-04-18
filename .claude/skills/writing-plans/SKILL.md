---
name: writing-plans
description: Use before implementing any multi-step task. Breaks work into 2-5 min tasks with explicit verification steps. Mandatory for anything that writes to Revit or Odoo. Adapted from obra/superpowers.
---

# Writing Plans (Revit/BIM edition)

**Use when:** task requires 3+ steps, touches Revit transactions, touches Odoo writes, or is non-trivially reversible.

## Plan structure

Every plan is a checklist where each item is:

- **Action** (imperative, 2-5 min work)
- **Files** (exact paths that change)
- **Verification** (command to run, expected output)

## Template

```markdown
## Plan: <feature name>

**Goal:** one sentence.
**Blast radius:** local / repo / Revit model / Odoo DB.
**Reversibility:** trivial / git revert / restore backup / irreversible.

### Tasks

- [ ] 1. <action> — `<file>` — Verify: `<cmd>` → `<expected>`
- [ ] 2. <action> — `<file>` — Verify: ...
...

### Rollback

- If step N fails: <exact steps>.
```

## Revit-specific rules

1. Every step that calls a Revit command must have a **dry-run** preceding step.
2. Every step that writes to Odoo must have `--dry-run` in its Verify line.
3. No step runs without `Transaction` rollback on exception. Include assertion in Verify.
4. Multi-year features: one task per `#if REVIT20XX` branch, each with its own CI verify.

## Anti-patterns

- Tasks > 10 min (split them).
- Verify steps like "looks good" (must be a command + expected output).
- No rollback section.
