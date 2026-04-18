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

## Variables de entorno

El plugin lee estas envs al arrancar (`DjpApplication.OnStartup`). Setealas
user-level en Windows antes de abrir Revit:

| Env | Default | Rol |
|---|---|---|
| `DJP_REVIT_WS_URL` | `ws://0.0.0.0:17820` | URL donde el `WsServer` escucha. Usa `0.0.0.0` si el orchestrator corre en otra máquina (WSL/Linux). |
| `DJP_REVIT_WS_TOKEN` | sin default | Bearer token que el cliente debe mandar en el handshake `{type:"hello", token}`. Sin match → cierre con código 4401. |

Setear en PowerShell:

```powershell
setx DJP_REVIT_WS_URL   "ws://0.0.0.0:17820"
setx DJP_REVIT_WS_TOKEN "<token-largo-aleatorio>"
```

Abrir firewall (admin):

```powershell
New-NetFirewallRule -DisplayName "DJP MCP" -Direction Inbound -LocalPort 17820 -Protocol TCP -Action Allow
```

El orchestrator Python (lado Linux/WSL) debe apuntar a la misma URL y usar el
mismo token — ver `orchestrator/.mcp.json.example`.

## Reglas no negociables

1. **Toda escritura a Revit API en `Transaction`** con rollback por excepción.
2. **Multi-año con `#if REVIT20XX`** — nada de runtime checks.
3. **Commands implementan `IDjpCommand`** (ver `src/Shared/IDjpCommand.cs`).
4. **TDD con TUnit** — cada command viene con test + fixture.

## Versión baseline

Revit 2024 (.NET 8). Ver plan.md §5.1 para justificación.
