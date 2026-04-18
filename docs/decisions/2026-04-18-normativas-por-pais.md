# ADR: Normativas por país como JSON estático → backend

**Fecha**: 2026-04-18
**Status**: Decidido (Fase estática implementada)
**Contexto**: `docs/plans/2026-04-18-revit-full-coverage-matrix.md` §3,
`docs/decisions/2026-04-18-agent-sdk-not-skill.md`

## Decisión

El `architect_agent` consulta normativas locales en dos fases evolutivas:

1. **Fase estática (hoy)**: archivos JSON en `orchestrator/normativas/{pais}.json`
   validados contra `normativas/schema/normativa-vivienda.schema.json`.
   Fuente: extracción manual / semi-manual de reglamentos oficiales.

2. **Fase backend (Ola 4)**: un servicio REST administrado expone el mismo
   schema vía `GET /api/normativa/{country}`. Admins actualizan desde panel
   web. `NormativaLoader` cambia el `NormativaSource` de
   `FileSystemSource` a `HttpSource` sin refactor del agente.

Contratos entre fases: el dataclass `Normativa` y la interfaz
`NormativaSource` son estables.

## Opciones consideradas

1. **Prompting duro** (normativa embebida en system prompt)
   - ❌ Imposible escalar a N países
   - ❌ Imposible actualizar sin redeploy del agent

2. **RAG sobre PDFs oficiales** (Firecrawl + Qdrant)
   - ✅ Auto-actualizable
   - ❌ Latencia en cada call; valores numéricos exactos pueden perder
     precisión al vectorizar
   - ✅ Válido como complemento (Ola 5) para capturar cambios

3. **JSON estático hoy, backend mañana** ← **ELEGIDO**
   - ✅ Determinístico, auditable (git blame por archivo)
   - ✅ Offline-friendly
   - ✅ Upgrade path claro al backend
   - ❌ Requiere mantenimiento manual mientras no haya backend

## Justificación

- Los reglamentos técnicos cambian poco (años), así que un JSON git-versionado
  es adecuado como punto de partida.
- Los valores numéricos (retiros, áreas mínimas) exigen precisión — un RAG
  los pierde.
- El schema estable permite que el cliente (agent) no cambie cuando migremos
  al backend.

## Contratos públicos del módulo

```python
loader = NormativaLoader()               # default → FileSystemSource
norma = loader.load("República Dominicana")

# Accesores tipados (dataclass frozen):
norma.retiros.frontal_m
norma.dimensiones_minimas.ambientes["dormitorio_principal"].area_min_m2
norma.accesibilidad.ancho_pasillo_m

# Warnings (agregados desde todos los `_verify: true` del JSON):
norma.warnings_for_agent()   # str multilinea para incluir en respuesta
```

## Convención para completar valores `_verify: true`

Los campos marcados así son placeholders. El workflow para confirmarlos:

1. Descargar el PDF oficial (ej. `R-021` desde MIVED.gob.do).
2. Localizar el artículo pertinente.
3. Actualizar el valor en el JSON y quitar el flag `_verify`.
4. Agregar `source.articles` con la cita exacta.
5. Bump `version` a ISO date actual.
6. PR con link al PDF.

## Próximas normativas priorizadas

1. **Perú** (`peru.json`) — RNE Norma A.020 Vivienda + A.120 Accesibilidad
2. **México** (`mexico.json`) — NOM federal + RCDF Reglamento CDMX
3. **Colombia** (`colombia.json`) — Ley 400 + NSR-10

## Consecuencias

- Nueva dependencia conceptual: todo `architect_agent.run(brief)` acepta
  `country: str` obligatorio.
- El agente debe siempre imprimir `norma.warnings_for_agent()` al final
  de su output — es parte del contrato UX.
- El backend (Ola 4) es ahora un entregable explícito con schema comprometido.
