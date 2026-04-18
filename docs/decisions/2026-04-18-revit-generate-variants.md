# ADR: `revit_generate_variants` — plantillas paramétricas para MVP

**Date:** 2026-04-18
**Status:** Accepted

## Context

El usuario final es un arquitecto profesional que pedirá flujos tipo *"dame 3 opciones para este lote con este programa"*. Hoy el MCP solo tiene lectura (`revit_extract_ifc_boq`). Falta el camino generativo: producir N variantes comparables (PNG + BOQ + métricas de cumplimiento) que sirvan en un encargo real, no en demo.

## Casos de uso objetivo (MVP debe resolver A y B; C y D diferidos)

- **A. Vivienda unifamiliar, lote rectangular.** Lote 10×20 m, retiros F/L/P, coef. edif., programa: 3 dorm / 2 baños / estac. 1. → 3 variantes (L / barra / patio).
- **B. Reforma/ampliación sobre IFC existente.** Agregar 1 dorm + baño. → 3 opciones (posterior / 2do piso parcial / anexa lateral) con BOQ diferencial.
- **C. Lote irregular con pendiente.** Trapecio + desnivel 1.5 m. → 3 estrategias (plataforma / escalonada / pilotes). *Post-MVP.*
- **D. Multifamiliar bajo.** 3 niveles, 6 deptos. *Post-MVP.*

## Options

1. **No-op.** Arquitecto genera variantes a mano; MCP solo lee. Descartada — no resuelve el pedido.
2. **Plantillas paramétricas + CommandSet C# mutador.** Biblioteca de `.rte` + familias compartidas, parámetros shared; MCP muta parámetros, duplica documento, exporta PNG+IFC+BOQ por variante.
3. **Dynamo + Generative Design.** Grafo Dynamo invocado headless desde el plugin.
4. **Layout solver puro en C#.** Packing de espacios desde cero con `Wall.Create`/`Floor.Create`.
5. **Híbrida (Opción 2 + micro-solver interno de tabiques).** Plantilla fija envolvente y zonificación; solver ligero reubica tabiques según adyacencias del brief.

## Scoring

| Opción | API risk | Token cost | Reversibilidad | Dev effort | Apto MVP |
|---|---|---|---|---|---|
| 1 No-op | — | — | — | 0 | ❌ |
| 2 Plantillas | Bajo | Bajo | Alta (cada variante en .rvt aislado) | Medio (4–6 sem) | ✅ |
| 3 Dynamo | Medio (headless frágil 2025.x) | Medio | Media | Alto inicial | ❌ |
| 4 Solver C# | Alto (aperturas/MEP rompen) | Bajo | Alta | Muy alto (3–6 meses) | ❌ |
| 5 Híbrida | Medio | Bajo | Alta | Alto (Op.2 + 6–8 sem) | Fase 2 |

## Decision

**Opción 2 — Plantillas paramétricas + CommandSet C# mutador** para MVP, con camino claro a Opción 5 en Fase 2.

Razones:
- Predecible y defendible ante cliente: cada variante parte de una tipología revisada por arquitecto, no de un solver opaco. "100% funcional" se logra antes con plantillas curadas que con generativo puro.
- Bajo riesgo Revit API: usa `Transaction`/`TransactionGroup` estándar, `ElementTransformUtils`, shared parameters — todo estable 2024–2026.
- Encaja con arquitectura existente: nuevo `CommandSet` hot-loadable en `plugin-csharp/`, nuevo sub-server `revit/variants` en `orchestrator/`, sin tocar el resto.

La Opción 5 (micro-solver de tabiques sobre plantilla) es la ruta natural de evolución una vez que Opción 2 esté en producción y haya feedback de arquitecto real.

## Revit-specific checks

- **Transaction:** `TransactionGroup` *assimilated* por variante; creación de elementos dentro de `Transaction` hijo. Rollback si falla validación.
- **Thread:** corre vía `ExternalEvent` — MCP llama desde WebSocket, no contexto UI.
- **ForgeTypeId:** obligatorio (`UnitTypeId.SquareMeters`, `SpecTypeId.Length`). ForgeTypeId estable desde 2022, compatible con baseline 2024.
- **Multi-año:** plantillas `.rte` compiladas 3 veces (2024/2025/2026), mismo shared parameters file, compilación condicional `#if REVIT2024/2025/2026` en el CommandSet.

## Consequences

- Se crea `plugin-csharp/templates/` con `.rte` + familias + shared parameters (versionado Git LFS).
- Nuevo CommandSet `VariantGenerator` expuesto vía WS al orchestrator.
- Nuevo sub-server FastMCP `revit/variants` con tool `revit_generate_variants(lot, program, constraints, n=3, apply=False)`.
- Contrato de salida por variante: `{variant_id, thumbnail_png, ifc_path, boq: [...], compliance: {coef_edif, retiros, altura, area_libre}}`.
- Compliance checker se implementa en Python (más rápido iterar normativa local) — no en C#.
- Casos C y D requieren ADR propio cuando lleguen.

## Superseded by

_none yet_
