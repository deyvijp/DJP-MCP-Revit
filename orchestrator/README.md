# orchestrator/ — FastMCP Python server

Pilar B del proyecto. Punto único de entrada MCP: compone sub-servers para Revit, Odoo, docs (Firecrawl RAG) y QA.

## Install (dev)

```bash
cd orchestrator
uv sync --extra dev
```

## Run

```bash
# stdio (Claude Code / Desktop / mcp-inspector)
uv run python -m djp_mcp.server --dev

# HTTP (dashboard)
uv run python -m djp_mcp.server --transport http --port 8765
```

## Validar con mcp-inspector (sin LLM)

```bash
npx @modelcontextprotocol/inspector uv run python -m djp_mcp.server --dev
```

Abre la UI en `http://localhost:5173`. Ve a **Tools**, ejecuta `dev_ping_revit`. Sin Revit abierto devuelve `{ok: false, reason: "..."}`; con plugin cargado devuelve `{ok: true, latency_ms, ...}`.

## Registrar en Claude Code

Copia `.mcp.json.example` a `.mcp.json` (root del repo), ajusta paths. Claude Code lo detecta al abrir el workspace.

## Variables de entorno

| Var | Default | Propósito |
|---|---|---|
| `DJP_TRANSPORT` | `stdio` | stdio o http |
| `DJP_REVIT_WS_URL` | `ws://127.0.0.1:17820` | WebSocket del plugin C# |
| `DJP_REVIT_WS_TOKEN` | — | Bearer token del handshake WS |
| `DJP_ODOO_MCP_CONFIG` | `/opt/odoo18/.mcp.json` | Config del MCP Odoo externo |
| `DJP_DEV` | `0` | `1` = modo dev (tools dev.*) |
| `DJP_LOG_LEVEL` | `INFO` | DEBUG/INFO/WARNING/ERROR |
| `DJP_EMIT_MODE` | `compact` | `compact`/`debug` — tamaño de outputs |

## Estructura

```
src/djp_mcp/
├── __init__.py
├── __main__.py       # python -m djp_mcp
├── server.py         # FastMCP + CLI
├── dev_tools.py      # tools dev.* (solo con --dev)
├── revit_client.py   # WebSocket al plugin C# (stub Fase 0)
├── odoo_client.py    # adapter al MCP Odoo existente
├── qa/               # validadores BIM/BOQ (Fase 2+)
└── mappings/
    └── revit_odoo_map.yaml
```

## Tests

```bash
uv run pytest
```
