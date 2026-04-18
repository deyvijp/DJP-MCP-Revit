# plugin-csharp/ — contexto Claude

Plugin Revit `.addin`. Target baseline: Revit 2024 / .NET 8.

## Reglas locales

- **Transaction obligatoria** en cualquier escritura a Revit API. Patrón: `using var tx = new Transaction(doc, "<name>"); tx.Start(); try { ...; tx.Commit(); } catch { tx.RollBack(); throw; }`.
- **Nullable enabled** — no cierres un warning con `!`, maneja el null.
- **`TreatWarningsAsErrors=true`** → arregla warnings, no los suprimas.
- **Multi-año**: `#if REVIT2024/2025/2026`. Nunca chequear `Application.VersionNumber` en runtime.
- **Nada de `System.Windows.Forms` ni WPF** en commands. Mantén headless.

## Comandos nuevos

1. Implementa `IDjpCommand` en la carpeta correspondiente de `CommandSet/`.
2. Registra en `WSServer/CommandRegistry.cs` (Fase 1).
3. TUnit test con fixture `.rvt` en `tests/fixtures/`.
4. Dispatch via subagent-driven-development skill → implementer + bim-compliance-reviewer.

## Build/test local

```powershell
dotnet build -p:RevitVersion=2024
dotnet test  -p:RevitVersion=2024
```

Las pruebas que levantan Revit requieren `Nice3point.Revit.Build` + Revit instalado.
