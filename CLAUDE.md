# Contexto para Claude Code

Este repositorio es el monorepo del proyecto **DJP-MCP-Revit**. Lee `plan.md` en la raíz para la visión completa; este archivo es el resumen operativo permanente.

## Qué es este proyecto

MCP bidireccional para Autodesk Revit con sincronización de BOQ a Odoo 18. Tres pilares + RAG:

- **Pilar A — `plugin-csharp/`**: .addin en C# (.NET 8, target Revit 2024 baseline) con WebSocket y CommandSet hot-loadable.
- **Pilar B — `orchestrator/`**: FastMCP en Python. Monta sub-servers `revit/`, `odoo/`, `docs/`, `qa/`.
- **Pilar C — `dashboard/`**: React + Vite + shadcn/ui.
- **Pilar D — Odoo**: ya existe MCP en `/opt/odoo18/.mcp.json` (DB `pe-sy`).
- **Pilar E — Firecrawl**: RAG sobre revitapidocs + docs Odoo.

## Reglas de desarrollo

1. **Transacciones Revit siempre dentro de `Transaction` con rollback por excepción.** Nunca un `SubTransaction` sin su padre.
2. **Odoo writes siempre con `--dry-run` por defecto.** Sólo `apply=True` explícito escribe.
3. **Type hints obligatorios** en Python (FastMCP genera schemas desde ellos).
4. **TDD con TUnit** en C#; **pytest + respx** en Python; **Playwright** en dashboard.
5. **Compilación condicional** `#if REVIT2024 / REVIT2025 / REVIT2026` para multi-año.
6. **Git worktrees** por feature (Superpowers pattern). Nada de long-lived branches.
7. **Trunk-based**: todo merge va a `main` después de review.

## Modo dev standalone

El MCP server se usa directamente desde Claude Code/Desktop vía stdio. Config en `orchestrator/.mcp.json.example`. Ver plan sección 2.6.

Validación antes de marcar tarea como completa: `mcp-inspector` → Claude Code aquí → dashboard.

## Skills disponibles

En `.claude/skills/` hay 7 skills estilo Superpowers adaptadas a este proyecto. Úsalas cuando apliquen; no reinventes.

## Credenciales y secretos

- **Nunca** commitear `.env`, `.mcp.json` con tokens, archivos `.rvt` de cliente.
- Odoo MCP ya operativo en `/opt/odoo18/.mcp.json` (fuera del repo).
- Plantilla: `orchestrator/.mcp.json.example`.

## Comandos útiles

```bash
# Levantar MCP server (modo dev)
cd orchestrator && uv run python -m djp_mcp.server --dev

# Probar con mcp-inspector (sin LLM)
npx @modelcontextprotocol/inspector python -m djp_mcp.server --dev

# Compilar plugin (Revit 2024)
cd plugin-csharp && dotnet build -c Release -f net8.0-windows -p:RevitVersion=2024
```
