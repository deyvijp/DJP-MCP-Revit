---
name: brainstorming
description: Use before designing a new CommandSet, new FastMCP tool, or any non-trivial feature. Explores alternatives before committing to an implementation. Adapted from obra/superpowers for BIM/Revit context.
---

# Brainstorming (Revit/BIM edition)

**Use when:** you are about to design a new Revit command, a new FastMCP tool, a new Odoo mapping, or any architectural decision > 1 day of work.

**Do NOT use for:** trivial edits, typo fixes, config tweaks.

## Process

1. **Restate the goal** in one sentence. What does the user actually need?
2. **List 3+ alternatives.** Never pick the first idea. Include at least one "do nothing / use existing" option.
3. **Score each** on: (a) Revit API risk, (b) token cost at runtime, (c) reversibility, (d) dev effort.
4. **Pick one** and write a 2-paragraph justification.
5. **Emit the decision** as an ADR-lite comment in `docs/decisions/YYYY-MM-DD-<slug>.md`.

## Revit-specific checks

- Does this require a `Transaction`? Group? SubTransaction?
- Does it run in Revit's main thread (UI) or via `ExternalEvent`?
- Does it need `ForgeTypeId` or legacy `DisplayUnitType`?
- Multi-year: does any API call differ between 2024/2025/2026?

## Anti-patterns

- "Let's just use `ExecuteDynamicCode`" as a first choice. That's the escape hatch, not the default.
- Skipping step 2 (list alternatives). Always three.
- Brainstorming in isolation — mention teammates/stakeholders if decision affects them.
