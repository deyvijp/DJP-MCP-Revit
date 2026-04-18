---
name: subagent-driven-development
description: Use when implementing a feature that has multiple concerns (modeling, compliance, Odoo sync). Dispatches work to specialized subagents with role-separated prompts. Adapted from obra/superpowers.
---

# Subagent-Driven Development (Revit/BIM edition)

**Use when:** feature has ≥2 distinct concerns that can be validated independently.

## Roles (prompts in this skill folder)

- `implementer-prompt.md` — writes the code (C# command or Python tool).
- `bim-compliance-prompt.md` — checks BIM rules (levels, worksets, categories, transactions).
- `odoo-auditor-prompt.md` — if the feature touches Odoo: checks mapping, dry-run output, no missing fields.
- `spec-reviewer-prompt.md` — verifies output matches the spec in the plan.

## Flow

1. Main agent writes spec + plan.
2. Dispatch `implementer` with file paths + spec.
3. Dispatch `spec-reviewer` in parallel to `bim-compliance` (and `odoo-auditor` if applicable).
4. Main agent reconciles reviews, patches, re-dispatches as needed.
5. Main agent runs `verification-before-completion` skill before marking done.

## Rules

- Each subagent is **fresh** — no memory of prior tasks.
- Prompts are **self-contained** — include paths, spec, constraints.
- Reviewers **cannot** see implementer's reasoning (prevents echo-chamber).
- Main agent synthesizes — never delegate synthesis.

## Anti-patterns

- One subagent doing both implementation and review.
- Passing "based on your findings, fix it" — synthesis must stay in main agent.
- Skipping BIM-compliance review on Revit transactions.
