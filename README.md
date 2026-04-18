# DJP-MCP-Revit

Ecosistema **MCP (Model Context Protocol)** bidireccional para Autodesk Revit que:

1. Controla el modelo BIM desde un dashboard web + chat con Claude (voz y texto).
2. Extrae cantidades (BOQ) y las sincroniza al presupuesto en **Odoo 18**.
3. Indexa la documentación de la Revit API vía **Firecrawl** para grounding del LLM.
4. Se desarrolla con economía de tokens usando **FastMCP** + skills estilo Superpowers.

## Arquitectura (resumen)

```
Claude Desktop/Code  ──stdio──▶  FastMCP Orchestrator (Python)  ──▶  {revit, odoo, docs, qa}
React Dashboard      ──http───▶        │
                                       ├──ws──▶  Revit Plugin C# (.addin) ──▶ Revit API
                                       ├──rpc─▶  Odoo 18 (DB pe-sy)
                                       └──api─▶  Firecrawl (RAG revitapidocs)
```

El plan completo está en [`plan.md`](./plan.md).

## Modo dev standalone

Desde cualquier cliente MCP (Claude Code, Claude Desktop, `mcp-inspector`) conectas el server por stdio y pruebas tools sin levantar el dashboard. Ver sección 2.6 del plan y [`orchestrator/.mcp.json.example`](./orchestrator/.mcp.json.example).

## Estructura

| Carpeta | Rol |
|---|---|
| `plugin-csharp/` | Plugin Revit (.addin) + WebSocket + CommandSet hot-loadable |
| `orchestrator/` | FastMCP Python — stdio + HTTP |
| `dashboard/` | React + Vite + shadcn/ui |
| `docs/` | Arquitectura, cheatsheets, decisiones |
| `.claude/skills/` | Skills Superpowers adaptadas a BIM/Revit |

## Estado

Fase 0 (bootstrap). Ver hoja de ruta en [`plan.md`](./plan.md#4-hoja-de-ruta-por-fases).

## Licencia

MIT.
