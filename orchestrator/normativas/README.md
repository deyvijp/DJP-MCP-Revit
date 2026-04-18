# Normativas por país

Reglas normativas mínimas que el agente `architect_agent` consulta antes de
generar una distribución espacial en Revit. **Hoy**: archivos JSON estáticos.
**Mañana** (Ola 4): backend que fetchea/actualiza desde fuentes oficiales.

---

## Archivos

| País | Archivo | Fuente oficial | Estado |
|---|---|---|---|
| República Dominicana | `republica-dominicana.json` | [MIVED — Reglamentos Técnicos](https://mived.gob.do/reglamentos-tecnicos/) | Provisional (2026-04-18), valores `_verify: true` requieren revisión |
| Perú | `peru.json` | RNE — Reglamento Nacional de Edificaciones (SENCICO) | Pendiente |
| México | `mexico.json` | Normatividad de SEDATU / reglamentos estatales | Pendiente |

## Schema

Todos los archivos validan contra `schema/normativa-vivienda.schema.json`
(JSON Schema 2020-12). Campos obligatorios:

- `country`, `source`, `version`
- `hemisferio` (norte/sur)
- `retiros` (frontal, lateral, posterior — en metros)
- `dimensiones_minimas` (altura libre + ambientes.{dormitorio_principal,
  dormitorio_secundario, bano, cocina, sala_comedor, ...})
- `accesibilidad` (anchos, radios, pendientes)

Campos con sufijo `_verify: true` son **placeholders razonables** que el
agente marca como "requiere revisión humana" hasta que se confirmen contra
la fuente oficial.

## Convención de llenado

1. Leer el reglamento oficial (idealmente PDF directo). Citar artículos
   en `source.articles`.
2. Poner el valor real del reglamento.
3. Si no se pudo extraer, dejar el valor tipicamente aceptado + marcar
   `_verify: true` con `_notes` explicando el origen del estimado.
4. `version` = fecha ISO 8601 de última verificación.
5. Commit y PR — incluir link al PDF citado en la descripción del PR.

## Roadmap: de estático a dinámico

### Fase actual — JSON estático
`NormativaLoader` (ver `orchestrator/src/djp_mcp/agents/normativa_loader.py`)
lee estos archivos al inicializar el agente. Ideal para bootstrap y para
offline.

### Fase backend (Ola 4)
- Un servicio REST (Pilar D / Pilar E cruzados) expone
  `GET /api/normativa/{country}` con el mismo schema.
- Admins de MIVED / arquitectos senior actualizan vía panel admin.
- `NormativaLoader` cambia su backend de `FileSystemSource`
  a `HttpSource(url)` sin tocar la API que consume el agente.
- Cache local con TTL 24 h para offline resilience.

### Fase scraping (opcional, Ola 5)
- Worker que periódicamente scrapea mived.gob.do (Firecrawl) y detecta
  cambios en los reglamentos — notifica al admin para actualizar.

---

## Cómo usar desde el agente

```python
from djp_mcp.agents.normativa_loader import NormativaLoader

loader = NormativaLoader()  # defaults to FileSystemSource
norma = loader.load("República Dominicana")

# El agente inyecta el resumen en el contexto antes de proponer la distribución:
print(norma.retiros.frontal_m)            # → 3.0
print(norma.dimensiones_minimas.ambientes["dormitorio_principal"].area_min_m2)  # → 10.0

# Si un campo tiene _verify=True, el agente tiene que advertir al usuario.
if norma.retiros._verify:
    print("⚠️  Confirmar retiros con la ordenanza municipal.")
```

## Lista de reglamentos RD (para referencia del contributor)

Los siguientes PDFs están en https://mived.gob.do/reglamentos-tecnicos/ :

- **R-007**: Proyectar sin barreras arquitectónicas (Decreto 284-91)
- **R-008**: Instalaciones sanitarias (Decreto 572-10)
- **R-021**: Reglamento general de edificaciones y tramitación (Decreto 576-06)
- **R-024**: Estudios geotécnicos (Decreto 577-06)
- **R-027**: Mampostería estructural (Decreto 280-07)
- **R-033**: Hormigón armado (Decreto 50-12)

Los retiros frontales/laterales y densidades dependen de cada municipio
— el PR que los incorpore debe citar la ordenanza específica (Santo
Domingo Norte, DN, Santiago, etc.).
