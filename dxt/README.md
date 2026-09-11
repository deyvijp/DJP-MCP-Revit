# DXT — Desktop Extension para Claude Desktop

Este directorio empaqueta el orchestrator FastMCP como **Desktop Extension** (`.dxt`)
para instalación de 1 click en Claude Desktop 1.2+ sin editar JSONs a mano.

## Cómo funciona

El `manifest.json` le dice a Claude Desktop que para arrancar el server invoque
`wsl.exe` hacia el orchestrator Python que vive en WSL. Los valores que cambian
por máquina (distro WSL, ruta `uv`, URL/token del plugin Revit) se prompteán al
arquitecto en la UI de Claude Desktop al instalar, y se inyectan como `env`.

## Build

Requisitos: `zip` (WSL/Linux) o 7-zip (Windows).

Desde WSL, en la raíz del repo:

```bash
cd dxt
zip -r djp-revit.dxt manifest.json icon.png
```

El archivo `djp-revit.dxt` resultante es el instalable.

## Install (para el arquitecto)

1. Doble-click en `djp-revit.dxt` — Claude Desktop abre el diálogo de
   instalación.
2. Completar los campos (distro WSL, token Revit, etc.).
3. Click **Install**. El server aparece en Settings → Extensions.
4. En cualquier chat ver tools bajo 🔌 `djp-revit`.

Si Claude Desktop está abierto cuando se instala, reiniciarlo (bandeja → Exit
→ volver a abrir) para que tome el nuevo server.

## Updates

1. Bump `version` en `manifest.json`.
2. Rebuild: `zip -r djp-revit.dxt ...`.
3. Arquitecto re-instala con doble-click; Claude Desktop reemplaza versión
   anterior.

## Limitaciones

- **Requiere WSL 2 + orchestrator instalado y `uv sync` hecho** en la ruta
  configurada. El DXT no bundelea Python ni deps — delega a WSL.
- **Windows-only** (depende de `wsl.exe`). Para macOS/Linux habría que hacer
  una variante con el binario Python local.
- **No auto-update** (todavía). Hay que distribuir el `.dxt` manualmente por
  ahora; Anthropic prometió canal de auto-update en futuras versiones.

## Variables del manifest

`${user_config.X}` — valor que entra desde la UI de Claude Desktop al instalar.
Se persisten en `%APPDATA%\Claude\` (o equivalente MS Store).

`${__dirname}` — ruta donde Claude Desktop descomprimió el DXT. Usarlo si el
DXT trajera binarios propios en subcarpetas.
