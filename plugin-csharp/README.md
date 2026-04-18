# plugin-csharp/ — Revit .addin (Pilar A)

Plugin que corre **dentro** de Autodesk Revit. Expone un WebSocket server local para que el orquestador FastMCP ejecute comandos contra la Revit API.

## Requisitos

- Windows 10/11 (x64) con Revit 2024, 2025 o 2026 instalado.
- .NET 8 SDK.
- `Nice3point.Revit.Build` (añadido vía NuGet).

## Build

```powershell
# Default → Revit 2024
dotnet build DJPMCP.Plugin.csproj -c Debug

# Otra versión
dotnet build DJPMCP.Plugin.csproj -c Debug -p:RevitVersion=2025
dotnet build DJPMCP.Plugin.csproj -c Debug -p:RevitVersion=2026
```

El build copia el `.addin` y el `.dll` al output; para cargarlo en Revit instala en:

```
%AppData%\Autodesk\Revit\Addins\<Year>\DJPMCP\
```

## Estructura

```
plugin-csharp/
├── Directory.Build.props      # multi-año (REVIT2024/2025/2026)
├── DJPMCP.Plugin.csproj
├── src/
│   ├── Addin/                 # DJPMCP.addin + DjpApplication.cs
│   ├── WSServer/              # WebSocket + auth (Fase 1)
│   ├── CommandSet/            # Commands hot-loadable
│   │   ├── Access/
│   │   ├── Architecture/
│   │   ├── Quantities/        ★ BOQ
│   │   ├── OdooSync/          ★ Odoo mapping
│   │   ├── QA/
│   │   └── ExecuteDynamicCode/ # escape hatch
│   └── Shared/                # IDjpCommand, DTOs
└── tests/
    ├── fixtures/              # .rvt files versionados
    └── (TUnit projects)       # Fase 1+
```

## Reglas no negociables

1. **Toda escritura a Revit API en `Transaction`** con rollback por excepción.
2. **Multi-año con `#if REVIT20XX`** — nada de runtime checks.
3. **Commands implementan `IDjpCommand`** (ver `src/Shared/IDjpCommand.cs`).
4. **TDD con TUnit** — cada command viene con test + fixture.

## Versión baseline

Revit 2024 (.NET 8). Ver plan.md §5.1 para justificación.
