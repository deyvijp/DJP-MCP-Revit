# Arquitectura

Ver [`../plan.md`](../plan.md) para la visión completa. Este archivo profundiza en decisiones que no caben allí.

## Documentos vivos

| Archivo | Propósito |
|---|---|
| `revit-api-cheatsheet.md` | Generado por Firecrawl — resumen de clases API por versión (Fase 5) |
| `odoo-mapping.md` | Mapping detallado Revit↔Odoo, más allá del YAML (Fase 3) |
| `decisions/` | ADR-lite, una por decisión de peso |

## Diagrama de alto nivel

```
Claude Desktop/Code  ──stdio──▶  FastMCP ──▶  {revit, odoo, docs, qa, dev}
React Dashboard      ──http───▶    │
                                   ├──ws──▶  Revit Plugin C# (.addin) ──▶ Revit API
                                   ├──rpc─▶  Odoo 18 (DB pe-sy)
                                   └──api─▶  Firecrawl (RAG revitapidocs + odoo docs)
```

## WS protocol

Contrato del canal WebSocket entre orchestrator Python (cliente) y plugin C# (servidor).
Definido en Fase 1 del plan `docs/plans/2026-04-18-revit-bridge-phase1.md`.

**Transporte:** WebSocket RFC 6455, frames de texto, payloads JSON UTF-8.

**Auth:** primer frame que el cliente envía tras el upgrade debe ser

```json
{"type": "hello", "token": "<bearer>"}
```

Si el token no coincide con la env `DJP_REVIT_WS_TOKEN` del plugin, el servidor cierra
con código `4401 auth_failed` sin enviar respuesta aplicativa.

**Heartbeat:** cada 15 s el cliente manda `{"type":"ping"}`; el servidor responde
`{"type":"pong"}`. Tres timeouts consecutivos → el cliente reconecta.

**Request (cliente → servidor):**

```json
{"id": "<uuid4>", "method": "<CommandName>", "params": { ... }}
```

`method` resuelve contra `CommandRegistry` del plugin. `params` se pasa como JSON
literal al `IDjpCommand.Execute(doc, payloadJson)`.

**Response OK:**

```json
{"id": "<uuid4>", "result": { ... }}
```

**Response error:**

```json
{"id": "<uuid4>", "error": {"code": "<SLUG>", "message": "<texto>"}}
```

Códigos definidos: `AUTH_FAILED`, `COMMAND_NOT_FOUND`, `INVALID_ARGS`,
`LEVEL_NOT_FOUND`, `REVIT_API_ERROR`, `TRANSACTION_ROLLED_BACK`, `INTERNAL`.

**Dry-run:** los comandos de escritura aceptan `"apply": false` (default) y devuelven
`{"preview": {...}}` sin abrir `Transaction`. Solo con `"apply": true` explícito el
comando llama `tx.Start()`. Misma disciplina que las writes a Odoo.

## Flujo crítico: BOQ Revit → presupuesto Odoo

1. Usuario: "extrae BOQ del nivel Planta Baja y empújalo a la oferta OFERTA-042".
2. Claude invoca `revit_extract_boq(level="Planta Baja")`.
3. FastMCP → WS → Plugin C# → `Quantities.WallsByLevel` + `Quantities.FloorsByLevel`.
4. Retorno: `list[BoqLine]` con `{category, subcategory, qty, unit, material, revit_unique_id}`.
5. Claude invoca `qa_validate_boq(list)` → chequea YAML mapping, unidades, duplicados.
6. Claude invoca `odoo_upsert_budget_lines("OFERTA-042", list, dry_run=True)`.
7. Usuario revisa diff.
8. Claude invoca `odoo_upsert_budget_lines("OFERTA-042", list, dry_run=False)` → commit.
