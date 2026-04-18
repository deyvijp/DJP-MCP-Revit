# dashboard/ — React + Vite + shadcn/ui (Pilar C)

Panel de control web para el ecosistema DJP-MCP-Revit.

## Estado

Fase 0: placeholder. Se levanta en Fase 4 (semanas 9-11).

## Stack objetivo

- Vite + React 19 + TypeScript
- TanStack Query + TanStack Router
- shadcn/ui + Tailwind CSS 4
- D3 (viewer "rosco")
- SheetJS (Excel bidireccional)
- Web Speech API (chat con voz)
- Playwright (E2E), Vitest (units)

## Módulos planeados

| Módulo | Descripción |
|---|---|
| `features/viewer/` | Visualización "rosco" D3 de elementos Revit |
| `features/filters/` | Filtros por parámetro con aplicación masiva |
| `features/excel-io/` | Import/export bidireccional |
| `features/chat/` | Chat Claude con voz |
| `features/odoo-panel/` | Estado sync, diff viewer, aprobar presupuesto |

## Conexión al FastMCP

HTTP contra `http://localhost:8765` cuando el orquestador corre con `--transport http`. SSE para progreso de transacciones largas.

```ts
// src/lib/mcp-client.ts (placeholder)
export const mcpClient = createClient({ baseUrl: "http://localhost:8765" });
```
