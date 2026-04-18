# Roadmap: 3 olas hacia MCP arquitectónico profesional

**Fecha**: 2026-04-18
**Autor**: DJP + Claude
**Estado**: en ejecución (Ola 0 completada — Fase 1 bridge)

---

## 1. Contexto y estado actual

### Qué funciona hoy (Ola 0 — Fase 1 bridge)

- **Bridge end-to-end** WSL ↔ Revit 2024 vía WebSocket con auth por token.
- **7 commands wrapped** en el plugin C#:
  - `System.Ping`, `System.ListCommands`
  - `Architecture.CreateWall`, `Architecture.CreateRoom`, `Architecture.DeleteElement`
  - `Annotation.CreateTextNote`, `Annotation.CreateLinearDimension`
- **Deploy automatizado** desde WSL: `./install/deploy-plugin.sh` copia a
  `%APPDATA%\Autodesk\Revit\Addins\2024\` (sin admin).
- **Tests de integración** Python (6/6 verdes contra fake server).
- **Smoke E2E**: generación en vivo de casa 90 m² (9 muros + 6 rooms + 2 dims
  asociativas) en ~20 segundos.

### Qué frena al arquitecto

| Problema                                   | Costo                             | Solución prevista                   |
| ------------------------------------------ | --------------------------------- | ----------------------------------- |
| Coordenadas numéricas a mano               | El arquitecto no piensa en (x,y)  | Ola 1 — composiciones semánticas    |
| Sin discovery del modelo                   | Hay que recordar IDs entre calls  | Ola 1 — `List*` / `GetElementAt`    |
| Cerrar/reabrir Revit por cada command nuevo| 1-2 min por iteración             | Ola 2 — `ExecuteDynamicCode`        |
| Sin feedback visual en la conversación     | Obliga a mirar Revit              | Ola 1 — `ExportViewPng`             |
| Sin variantes comparables                  | 1 propuesta secuencial            | Ola 3 — agentic variant generator   |
| Ciclo "brief → plano" manual               | Arquitecto dicta cada paso        | Ola 3 — NL brief parser             |

---

## 2. Arquitectura por capas

```
┌─ Claude Desktop / Claude Code (chat, arquitecto) ────────────┐
│                    MCP stdio                                 │
├─ Dashboard React (Ola 3) ─────── MCP http + SSE ────────────┤
│                                                              │
│  orchestrator/ (Python, FastMCP) — capa semántica            │
│    ├─ architecture_tools.py   primitivas + composiciones     │
│    ├─ variant_generator.py    (Ola 3) N propuestas paralelas │
│    ├─ brief_parser.py         (Ola 3) NL → programa arq.     │
│    └─ session_store.py        (Ola 3) SQLite ids por variante│
│                    WebSocket (JSON-RPC-like)                 │
│  plugin-csharp/ (C#, Revit API) — primitivas atómicas        │
│    ├─ CommandSet/Access/        Ping, ListCommands           │
│    ├─ CommandSet/Architecture/  CreateWall, CreateRoom, …    │
│    ├─ CommandSet/Annotation/    dimensions, tags, text       │
│    ├─ CommandSet/View/          (Ola 1) Export, ActivateView │
│    ├─ CommandSet/Query/         (Ola 1) ListWalls, GetElement│
│    └─ CommandSet/Dynamic/       (Ola 2) ExecuteDynamicCode   │
└──────────────────────────────────────────────────────────────┘
```

### Regla de oro — dónde vive cada capacidad

- **Primitivas atómicas y read-only queries** → **plugin C#**. Cualquier
  cosa que toque la Revit API directo vive en `CommandSet/`. Sin reasoning,
  sin composición.
- **Composiciones semánticas** → **orchestrator Python**. Ejemplos:
  `revit_create_rectangular_room(name, xmin, ymin, xmax, ymax)` encadena
  4 × `Architecture.CreateWall` + 1 × `Architecture.CreateRoom` + 1 ×
  `Annotation.CreateLinearDimension`.
- **Intención / reasoning / briefs** → **LLM + prompting** sobre tools del
  orchestrator. No hay código de "entender el pedido" fuera del agente.
- **Persistencia de sesión** (ids, variantes, feedback) → **orchestrator**
  en `session_store.py` (SQLite). El plugin C# se mantiene stateless entre
  commands.

---

## 3. Ola 1 — Completar CommandSet (1-2 semanas)

**Objetivo**: cubrir el 80% de operaciones que un arquitecto hace en una
planta arquitectónica residencial, sin tocar `ExecuteDynamicCode`.

### 3.1 Plugin C# — nuevos commands (prioridad alta)

**Discovery (read-only, sin Transaction)**
- `Query.ListLevels` → `[{id, name, elevation_m}]`
- `Query.ListWalls` → `[{id, name, type, start:{x,y}, end:{x,y}, length_m, level_id}]`
- `Query.ListRooms` → `[{id, name, number, area_m2, level_id, location:{x,y}}]`
- `Query.ListViews` → `[{id, name, view_type, is_active}]`
- `Query.GetElementAt(x, y, level_name?)` → elemento en ese punto
- `Query.GetDocumentInfo` → título, ruta, unidades, niveles default

**Aberturas y estructura**
- `Architecture.CreateDoor(wall_id, offset_m, type?)` — necesita FamilySymbol resuelto por nombre
- `Architecture.CreateWindow(wall_id, offset_m, sill_height_m, type?)`
- `Architecture.CreateFloor(boundary_points, level_name, type?)` — losa
- `Architecture.CreateRoof(boundary_points, level_name, type?)` — cubierta
- `Architecture.CreateColumn(x, y, level_name, type?)`

**Vistas**
- `View.ExportPng(view_name?, width_px=1200, zoom_fit=true)` → devuelve ruta al archivo
- `View.ActivateView(view_name_or_id)` — para cambiar de planta a 3D
- `View.Create3DAxonometric(name?)` — nueva vista 3D para exportar

**Niveles / ejes**
- `Architecture.CreateLevel(name, elevation_m)`
- `Architecture.CreateGrid(name, start:{x,y}, end:{x,y})`

**Dimensiones / anotaciones adicionales**
- `Annotation.CreateAngularDimension(...)`
- `Annotation.CreateRadialDimension(arc_id, ...)`
- `Annotation.TagByCategory(category, view_id?)` — tagea todos los walls/rooms de golpe

### 3.2 Orchestrator Python — composiciones (prioridad alta)

Cada una es una FastMCP tool que encadena varios commands del plugin:

- `revit_create_rectangular_room(name, xmin, ymin, xmax, ymax, height_m, wall_type?, add_dimensions=True)`
- `revit_add_door_between(room_a_id, room_b_id, width_m=0.9)` — resuelve el muro medianero
- `revit_place_window_on_wall(wall_id, offset_m_from_start, width_m, height_m, sill_height_m)`
- `revit_dimension_perimeter(walls_by_axis='both')` — detecta walls y dimensiona perímetros completos
- `revit_preview_current_view()` — llama `ExportPng` y devuelve la imagen como MCP resource (para embedding inline en la conversación)

### 3.3 Convención de naming

- Plugin C#: `{Dominio}.{Accion}{Sustantivo}` — ej. `Architecture.CreateWall`, `Query.ListLevels`
- FastMCP tools: `revit_{accion}_{sustantivo}[{_modificador}]` — ej. `revit_create_wall`, `revit_list_rooms`, `revit_preview_current_view`
- Dominio "Query" para read-only; "Architecture" para writes arquitectónicas; "Annotation" para 2D/dims; "View" para gestión de vistas.

### 3.4 Milestones Ola 1

1. **M1.1 — View.ExportPng** (1 día). Quick win: feedback visual en chat.
2. **M1.2 — Query.{ListWalls,ListRooms,ListLevels,GetElementAt}** (1 día). Desbloquea todas las composiciones.
3. **M1.3 — CreateDoor + CreateWindow** (2 días). Primera composición arquitectónica completa.
4. **M1.4 — CreateFloor + CreateRoof** (2 días). De "planta" a "volumen".
5. **M1.5 — Composiciones Python** (2 días). rectangular_room, add_door_between, dimension_perimeter.
6. **M1.6 — Ajustes Annotation** (1 día). Angular, Radial, TagByCategory.

---

## 4. Ola 2 — ExecuteDynamicCode (3-5 días)

**Objetivo**: escape hatch que cubre el 20% long-tail sin pagar el costo
de build+deploy+reopen cada vez que falta un command.

### 4.1 Diseño

Command nuevo: `Dynamic.ExecuteCode`

```json
{
  "code": "using Autodesk.Revit.DB; ...",
  "timeout_ms": 30000,
  "dry_run": true
}
```

Flujo:
1. Plugin recibe snippet C#.
2. Usa **Roslyn** (`Microsoft.CodeAnalysis.CSharp`) para compilar in-memory.
3. Ejecuta dentro de `Transaction`, con un `CommandContext` inyectado
   (acceso a `doc`, `uiapp`).
4. Captura stdout/return y lo devuelve como JSON.

### 4.2 Guardrails obligatorios

- **Allowlist de namespaces**: sólo `Autodesk.Revit.*`, `System` (básico),
  `System.Collections`, `System.Linq`, `System.Text.Json`.
- **Blocklist explícita**: `System.IO`, `System.Net`, `System.Diagnostics.Process`, `System.Reflection.Emit`.
- **Análisis de AST previo a compilación** — rechaza import/invocaciones
  prohibidas antes de ejecutar.
- **Timeout hard** (30s default, config por call).
- **Transaction siempre** — si el snippet no crea una `Transaction`, el
  wrapper la crea para él (rollback automático ante excepción).
- **Logging completo** del snippet ejecutado (file-based, `%LOCALAPPDATA%`).

### 4.3 Tool MCP

`revit_execute_code(code: str, dry_run: bool = True)` — devuelve
`{ok, result, stdout, elapsed_ms}`. Sólo registrada bajo `--dev` inicialmente;
producción requiere confirmación explícita (prompt al arquitecto).

### 4.4 Milestones Ola 2

1. **M2.1 — Roslyn embebido + compile** (1 día)
2. **M2.2 — AST allowlist + blocklist** (1 día)
3. **M2.3 — Transaction wrapper + timeout** (1 día)
4. **M2.4 — Tool MCP + tests** (1 día)

---

## 5. Ola 3 — Agentic layer (2 semanas)

**Objetivo**: arquitecto tipea brief natural → sistema genera 3-5 propuestas
paralelas con PNGs comparables.

### 5.1 Componentes

- **`brief_parser.py`**: LLM (Claude) convierte "casa 90 m², 2 dorm, baño,
  lavado, cochera 1 auto, orientación norte" → `ProgramSpec` estructurado
  (lista de ambientes con áreas target, adyacencias preferidas, restricciones).

- **`variant_generator.py`**: dado un `ProgramSpec`, produce N layouts
  distintos usando estrategias diferentes:
  - V1: lineal (strip layout)
  - V2: patio central
  - V3: zonas agrupadas (día/noche)
  - V4: L-shape
  - V5: compacto

  Cada variante se materializa en un **Revit Design Option** (feature nativa
  de Revit que permite N versiones en un mismo proyecto), o en N archivos
  separados si Design Options resulta incómodo.

- **`session_store.py`** (SQLite): persiste por sesión
  - `variants(id, spec_id, revit_option_id, png_path, score)`
  - `feedback(variant_id, text, timestamp)` — comentarios del arquitecto
  - `element_map(variant_id, logical_name, revit_element_id)` — mapeo
    "dormitorio 1 de variante B" → element id real, para poder modificar
    después ("agrandá el dormi 1 de la variante B en 1m").

### 5.2 Flow típico

```
Arquitecto: "Generá 3 propuestas para casa 120 m², 3 dorm, 2 baños, cocina abierta, orientación norte"
    ↓
brief_parser → ProgramSpec
    ↓
variant_generator → 3 layouts distintos
    ↓
para cada uno:
  - CreateDesignOption("Variant A" | "B" | "C")
  - ejecutar primitivas wrapped
  - ExportPng → variant_a.png
    ↓
session_store guarda ids
    ↓
orchestrator devuelve grid de 3 PNGs + tabla de areas/metrajes
    ↓
Arquitecto: "Me gusta la B pero agrandá el dormi principal en 1m"
    ↓
brief_parser → modificación incremental → ejecuta sobre Variant B
```

### 5.3 Milestones Ola 3

1. **M3.1 — `session_store` SQLite + schema** (2 días)
2. **M3.2 — `brief_parser` (Claude SDK)** (2 días)
3. **M3.3 — `variant_generator` con 2 estrategias** (3 días)
4. **M3.4 — Integración con Revit Design Options** (2 días)
5. **M3.5 — Comparative grid output** (MCP resource con imágenes) (2 días)
6. **M3.6 — Refinamiento incremental ("modificá la variante B")** (3 días)

---

## 6. Decisiones deferidas

- **Multi-año (Revit 2025/2026)**: Ola 1 lo hace con `#if REVIT2024/2025`.
  No construir matrices CI hasta Ola 1 M1.6.
- **Integración Odoo 18 (Pilar D)**: se mantiene en paralelo por el MCP
  existente. BOQ sync entra en una Ola 4 separada.
- **RAG Firecrawl (Pilar E)**: Ola 3.5 o 4. Ayuda al LLM a saber "cómo se
  hace X en Revit API" cuando quiera usar ExecuteDynamicCode.
- **Dashboard React (Pilar C)**: concurrentemente a Ola 3. El MCP server
  ya soporta HTTP transport.

---

## 7. Próximos pasos concretos (esta semana)

Antes de avanzar con commands masivos, completar **dos quick wins de alto ROI**:

1. **M1.1 — `View.ExportPng`** → el arquitecto (y yo) vemos el plano inline
   en la conversación sin abrir Revit.
2. **M1.2 — `Query.List{Walls,Rooms,Levels}` + `GetElementAt`** → elimina
   el hardcoding de ids en scripts.

Con esos dos, la siguiente vez que el arquitecto diga "agregá 2 ventanas al
Dormi 1" el flujo es:
```
Query.ListRooms  → encuentro el room "Dormitorio 1"
Query.ListWalls + filtro por bounding → paredes exteriores del dormi
Architecture.CreateWindow × 2
View.ExportPng → muestro el resultado al arquitecto
```
Sin una sola coordenada hardcodeada.

---

## 8. Governance / cómo actualizar este plan

- Cada milestone completado → marcar en la tabla correspondiente y agregar
  un commit con prefijo `feat(plan): M1.X done`.
- Cambios de alcance → PR que actualiza este archivo + revisión del ADR
  asociado en `docs/decisions/`.
- Memorias de sesión relevantes (`~/.claude/projects/.../memory/`) deben
  linkear acá si contienen contexto estratégico.
