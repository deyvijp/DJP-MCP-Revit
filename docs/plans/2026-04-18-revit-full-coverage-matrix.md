# Matriz de cobertura completa Revit → MCP

**Fecha**: 2026-04-18
**Autor**: DJP + Claude
**Propósito**: mapear cada herramienta del ribbon de Revit (y los workflows
profesionales asociados) a un command del plugin o tool del orchestrator,
con prioridad y Ola asignada. Objetivo: **MCP top-1, fluido, 100% certero**.

Complementa `2026-04-18-roadmap-3-olas.md` con el detalle de SUPERFICIE.

---

## 1. Filosofía — qué significa "100% certero"

Revit falla silenciosamente a cada rato si no respetás 4 reglas; nuestro MCP
las hace obligatorias:

1. **Discovery antes que mutación** — nunca crear un muro sin saber qué
   niveles/tipos existen. Toda tool write llama a `Query.*` primero en
   modo composición. El LLM no hardcodea nombres.
2. **Dry-run por defecto** — toda operación que muta devuelve preview con
   ids resueltos, conteos y mensaje de error anticipado si algo no cierra.
   `apply=True` es un acto explícito.
3. **Transaction + rollback obligatorio** — el wrapper del command wrappea
   transacción con rollback automático en excepción. Nunca un write fuera
   de transacción.
4. **Contratos tipados** — cada command especifica schema JSON con
   `dry_run`, `errors_as_data` (no tira excepción, devuelve objeto
   estructurado). El LLM puede razonar sobre el error sin parsear texto.

Y una quinta regla operacional:

5. **Session state observable** — en Ola 3, cada variante/proyecto mantiene
   un mapa `logical_name → element_id` persistido. "El dormi 1 de la
   variante B" es una referencia estable.

---

## 2. Mapeo completo ribbon Arquitectura

### 2.1 Ribbon: **Arquitectura** (pestaña principal)

| Herramienta UI Revit | Command plugin propuesto             | Prioridad | Ola   | Notas                                    |
|----------------------|--------------------------------------|-----------|-------|------------------------------------------|
| Muro                 | `Architecture.CreateWall` ✅          | Crítica   | 0     | Hecho                                    |
| Muro compuesto       | `Architecture.CreateCompoundWall`     | Media     | 1.6   | Acepta lista de capas                    |
| Puerta               | `Architecture.CreateDoor`             | Crítica   | 1.3   | Necesita `Architecture.LoadFamily`       |
| Ventana              | `Architecture.CreateWindow`           | Crítica   | 1.3   | Ídem                                     |
| Componente           | `Architecture.PlaceComponent`         | Media     | 1.5   | Mobiliario, sanitarios, etc. (loadable)  |
| Pilar arquitectónico | `Architecture.CreateColumn`           | Alta      | 1.4   | Distinto de pilar estructural            |
| Techo (por perímetro)| `Architecture.CreateRoofByFootprint`  | Alta      | 1.4   | Acepta boundary + slopes por edge        |
| Techo (por extrusión)| `Architecture.CreateRoofByExtrusion`  | Media     | 1.7   | Para roofs complejos                     |
| Suelo                | `Architecture.CreateFloor`            | Crítica   | 1.4   | Losa de piso                             |
| Falso techo          | `Architecture.CreateCeiling`          | Media     | 1.6   | Ceiling (diferente a Floor invertido)    |
| Muro cortina         | `Architecture.CreateCurtainWall`      | Media     | 2.1   | Más complejo — requiere grids + mullions |
| Rejilla cortina      | `Architecture.AddCurtainGrid`         | Baja      | 2.1   | Partition lines del curtain wall         |
| Montante             | `Architecture.AddMullion`             | Baja      | 2.1   |                                          |
| Barandilla           | `Architecture.CreateRailing`          | Media     | 1.6   | En host line                             |
| Rampa                | `Architecture.CreateRamp`             | Media     | 1.6   |                                          |
| Escalera             | `Architecture.CreateStair`            | Alta      | 1.6   | StairType → sketch → auto-generate       |
| Texto modelo         | `Architecture.CreateModelText`        | Baja      | 2.2   |                                          |
| Línea modelo         | `Architecture.CreateModelLine`        | Media     | 1.5   | Para referencias y sketches              |
| Habitación           | `Architecture.CreateRoom` ✅          | Crítica   | 0     | Hecho                                    |
| Separación habitación| `Architecture.CreateRoomSeparator`    | Media     | 1.5   | Línea no-muro que bounds room            |
| Etiqueta habitación  | `Annotation.CreateRoomTag` ✅         | Crítica   | 0     | Hecho (parte de CreateRoom)              |
| Área                 | `Architecture.CreateArea`             | Media     | 1.7   | Análoga a Room pero en AreaPlan          |
| Límite de área       | `Architecture.CreateAreaBoundary`     | Media     | 1.7   |                                          |
| Esquema color        | `Architecture.ApplyColorScheme`       | Baja      | 2.3   | Código de colores por room type          |
| Hueco vertical       | `Architecture.CreateShaft`            | Media     | 1.6   | Hueco multi-nivel                        |
| Nivel                | `Architecture.CreateLevel`            | Crítica   | 1.2   | Fundamental para multi-piso              |
| Rejilla              | `Architecture.CreateGrid`             | Alta      | 1.2   | Estructural/arquitectónico               |
| Plano de referencia  | `Architecture.CreateRefPlane`         | Media     | 1.5   |                                          |

### 2.2 Ribbon: **Modificar** (selección, edición)

**Esta pestaña es donde un arquitecto vive el 40% del tiempo.** Sin ella
el MCP no puede iterar.

| Herramienta UI Revit | Command plugin propuesto            | Prioridad | Ola  |
|----------------------|-------------------------------------|-----------|------|
| Seleccionar          | `Query.Select{ById,ByType,ByRegion}`| Crítica   | 1.2  |
| Filtro               | `Query.FilterElements`              | Alta      | 1.2  |
| Mover                | `Modify.MoveElements`               | Crítica   | 1.5  |
| Copiar               | `Modify.CopyElements`               | Crítica   | 1.5  |
| Rotar                | `Modify.RotateElements`             | Crítica   | 1.5  |
| Simetría (eje)       | `Modify.MirrorByAxis`               | Alta      | 1.5  |
| Simetría (línea)     | `Modify.MirrorByLine`               | Alta      | 1.5  |
| Matriz lineal        | `Modify.ArrayLinear`                | Alta      | 1.6  |
| Matriz radial        | `Modify.ArrayRadial`                | Media     | 1.6  |
| Alinear              | `Modify.Align`                      | Alta      | 1.6  |
| Dividir              | `Modify.SplitElement`               | Alta      | 1.6  |
| Recortar / Extender  | `Modify.TrimOrExtend`               | Alta      | 1.6  |
| Desplazamiento       | `Modify.Offset`                     | Alta      | 1.6  |
| Bloquear / Desbloquear| `Modify.Pin`, `Modify.Unpin`       | Media     | 1.7  |
| Igualar propiedades  | `Modify.MatchTypeProperties`        | Media     | 1.7  |
| Pintar               | `Modify.Paint`                      | Baja      | 2.3  |
| Eliminar             | `Architecture.DeleteElement` ✅     | Crítica   | 0    | Hecho |
| Agrupar              | `Modify.CreateGroup`                | Alta      | 2.1  |
| Desagrupar           | `Modify.UngroupElement`             | Alta      | 2.1  |
| Copiar a portapapeles| `Modify.CopyToClipboard`            | Alta      | 1.6  | Para usar con PasteAligned |
| Pegar alineado       | `Modify.PasteAligned{SameLevel,SelectedLevel,PickedLevel,CurrentView}` | **Crítica** | 1.6 | **Replicar entre niveles** — lo que el user pidió |

**La familia `PasteAligned` es central** para el workflow "replicar planta
tipo en 5 pisos": copia + paste-aligned-selected-levels.

### 2.3 Ribbon: **Anotar**

| Herramienta UI Revit    | Command plugin propuesto                 | Prioridad | Ola  |
|-------------------------|------------------------------------------|-----------|------|
| Cota alineada           | `Annotation.CreateLinearDimension` ✅    | Crítica   | 0    | Hecho |
| Cota lineal             | Idem (misma API)                         | Crítica   | 0    | Hecho |
| Cota angular            | `Annotation.CreateAngularDimension`      | Alta      | 1.7  |
| Cota radial             | `Annotation.CreateRadialDimension`       | Media     | 1.7  |
| Cota de diámetro        | `Annotation.CreateDiameterDimension`     | Media     | 1.7  |
| Cota de longitud arco   | `Annotation.CreateArcLengthDimension`    | Baja      | 2.2  |
| Cota elevación          | `Annotation.CreateSpotElevation`         | Alta      | 1.7  |
| Cota coordenada         | `Annotation.CreateSpotCoordinate`        | Media     | 2.2  |
| Cota pendiente          | `Annotation.CreateSpotSlope`             | Media     | 2.2  |
| Línea detalle           | `Annotation.CreateDetailLine`            | Media     | 1.6  |
| Región relleno          | `Annotation.CreateFilledRegion`          | Media     | 1.6  |
| Componente detalle      | `Annotation.PlaceDetailComponent`        | Baja      | 2.2  |
| Aislamiento             | `Annotation.DrawInsulation`              | Baja      | 2.3  |
| Nube revisión           | `Annotation.CreateRevisionCloud`         | Baja      | 2.3  |
| Texto                   | `Annotation.CreateTextNote` ✅           | Crítica   | 0    | Hecho |
| Etiqueta por categoría  | `Annotation.TagByCategory`               | Crítica   | 1.3  | Etiqueta todas las puertas, por ej. |
| Etiqueta en sitio       | `Annotation.TagAtPoint`                  | Alta      | 1.3  |
| Etiqueta material       | `Annotation.TagMaterial`                 | Media     | 2.2  |
| Etiqueta habitación     | Ya en `Architecture.CreateRoom` ✅       | —         | 0    |
| Etiqueta área           | `Annotation.CreateAreaTag`               | Media     | 1.7  |
| Nota clave              | `Annotation.CreateKeynote`               | Baja      | 2.3  |
| Símbolo                 | `Annotation.PlaceSymbol`                 | Baja      | 2.3  |

### 2.4 Ribbon: **Vista**

| Herramienta UI Revit    | Command plugin propuesto                    | Prioridad | Ola  |
|-------------------------|---------------------------------------------|-----------|------|
| Vista 3D default        | `View.Create3DDefault`                      | **Crítica** | 1.1  | Para ExportPng axonométrico |
| Vista 3D cámara         | `View.CreateCamera`                         | Alta      | 1.5  | POV arquitectónico |
| Vista 3D walkthrough    | `View.CreateWalkthrough`                    | Baja      | 2.3  |
| Sección                 | `View.CreateSection`                        | **Crítica** | 1.4  | Corte necesario para documentación |
| Alzado                  | `View.CreateElevation`                      | Crítica   | 1.4  |
| Llamada / detalle       | `View.CreateCallout`                        | Media     | 1.7  |
| Vista plano             | `View.CreatePlanView`                       | Alta      | 1.2  | Por nivel |
| Vista RCP (techo)       | `View.CreateCeilingPlanView`                | Media     | 1.6  |
| Vista área              | `View.CreateAreaPlanView`                   | Baja      | 2.2  |
| Vista borrador          | `View.CreateDraftingView`                   | Media     | 1.7  |
| Leyenda                 | `View.CreateLegend`                         | Baja      | 2.3  |
| Planificación (schedule)| `View.CreateSchedule`                       | **Crítica** | 1.7  | Tabla de muros, puertas, rooms — export tabular al arquitecto |
| Renderizar              | `View.Render`                               | Media     | 2.2  |
| Exportar PNG            | `View.ExportPng`                            | **Crítica** | 1.1  | **Quick win inmediato** |
| Exportar DWG            | `View.ExportDwg`                            | Alta      | 1.7  |
| Exportar IFC            | `View.ExportIfc`                            | Alta      | 1.7  | Para interop con otros BIM |
| Exportar PDF            | `View.ExportPdf`                            | Alta      | 1.7  |
| Activar vista           | `View.ActivateView`                         | Crítica   | 1.1  |
| Región recorte          | `View.{SetCropBox,CropOnOff}`               | Alta      | 1.2  |
| Visibilidad / Gráficos  | `View.{HideCategory,IsolateCategory,Override}`| Alta    | 1.7  |
| Plantilla vista         | `View.ApplyViewTemplate`                    | Alta      | 1.7  |
| Escala                  | `View.SetViewScale`                         | Media     | 1.6  |
| Nivel detalle           | `View.SetDetailLevel`                       | Media     | 1.6  |
| Estilo visual           | `View.SetVisualStyle`                       | Media     | 1.6  | Wireframe/Hidden Line/Shaded/Realistic |
| Hoja (plotsheet)        | `View.CreateSheet`                          | Alta      | 1.7  | Para emitir planos |
| Insertar vista en hoja  | `View.PlaceViewOnSheet`                     | Alta      | 1.7  |

### 2.5 Ribbon: **Insertar**

| Herramienta UI Revit    | Command plugin propuesto                    | Prioridad | Ola  |
|-------------------------|---------------------------------------------|-----------|------|
| Vincular Revit          | `Insert.LinkRevit`                          | Media     | 2.1  | Multi-disciplina |
| Vincular CAD            | `Insert.LinkCad`                            | Alta      | 1.7  | Base CAD del terreno |
| Vincular IFC            | `Insert.LinkIfc`                            | Alta      | 2.1  |
| Importar CAD            | `Insert.ImportCad`                          | Alta      | 1.7  |
| Importar IFC            | `Insert.ImportIfc`                          | Media     | 2.1  |
| Imagen                  | `Insert.PlaceImage`                         | Baja      | 2.3  | Logo, renders externos |
| Cargar familia          | `Insert.LoadFamily(path)`                   | **Crítica** | 1.3  | Puertas, ventanas, muebles |
| Cargar familia Autodesk | `Insert.LoadFamilyFromLibrary(name)`        | Alta      | 1.3  | Biblioteca online |
| Cargar como grupo       | `Insert.LoadAsGroup`                        | Media     | 2.1  |
| Gestionar vínculos      | `Insert.ManageLinks`                        | Media     | 2.1  |

### 2.6 Ribbon: **Gestionar**

| Herramienta UI Revit    | Command plugin propuesto                    | Prioridad | Ola  |
|-------------------------|---------------------------------------------|-----------|------|
| Información proyecto    | `Project.GetInfo`, `Project.SetInfo`        | Media     | 1.7  |
| Parámetros proyecto     | `Project.{CreateParameter,SetParameter}`    | Media     | 2.1  |
| Parámetros compartidos  | `Project.LoadSharedParameters`              | Media     | 2.1  |
| Transferir estándares   | `Project.TransferProjectStandards`          | Baja      | 2.3  |
| Purgar sin usar         | `Project.PurgeUnused`                       | Alta      | 1.7  | Mantener archivo liviano |
| Unidades proyecto       | `Project.{GetUnits,SetUnits}`               | **Crítica** | 1.1  | El user quiere metros, no mm |
| Forzados / snaps        | `Project.SetSnaps`                          | Baja      | 2.3  |
| Estilos objetos         | `Project.SetObjectStyles`                   | Media     | 2.2  |
| Materiales              | `Project.{ListMaterials,CreateMaterial,AssignMaterial}` | Alta | 1.7 |
| Fases                   | `Project.{ListPhases,CreatePhase,SetPhase}` | Alta      | 2.1  | Existente/Demolición/Nueva |
| Opciones de diseño      | `Project.{CreateDesignOption,SetActiveOption,MoveElementsToOption}` | **Crítica** | 3.1 | **Base de variantes Ola 3** |
| Subproyectos (worksets) | `Project.{CreateWorkset,AssignToWorkset}`   | Baja      | 2.3  | Multi-usuario — no prioridad residencial |

### 2.7 Ribbon: **Masa y emplazamiento**

| Herramienta UI Revit    | Command plugin propuesto                    | Prioridad | Ola  |
|-------------------------|---------------------------------------------|-----------|------|
| Superficie topográfica  | `Site.CreateToposurface`                    | Alta      | 2.2  | Terreno |
| Plataforma              | `Site.CreateBuildingPad`                    | Media     | 2.2  |
| Subregión               | `Site.CreateSubregion`                      | Media     | 2.2  |
| Componente sitio        | `Site.PlaceSiteComponent`                   | Baja      | 2.3  | Árboles, bancos |
| Masa conceptual         | `Massing.CreateConceptualMass`              | Baja      | 3.2  |
| Muro por masa           | `Massing.WallByFace`                        | Baja      | 3.2  |

---

## 3. Capacidades transversales (no están en ribbon pero son críticas)

### 3.1 Gestión de Familias y Tipos (Type Catalog)

**La mayor fuente de errores en Revit API** — hardcodear nombres de tipo
("Generic 200mm") falla en locale ES; hardcodear FamilySymbol falla si no
está cargado. Hay que tratarlo como infraestructura.

| Capacidad                               | Command plugin                         | Prioridad | Ola  |
|-----------------------------------------|----------------------------------------|-----------|------|
| Listar familias cargadas                | `Family.ListLoaded`                    | Crítica   | 1.3  |
| Listar tipos de una familia             | `Family.ListTypes(family_name)`        | Crítica   | 1.3  |
| Cargar familia desde archivo            | `Family.Load(rfa_path)`                | Crítica   | 1.3  |
| Activar símbolo (FamilySymbol.Activate) | `Family.ActivateSymbol(type_id)`       | Crítica   | 1.3  |
| Duplicar tipo                           | `Family.DuplicateType(src_id, new_name)`| Alta     | 1.4  |
| Editar parámetros tipo                  | `Family.SetTypeParameter`              | Alta      | 1.7  |
| Librería de defaults (wall/door/window) | `Family.ResolveDefault(category)`      | Crítica   | 1.3  | Evita hardcoding |

**Composición semántica en Python**: `revit_ensure_family_loaded(name, search_paths)`
que llama a `Family.ListLoaded`, si no está carga desde
`C:\ProgramData\Autodesk\RVT 2024\Libraries\Spanish Intl\Puertas\*.rfa`
y activa el símbolo antes de devolver el id.

### 3.2 Phases (fases de construcción)

Fundamental para obras reales:
- `Query.ListPhases` → `[{id, name, order}]`
- `Project.SetElementPhaseCreated` / `SetElementPhaseDemolished`
- Filtros: `Query.ElementsByPhase(phase_id)`

### 3.3 Design Options (base de variantes)

**Es la feature nativa de Revit para N propuestas en el mismo proyecto**.
Preferible a N archivos separados.

- `Project.CreateDesignOptionSet(name)`
- `Project.AddDesignOption(set_id, name)`
- `Project.SetActiveOption(option_id)` — nuevas creaciones van a esta option
- `Project.MoveElementsToOption(ids, option_id)`
- `Query.ListDesignOptions` → estructura jerárquica

Ola 3 del roadmap depende 100% de estas primitivas.

### 3.4 Schedules (tablas automatizadas)

| Capacidad                | Command plugin                               |
|--------------------------|----------------------------------------------|
| Crear schedule           | `Schedule.Create(category, fields, filters, sort)` |
| Listar schedules         | `Query.ListSchedules`                        |
| Leer datos schedule      | `Schedule.GetData(schedule_id)` → matriz     |
| Exportar a CSV           | `Schedule.ExportCsv(id, path)`               |
| Export a Odoo            | (orchestrator) `odoo_sync_schedule` — Pilar D|

### 3.5 Consultas espaciales (clave para workflow LLM)

| Capacidad                            | Command plugin                          |
|--------------------------------------|-----------------------------------------|
| Elemento en un punto                 | `Query.GetElementAtPoint(x,y,level)`    |
| Elementos en un rectángulo           | `Query.GetElementsInRegion(bbox, level)`|
| Elementos dentro de un room          | `Query.GetElementsInRoom(room_id)`      |
| Room que contiene un punto           | `Query.GetRoomAtPoint(x,y,level)`       |
| Muros adyacentes a otro              | `Query.GetAdjacentWalls(wall_id)`       |
| Elementos intersectando una curva    | `Query.GetElementsIntersecting(curve)`  |
| Bounding box de elemento             | `Query.GetBoundingBox(element_id)`      |
| Ubicación / geometría / curva        | `Query.GetLocationCurve(wall_id)`       |

Estas queries son **la diferencia** entre "MCP que crea cosas" y "MCP que
opera como arquitecto senior". Sin ellas, el LLM no puede razonar sobre un
modelo existente.

### 3.6 Undo / Redo

- `History.Undo(n=1)` — llama `doc.Undo` o equivalente
- `History.Redo(n=1)`
- `History.GetTransactionLog()` → lista de las últimas transacciones

Revit tiene undo stack per-document. Exponerlo permite al agente revertir
propuestas rechazadas sin eliminar manualmente.

### 3.7 Import/Export masivo

- `Export.All{Pdf,Dwg,Ifc,Png}(sheets_filter, output_dir)` — batch
- `Import.IfcWithMapping(ifc_path)` — viene del mundo IFC dev que ya tenemos

### 3.8 Validación del modelo

Antes de commits importantes:
- `Validate.RoomsAreBounded` — todos los rooms tienen límite cerrado
- `Validate.DuplicateElements` — detecta overlap sospechoso
- `Validate.UnboundedCurves` — walls/lines sin endpoint
- `Validate.MissingTypeProperties`

Devuelven warnings estructurados, no fallan. El agente decide si corregir.

---

## 4. Estrategia de aprendizaje — cómo llegar a "certero"

### 4.1 Ingesta documentación con Firecrawl (Pilar E)

Sitios a indexar:
1. **`revitapidocs.com`** (Revit 2024 + 2025) — API reference completo
2. **`docs.autodesk.com/RVT`** — user manual (side-by-side con API)
3. **`thebuildingcoder.typepad.com`** — ejemplos prácticos de Jeremy Tammik
4. **GitHub: `DynamoDS/DynamoRevit`** — patrones canónicos
5. **GitHub: `eirannejad/pyRevit`** — 200+ scripts usables como snippets
6. **GitHub: `Autodesk/revit-macro-samples`** — muestras oficiales

**Pipeline de ingesta** (`orchestrator/scripts/build_rag_index.py`):
- Firecrawl crawl → markdown
- Chunking por sección API
- Embeddings (Voyage/OpenAI) → Qdrant (`docker-compose up`)
- Metadata: `{url, category, revit_version, api_class, method_signature}`

**Tool MCP**: `docs.revit_query(question, top_k=5)` → devuelve chunks
relevantes + links.

### 4.2 Cookbook interno — patrones validados

Cada vez que un command pasa el smoke E2E, guardar un "recipe" en
`docs/recipes/`:
- `create-wall-between-points.md`
- `place-door-in-wall.md`
- `mirror-plan-across-axis.md`
- `replicate-floor-plan-across-levels.md`

Son ejemplos cortos (input + expected output + pitfalls). El RAG también
los indexa. Cuando el LLM propone código nuevo, primero busca acá.

### 4.3 Fixture models para testing

`tests/fixtures/` con .rvt de referencia:
- `empty-arch-template-es.rvt` — template arquitectónico ES (baseline)
- `one-story-house.rvt` — 90 m² ejemplo
- `multi-story-building.rvt` — 3 pisos para replicación
- `curtainwall-facade.rvt` — para tests de curtain

Cada command nuevo tiene un test TUnit que:
1. Abre fixture headless (Revit command-line)
2. Ejecuta command
3. Snapshot del XML de la transacción
4. Compara con expected

### 4.4 Regresión visual

Cada command de view debe tener un PNG expected en
`tests/snapshots/view/{command}/expected.png`. CI ejecuta comando,
compara con `expected` vía difference threshold. Protege de regresiones
"el wall dejó de aparecer en la vista".

---

## 5. Estrategia de fluidez — cómo llegar a "top 1 fluido"

### 5.1 Latencia

- Connection pool WS (ya hay una sola conexión long-lived, ok)
- Batch API: `batch_call(commands[])` — ejecuta N commands en una sola
  transacción. Para "crear 50 muros" va de 50×RTT a 1×RTT.
- Caching en el orchestrator: `Query.List*` con TTL 60s — discovery no
  cambia entre tool calls seguidos.

### 5.2 UX para el arquitecto

- **Streaming progreso** (SSE desde orchestrator): "Creando variante 2/3...
  muro 15/22..." en vivo.
- **Preview-antes-apply obligatorio en operaciones destructivas**: delete,
  move, rotate > ciertos umbrales. Muestra diff textual antes.
- **Confirmación implícita en conversación**: el LLM describe lo que va a
  hacer en una frase, el arquitecto dice "sí" → `apply=True`.
- **Deshacer agrupado**: cada tool compuesta del orchestrator (ej.
  `revit_create_rectangular_room`) ejecuta todo dentro de una
  `TransactionGroup` en Revit, así el Ctrl+Z del arquitecto deshace la
  operación lógica completa, no elemento por elemento.

### 5.3 Robustez de errores

Cada error del plugin devuelve envelope con:
```json
{
  "code": "WALL_TYPE_NOT_FOUND",
  "message": "...",
  "hint": "Run Query.ListWallTypes to see available types",
  "context": { "requested_type": "Generic 200mm", "available": ["Tabique - 10 cm", ...] }
}
```

El LLM puede leer `hint` + `context` y reintentar automáticamente.

### 5.4 Auto-recovery

Patrones de self-healing del orchestrator:
- Familia no cargada → intenta `Insert.LoadFamilyFromLibrary` y reintenta
- Tipo no encontrado → `Family.DuplicateType(default, requested)` y reintenta
- Nivel no existe → `Architecture.CreateLevel` y reintenta
- Point afuera de room → shrink 5%, reintenta

Configurables por call: `auto_recover=True` vs `fail_fast=True`.

---

## 6. Milestones consolidados (superset del roadmap)

Suma los milestones del roadmap + este documento.

### Ola 1 (2-3 semanas — ampliada)

**M1.1** — `View.ExportPng` + `View.ActivateView` + `Project.SetUnits` (1d)
**M1.2** — `Query.List{Walls,Rooms,Levels,Views}` + `Query.GetElementAtPoint` (1d)
**M1.3** — `Family.ListLoaded` + `Family.Load` + `Family.ActivateSymbol` + `Architecture.CreateDoor` + `Architecture.CreateWindow` (3d)
**M1.4** — `Architecture.CreateFloor` + `CreateRoofByFootprint` + `View.CreateSection` + `View.CreateElevation` (3d)
**M1.5** — `Modify.{Move,Copy,Rotate,Mirror}` + `Modify.CopyToClipboard` + `Modify.PasteAligned*` **(replicar entre niveles)** (3d)
**M1.6** — `Modify.{Array,Align,Split,Trim,Offset}` + `Architecture.CreateStair/Ramp/Railing` + `Modify.CreateGroup` (4d)
**M1.7** — `View.CreateSchedule` + `Project.PurgeUnused` + `View.{SetViewScale,ApplyViewTemplate,CreateSheet}` + exports (DWG/PDF/IFC) (3d)

### Ola 2 (1 semana — ampliada)

**M2.1** — `Dynamic.ExecuteCode` con Roslyn + allowlist namespaces (3d)
**M2.2** — `Architecture.CreateCurtainWall` + group/curtain complex (2d)
**M2.3** — `Modify.Paint` + `Annotation.DrawInsulation` + `Site.*` (2d)

### Ola 3 (2-3 semanas — ampliada)

**M3.1** — `Project.{CreateDesignOption,SetActiveOption,MoveElementsToOption}` (2d)
**M3.2** — `session_store` + `brief_parser` (3d)
**M3.3** — `variant_generator` con 3 estrategias + Revit Design Options (5d)
**M3.4** — Comparative grid output (MCP image resource) + refinamiento incremental (5d)

### Ola 4 (paralela — RAG + validación)

**M4.1** — Firecrawl ingest revitapidocs + Qdrant (3d)
**M4.2** — `docs.revit_query` tool + recipes cookbook (2d)
**M4.3** — `Validate.*` command suite (3d)

### Ola 5 (documentación + demo)

**M5.1** — Video demo de 5 min: "arquitecto pide casa, sistema genera 3 variantes, elige una, refina" (2d)
**M5.2** — Docs website (mdbook o similar) con todos los tools (3d)

---

## 7. Convención para agregar un nuevo command (checklist)

Cuando implemento un command nuevo (y el agente lo hace autónomo con Ola 2):

1. ✅ Clase en `plugin-csharp/src/CommandSet/{Dominio}/` implementando `IDjpCommand`
2. ✅ Registro en `DjpApplication.RegisterCommands`
3. ✅ Params + Result classes con `[JsonPropertyName]` (kebab-case o snake_case consistente)
4. ✅ Transacción + rollback en cualquier write
5. ✅ `dry_run` support
6. ✅ Error envelope estructurado (code + message + hint + context)
7. ✅ Logger.Info/Warn/Error con el nombre del command
8. ✅ FastMCP tool en `orchestrator/src/djp_mcp/architecture_tools.py` con type hints + `Annotated[..., Field(description=...)]`
9. ✅ Pytest contra fake server (correlación id + error paths)
10. ✅ Snapshot test TUnit contra fixture .rvt (opcional en Ola 1, mandatorio en Ola 2+)
11. ✅ Recipe en `docs/recipes/` si el patrón no es trivial
12. ✅ Entry en cookbook RAG (auto-ingesta)

---

## 8. Cómo garantizar "100% certero"

1. **Tests**: pytest + TUnit + snapshot visual. Cada PR corre los 3.
2. **Smoke E2E manual post-merge**: 30 seg en Revit real, confirma que
   el último cambio no rompió nada visible.
3. **Dry-run obligatorio**: nunca un write en producción sin preview.
4. **RAG como safety net**: el LLM que escribe ExecuteDynamicCode consulta
   `docs.revit_query` antes de generar el snippet.
5. **Versionado del plugin**: cada build tagged con `{revit_year}.{api_version}.{sha}`.
   Si el plugin no coincide con la versión que espera el orchestrator,
   error claro ("plugin v2.1.0 requerido, encontré v2.0.3 — redeploy").
6. **Observability**: structured logs en ambos lados (plugin + orchestrator)
   con `correlation_id` — una request se traza end-to-end.
7. **Regression cookbook**: cada bug encontrado → recipe en el RAG con el
   patrón correcto. "No vuelve a pasar."

---

## 9. Qué NO vamos a construir (scope cut)

Para mantener foco en arquitectura residencial genérica:

- **MEP completo** (ducts, pipes, electrical panels) — si el arquitecto lo
  necesita, el LLM usa `ExecuteDynamicCode` con el RAG como guía.
- **Análisis estructural** — Robot integration, carga sísmica — fuera.
- **Renderizado fotorrealístico** — Enscape/Twinmotion/V-Ray — el usuario
  usa su plug-in nativo. Nosotros exportamos IFC y listo.
- **Multi-user / BIM 360** — worksets quedan como "best effort".
- **Revit 2023 o anterior** — baseline Revit 2024.

Se suman cuando haya pedido explícito.

---

## 10. Primeros 7 días concretos post-doc

1. **Día 1**: M1.1 (ExportPng + ActivateView + SetUnits). Preview inline funcional.
2. **Día 2**: M1.2 (Query.List* + GetElementAtPoint). Fin del hardcoding de IDs.
3. **Día 3-5**: M1.3 (Family.* + CreateDoor/Window). Primer workflow arquitectónico completo.
4. **Día 6**: M1.4 parcial (CreateFloor). De planta a volumen.
5. **Día 7**: smoke E2E nuevo + commit + tag `v0.2.0-fase1-expanded`.

Con eso al final de la semana el arquitecto puede pedir:
> "Creá una casa de 90 m² en planta baja con 2 dormitorios y baño, agregale
> puertas y ventanas apropiadas, y mostrame el render 3D."

Y el sistema lo hace end-to-end.
