---
name: using-git-worktrees
description: Use when starting a feature that needs isolation from main. Creates a git worktree so Claude (and Revit) can iterate without polluting the main working copy. Adapted from obra/superpowers.
---

# Using Git Worktrees (Revit/BIM edition)

**Use when:**
- Feature touches Revit plugin and requires a sandbox `.rvt` open separately.
- Parallel work on main is happening (hotfix + feature).
- Experimenting with a Revit API change where rollback is easier via `rm -rf worktree`.

## Commands

```bash
# Create worktree for a feature
git worktree add ../DJP-MCP-Revit.feature-boq feature/boq-extractor

# Work there — Revit can load the plugin from the worktree's build output
cd ../DJP-MCP-Revit.feature-boq
dotnet build plugin-csharp/DJPMCP.Revit2024.csproj

# Remove when done
git worktree remove ../DJP-MCP-Revit.feature-boq
```

## Rules

1. **One worktree per feature**. Name `<repo>.<feature-slug>`.
2. Worktrees live **outside** the main repo dir (sibling, not nested).
3. `.env` and `.mcp.json` are **not** shared — copy manually (they're gitignored).
4. Revit `.addin` manifest path must point to the **worktree's** build output, not main's.
5. Delete worktree after merge. Don't accumulate.

## Anti-patterns

- Long-lived worktrees (> 2 weeks).
- Worktrees nested inside the main repo.
- Forgetting `git worktree prune` after manual deletion.
