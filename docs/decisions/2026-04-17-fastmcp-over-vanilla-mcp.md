# ADR: FastMCP en lugar de MCP SDK vanilla

**Date:** 2026-04-17
**Status:** Accepted

## Context

`mcp-servers-for-revit` upstream usa TypeScript con el SDK MCP vanilla. Nuestro fork reemplaza ese server por uno nuevo — elegimos lenguaje y framework.

## Options

1. **TS + @modelcontextprotocol/sdk** (mantener upstream).
2. **Python + FastMCP 2.x**.
3. **Python + SDK vanilla**.

## Decision

**Opción 2 — Python + FastMCP 2.x.**

Razones:
- Auto-schema desde type hints → menos código, menos errores de serialización.
- Server composition (`mcp.mount(sub)`) → sub-servers independientes para revit/odoo/docs/qa.
- Ecosistema Python más denso para: XML-RPC (Odoo), vector DB (Qdrant), NLP tooling.
- Type hints obligatorios → `mypy --strict` atrapa bugs pre-runtime.

## Consequences

- Dev principal en Python — los devs JS del equipo tienen que pivotar.
- Plugin C# se mantiene igual (solo cambia el server encima).
- Despliegue: `pip install djp-mcp` más simple que `npm install` global.

## Superseded by

_none yet_
