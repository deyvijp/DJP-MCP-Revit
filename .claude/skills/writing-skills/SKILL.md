---
name: writing-skills
description: Meta-skill. Use when creating a new skill for this repo. Ensures the new skill follows the Superpowers pattern and the DJP-MCP-Revit conventions.
---

# Writing Skills (meta-skill)

**Use when:** you're about to add a new skill under `.claude/skills/`.

## Structure

Every skill is a folder under `.claude/skills/<skill-name>/` with:

- `SKILL.md` — entry point. Required.
- `<role>-prompt.md` — one per role if the skill dispatches subagents.
- `fixtures/` — sample inputs/outputs, if any.

## SKILL.md template

```markdown
---
name: <kebab-case>
description: <one sentence: WHEN to use this, not WHAT it does>
---

# <Human Name>

**Use when:** <concrete trigger>.

**Do NOT use for:** <explicit anti-cases>.

## Process

1. Step with exact command or file path.
2. ...

## Revit/Odoo-specific rules (if applicable)

- ...

## Anti-patterns

- ...
```

## Rules

1. **`description` triggers the skill.** Write it so Claude Code knows WHEN to reach for this skill. Bad: "Helps with plans." Good: "Use before implementing any multi-step task that touches Revit transactions or Odoo writes."
2. **Max 200 lines for `SKILL.md`.** If longer, split concerns into role-specific prompts.
3. **Revit-specific skills reference API version explicitly** (2024+ baseline).
4. **No external HTTP calls** in skill execution unless the skill is about HTTP (e.g., Firecrawl).
5. **Skills reference other skills** by name, not by duplicating content.

## Checklist before adding

- [ ] Does an existing skill already cover 80% of this? → extend it instead.
- [ ] Is the `when-to-use` clear from the description alone?
- [ ] Are anti-patterns listed?
- [ ] Does the skill end with a `verification-before-completion` reference if it creates artifacts?
