---
name: test-driven-development
description: Use when implementing any new command (C# or Python tool). Red-green-refactor with Revit fixture models. Mandatory for CommandSet categories that write to the model.
---

# TDD (Revit/BIM edition)

## Stacks

- **C# plugin**: TUnit + `Nice3point.Revit.Build` (launches Revit with fixture model for each test).
- **Python orchestrator**: pytest + `respx` (mock HTTP), `websockets` test server.
- **Dashboard**: Playwright for E2E, Vitest for units.

## Red-Green-Refactor with Revit

1. **Red** — write failing TUnit test:
   ```csharp
   [Test]
   public async Task WallsByLevel_returns_expected_count() {
       using var ctx = await RevitTestContext.OpenFixture("wall-boq-basic.rvt");
       var result = await new WallsByLevelCommand().Execute(ctx, levelName: "Nivel 1");
       await Assert.That(result.Count).IsEqualTo(12);
   }
   ```
2. **Green** — implement the minimum to pass.
3. **Refactor** — with green tests as safety net.

## Fixture discipline

- All fixture `.rvt` files live in `plugin-csharp/tests/fixtures/`.
- Fixtures are **versioned** (`wall-boq-basic.v1.rvt` → bump to v2 if schema changes).
- Fixtures documented in `plugin-csharp/tests/fixtures/README.md` (what they contain, which tests use them).
- Max fixture size: 10MB. Larger → host externally with DVC or LFS.

## Coverage targets

- Each `Command` in CommandSet: unit test + integration test (against fixture).
- Each FastMCP tool: unit test (mock WS) + integration test (real WS + fixture).
- Each Odoo mapping: unit test with fixture JSON.

## Anti-patterns

- Tests without fixtures ("just assert it compiles").
- Fixture drift — regenerate fixtures when API changes, don't leave stale.
- Mocking Revit API entirely — tests must exercise real API at least once per Command.
