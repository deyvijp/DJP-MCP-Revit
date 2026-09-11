# Gap Analysis: camino a 100% de exactitud

**Fecha**: 2026-04-18
**Contexto**: caso real — replicar `plano1.jpeg` (duplex 9×11m) fallando ~10-20% en precisión.
**Objetivo**: identificar TODO lo que falta para que el MCP replique cualquier plano existente sin error.

---

## 1. Diagnóstico del fallo actual

El caso del `plano1.jpeg` falló en 4 niveles:

| Nivel | Problema | Causa raíz |
|---|---|---|
| **Entrada** | Imagen JPG no-vectorial | No tenemos parser DWG/DXF/PDF vectorial |
| **Interpretación** | Confundí pasillo central vs party wall | No tenemos vision AI que distinga elementos arquitectónicos |
| **Escalado** | 50 px/m es aproximado (±10%) | Un solo punto de referencia (closet 0.60) sin cross-check |
| **Verificación** | Construí sin poder ver resultado | Falta `View.ExportPng` para feedback loop |

Y cuando te equivocás, **no podés corregir** porque falta:
- `Modify.MoveElement`
- `Modify.FlipElement`
- `Query.GetElementAt` / `Query.ListWalls`

---

## 2. Los 5 pilares para 100% de exactitud

### Pilar A — Entrada precisa (qué leer)

**Estado: 0% implementado. Dependemos de imágenes JPG → inevitablemente impreciso.**

| Falta | Impacto | Complejidad | Ola |
|---|---|---|---|
| DWG/DXF parser | 100% exacto si el user lo tiene | Media — usar `ezdxf` (Python) | 1.7 |
| PDF vector import | 98% exacto | Media — `pypdf2` + extracción de vectores | 1.7 |
| **OCR de cotas** en imagen raster | Extrae números "3.50", "0.60" automático | Media — Tesseract / Claude Vision | 2.0 |
| Vectorización de bitmap (Hough lines) | Detecta muros como segmentos | Alta — OpenCV | 2.1 |
| IFC import | Universal BIM | Ya lo tenemos parcial | 1.7 |

**Decisión estratégica**: sin al menos UNO de estos, tener 100% exacto desde una imagen raster es imposible. La heurística humana + escala en un punto siempre tendrá error.

### Pilar B — Interpretación inteligente (entender qué ves)

**Estado: 0%. Hoy interpreto yo manualmente.**

| Falta | Impacto | Cómo |
|---|---|---|
| **Vision agent especializado** | Identifica wall/door/window/room label | Claude 4.7 con prompt arquitectónico + la imagen |
| Detección de escala automática | Encuentra la barra de escala o cota externa | Regex + OCR sobre PDF, o prompting en Claude |
| Reconocimiento de elementos (BIM objects) | "Esto es un inodoro, esto una cama" | Claude vision con ejemplos |
| Topología de circulación | "Pasillo central → 4 puertas → 4 dormis" | Graph reasoning + Claude |

**Decisión**: es lo que falta para "leer un plano como arquitecto". Hoy dependo de que TÚ me describas lo que no ves bien.

### Pilar C — Feedback loop visual (ver lo que hiciste)

**Estado: 0% (en desarrollo ahora mismo).**

| Falta | Impacto | Tiempo |
|---|---|---|
| `View.ExportPng` | Ves el PNG inline acá | ~30 min (codeado parcialmente) |
| Comparación automática de PNGs | "Resultado vs imagen referencia, diff 15%" | Medio — pixel diff + SSIM |
| View.Create3D + ExportPng | Para variantes comparables en 3D | ~30 min |
| Auto-zoom + crop region control | Plano legible | Parte de ExportPng |

**Sin ExportPng, el workflow es ciego:** yo construyo, tú miras en Revit, tú describes, yo corrijo. Con ExportPng: yo construyo → veo → corrijo automáticamente.

### Pilar D — Corrección iterativa (arreglar sin rehacer)

**Estado: 10% (solo DeleteElement).**

| Falta | Impacto | Ola |
|---|---|---|
| `Modify.MoveElement(id, dx, dy)` | "Movete 0.3m a la derecha" | 1.5 |
| `Modify.FlipElement(id, axis)` | Orientación de puerta | 1.5 |
| `Modify.RotateElement(id, angle, center)` | Rotar 90° | 1.5 |
| `Modify.MirrorElement(id, line)` | Replicar apt izq como der | 1.5 |
| `Modify.AlignElement(id, ref_id)` | Alinear puertas | 1.6 |
| `Modify.PasteAligned*` | Replicar planta entre niveles | 1.6 |
| `Modify.OffsetWall(id, distance)` | Ajustar paredes paralelas | 1.6 |

### Pilar E — Validación y self-check (saber si quedó bien)

**Estado: 0%.**

| Falta | Impacto |
|---|---|
| `Query.ListWalls/ListRooms/ListDoors` (conocer estado) | En desarrollo |
| `Query.GetElementAt(x,y)` | "¿qué hay acá?" |
| `Query.CompareToReference(image_path)` | PNG diff contra imagen |
| `Validate.RoomsAreBounded()` | ¿Todos los rooms están cerrados? |
| `Validate.DoorsInWalls()` | ¿Puertas están en muros hosts correctos? |
| `Validate.NormativaCompliance(country)` | Compliance vs RD normativa |
| `Validate.DimensionalIntegrity()` | ¿Suman las cotas? |

---

## 3. Agente orquestador — el cerebro faltante

Los 5 pilares son **primitivas**. Lo que falta es el **agente que las usa en loop** (decidido en ADR Ola 3):

```
architect_agent.run(task="replicate plano1.jpeg"):
    1. Vision agent → parse image → JSON con walls/rooms/doors/dims
    2. Scale calibration → pedir user si hay ambigüedad
    3. Plan execution (loop):
        a. Build primitives (walls, rooms, doors)
        b. ExportPng
        c. Compare vs source image (SSIM + anomaly detection)
        d. If diff > threshold: MoveElement / corrections
        e. Repeat until diff < 3% OR max iterations reached
    4. Validate.NormativaCompliance
    5. Return final PNG + report of deviations
```

Hoy este loop NO EXISTE. Yo lo hago manualmente y por eso hay errores.

---

## 4. Orden concreto de ataque (roadmap actualizado)

### Sprint 1 (próximas 2-3 horas — esto)
1. ✅ `FailuresAccessor` (hecho — stop dialog)
2. 🔄 `View.ExportPng` (codeado parcial)
3. `Query.{ListWalls,ListRooms,ListDoors,GetElementAt}`
4. `Modify.{MoveElement,FlipElement}`
5. Deploy + verificar con Opción E re-trazada

### Sprint 2 (~1 día)
6. `Architecture.{CreateWindow,CreateOpening,CreateStair}`
7. `Modify.{RotateElement,MirrorElement,CopyElement}`
8. `Family.{ListLoaded,Load,DuplicateType}`
9. Vision agent stub: Claude con imagen + prompt arquitectónico → JSON estructurado

### Sprint 3 (~2 días)
10. `docs/recipes/` — cookbook de patrones validados
11. **PDF vector parser** (`pypdf2`) — para planos en PDF
12. Comparación automática ExportPng vs imagen referencia
13. Agent loop completo de replicación

### Sprint 4 (~3 días)
14. **DWG/DXF import** via `ezdxf` — el game-changer para planos profesionales
15. RAG Firecrawl sobre revitapidocs + manual de Revit
16. Design Options para variantes paralelas

---

## 5. Respuesta directa al caso actual

**Para replicar `plano1.jpeg` al 100% HOY necesitás una de estas 3 cosas:**

1. **El DWG/DXF original** del plano (si el arquitecto lo tiene) → 5 min, exacto
2. **El PDF con vectores** (no scan) → 10 min, 99% exacto
3. **Yo + vision loop + vos corrigiendo** → 30-60 min, 95% exacto posible

**Sin ninguna**, lo máximo que puedo es ~90% (lo que logré hoy) con puertas y closets aproximados.

**Realistic MVP hoy (sin tools nuevas):**
- Me pasás las cotas clave por texto: "dormi2 es 3.20×2.70m", "pasillo central es 1.10m ancho", "entry a y=0.5 desde esquina"
- Con 5-10 medidas, replico al cm exacto.

---

## 6. Qué voy a hacer ahora

**Dos caminos:**

**A — Seguir implementando el Sprint 1** (FailuresAccessor ✅, ExportPng, Query.*, Modify.*). Tiempo: ~2h. Valor: desbloquea TODO el loop de verificación + corrección.

**B — Replicar plano1.jpeg ahora con las herramientas existentes** si me pasás 5-10 medidas clave (ancho de apto, alto, dimensiones de dormis, cocina, ancho pasillo, stair, etc.). Sin tools nuevas. Tiempo: 20 min.

**Mi recomendación: B ahora, A después.** Con las medidas reales el plano sale al cm. Después codeamos el Sprint 1 para que el PRÓXIMO plano sea autónomo.
