# DJP-MCP-Revit — Plan de Arquitectura y Ejecución

> **Visión:** construir un ecosistema MCP bidireccional para Autodesk Revit que (1) controle el modelo BIM desde un Dashboard + chat con Claude, (2) extraiga cantidades (BOQ) y las **sincronice al presupuesto de Odoo 18**, y (3) se desarrolle con economía de tokens usando **FastMCP + skills estilo Superpowers**.

**Estado actual (2026-04-18):** Fase 1 completada — bridge WS bidireccional WSL ↔ Revit 2024 funcional con 7 commands wrapped, deploy automatizado y smoke E2E validado (casa 90 m² generada en vivo con muros + rooms + dimensions asociativas). Ver `docs/plans/2026-04-18-revit-bridge-phase1.md` para el detalle de Fase 1 y **`docs/plans/2026-04-18-roadmap-3-olas.md` para el roadmap vigente** (Olas 1-3 post-Fase 1).

**Stack objetivo (resumen ejecutivo):**

| Capa | Tech | Rol |
|---|---|---|
| UI | React + Vite + TanStack Query + shadcn/ui | Dashboard, chat, Excel bidireccional |
| Orquestador LLM | **FastMCP (Python)** | MCP server "fachada" que compone sub-servers |
| Sub-server Revit | **Revit Plugin C# (.addin)** + WebSocket | Ejecuta transacciones en Revit API |
| Sub-server Odoo | **mcp-odoo** (ya instalado en `/opt/odoo18/mcp-odoo`) | CRUD sobre modelos Odoo vía XML-RPC |
| Sub-server Docs | **Firecrawl MCP** | RAG sobre revitapidocs + docs Odoo |
| LLM | **Claude Sonnet 4.6** (y Opus 4.7 para planning) | Chat + tool-use |
| Dev methodology | **Superpowers-style skills** + subagentes + worktrees | Economiza tokens, evita errores destructivos |

---

## 1. Benchmark de repos de referencia (lo que reusamos y lo que superamos)

### 1.1 `mcp-servers-for-revit/mcp-servers-for-revit` — **forkear como baseline**

Ya resuelve lo más duro: **Server TS stdio ↔ WebSocket ↔ Plugin C# ↔ CommandSet hot-loadable**. Cubre Revit 2020–2026 con dual-target .NET Framework 4.8 / .NET 8. ~30 tools ya implementadas (`CreateGridCommand`, `TagRoomsCommand`, `ColorSplashCommand`, `AIElementFilterCommand`, `ExecuteDynamicCodeCommand`, etc.).

**Decisión:** forkeamos v1.0.0 → reemplazamos el server TS por **FastMCP en Python** (más tools Python disponibles, mejor composición de sub-servers, auto-schema), mantenemos el plugin C# y el CommandSet hot-loadable intactos, añadimos categorías propias: `Quantities/`, `OdooSync/`, `QA/`.

**Gaps que cubrimos nosotros:**
- Integración Odoo (ninguna en el upstream).
- MEP profundo, Schedules, Worksharing, Worksets.
- Auth/TLS en WebSocket (entornos corporativos).
- BIM 360 / Revit Server (phase 2).

### 1.2 `mvanhorn/last30days-skill` — patrones de economía de tokens

Patrones que copiamos **tal cual** a cada skill nuestra:
- **`SKILL.md` con frontmatter YAML** (`name`, `version`, `token_budget`, `timeout`) como SSOT.
- **Motor pesado en Python/TS** fuera del LLM; el skill orquesta via flags.
- **Pre-resolución fuera de contexto** (Step 0.5): resolver `ElementId`s, categorías, familias antes de llamar transacciones caras → equivalente al `WebSearch` preflight del skill original.
- **`--emit=compact` (user-facing) vs `--emit=debug`** para no llenar contexto con árboles BIM completos.
- **Plan JSON inyectado (`--plan`)** para saltarse el planner interno.
- **Timeout budgets + graceful fallback** por fuente (Revit puede ser lento).
- **`--agent` mode** que suprime prompts interactivos (clave para Revit→Odoo headless).

### 1.3 `obra/superpowers` — metodología de desarrollo

Adoptamos 7 de sus 14 skills **con adaptación Revit/BIM**:

| Superpower | Adaptación a este proyecto |
|---|---|
| `brainstorming` | Diseño de cada nueva command-set antes de tocar C# |
| `writing-plans` | Task breakdown 2-5 min con verification steps (crítico por destructividad de transacciones) |
| `subagent-driven-development` | Subagent "modelador" + subagent "BIM-compliance" + subagent "Odoo-sync-auditor" |
| `using-git-worktrees` | Un worktree por feature → prueba en Revit sandbox antes de mergear |
| `test-driven-development` | TUnit (Nice3point) con Revit vivo para cada command |
| `verification-before-completion` | Checklist pre-commit: transacción reversible, worksets correctos, Odoo dry-run OK |
| `writing-skills` | Meta-skill para generar nuevas skills Revit de forma estandarizada |

**Prompts separados por rol** (`implementer-prompt.md`, `spec-reviewer-prompt.md`, `bim-compliance-prompt.md`) en vez de un `SKILL.md` monolítico — directo del patrón Superpowers.

---

## 2. Arquitectura detallada

```
┌────────────────────────────────────────────────────────────────────────┐
│  Usuario (arquitecto/cubicador)                                        │
│   ├─ Dashboard React (navegador)                                       │
│   └─ Claude Desktop / Claude Code                                      │
└────────────────────────────────────────────────────────────────────────┘
                          │ stdio (MCP) / HTTP (dashboard)
                          ▼
┌────────────────────────────────────────────────────────────────────────┐
│  FastMCP Orchestrator (Python 3.12)                                    │
│  ──────────────────────────────────────                                │
│  mcp = FastMCP("djp-revit")                                            │
│  mcp.mount(revit_server,   prefix="revit")                             │
│  mcp.mount(odoo_server,    prefix="odoo")   # ya existe: mcp-odoo     │
│  mcp.mount(docs_server,    prefix="docs")   # firecrawl-mcp           │
│  mcp.mount(qa_server,      prefix="qa")     # validadores BIM/BOQ     │
└────────────────────────────────────────────────────────────────────────┘
              │                │                  │
              ▼ WebSocket      ▼ XML-RPC          ▼ HTTP API
 ┌──────────────────────┐  ┌────────────────┐  ┌─────────────────┐
 │ Revit Plugin C#      │  │ Odoo 18        │  │ Firecrawl Cloud │
 │  .addin              │  │ localhost:8070 │  │ (o self-hosted) │
 │  ├─ WSServer         │  │ DB: pe-sy      │  │ RAG: Qdrant     │
 │  ├─ CommandSet hot-  │  └────────────────┘  │      pgvector   │
 │  │    loadable       │                      └─────────────────┘
 │  │   ├─ Access/      │
 │  │   ├─ Architecture/│
 │  │   ├─ Quantities/  │◀── nuestro aporte clave
 │  │   ├─ OdooSync/    │◀── nuestro aporte clave
 │  │   ├─ QA/          │
 │  │   └─ ExecuteDyn/  │ (escape hatch para gaps API)
 │  └─ Revit API 2024+  │
 └──────────────────────┘
```

### 2.1 Pilar A — Plugin C# (Revit .addin)

- **Target primario:** Revit 2024 (.NET 8, `ElementId` ya como `long`, `ForgeTypeId` estable).
- **Compilación condicional:** `#if REVIT2024 / REVIT2025 / REVIT2026` para matrices de CI.
- **Transporte:** WebSocket en `ws://127.0.0.1:<port>`, con token bearer local (leído de `%AppData%\DJP-MCP-Revit\token`).
- **CommandSet hot-loadable:** cada comando en DLL separado, cargado con `AssemblyLoadContext` colapsable → recompilar sin reiniciar Revit.
- **Clases API Revit esenciales:**
  - `FilteredElementCollector`, `BuiltInCategory.OST_Walls / OST_Levels / OST_Doors`.
  - `Transaction`, `SubTransaction`, `TransactionGroup` (envolver siempre, rollback por excepción).
  - `Parameter`, `BuiltInParameter`, `ForgeTypeId` para unidades.
  - `ViewSchedule`, `Element.GetMaterialIds`, `Element.GetMaterialVolume/Area` para BOQ.
  - `ISelectionFilter` para selección masiva.

### 2.2 Pilar B — FastMCP Orchestrator (Python)

```python
# orchestrator/server.py
from fastmcp import FastMCP, Context
from .revit_client import RevitWS
from .odoo_client import OdooRPC

mcp = FastMCP("djp-revit", instructions="Revit BIM + Odoo budget bridge")
revit = RevitWS(host="127.0.0.1", port=5005, token=...)
odoo  = OdooRPC.from_mcp_json("/opt/odoo18/.mcp.json")

@mcp.tool
async def extract_wall_quantities(level_name: str, ctx: Context) -> list[dict]:
    """Extrae volumen/área de todos los muros de un nivel. Pre-resuelve level_id."""
    level_id = await revit.resolve_level(level_name)      # pre-resolución
    await ctx.info(f"Nivel resuelto: {level_id}")
    return await revit.call("Quantities.WallsByLevel", {"level_id": level_id})

@mcp.tool
async def push_boq_to_odoo(project_code: str, quantities: list[dict], ctx: Context) -> dict:
    """Crea/actualiza líneas de presupuesto en Odoo a partir de BOQ de Revit."""
    return await odoo.upsert_budget_lines(project_code, quantities)
```

**Ganancia de tokens** vs MCP vanilla: schemas auto-generados desde type hints (no escribes JSON Schema), sub-servers montados (el LLM sólo ve tools del scope activo), respuestas `--emit=compact` por defecto.

### 2.3 Pilar C — Dashboard (React)

- Vite + TypeScript + TanStack Query + shadcn/ui + Tailwind.
- **Módulos:** Viewer tipo "rosco" (D3), Filtros por parámetro, Editor masivo, Excel import/export bidireccional, Chat con voz (Web Speech API), Panel Odoo (estado sync, presupuesto).
- **Conexión:** HTTP al FastMCP (endpoint `/api/*` sobre `streamable-http`) + SSE para progreso de transacciones largas.

### 2.4 Pilar D — Odoo Bridge (ya 80% hecho)

- `mcp-odoo` ya corre contra DB `pe-sy` vía `/opt/odoo18/.mcp.json`.
- **Lo que añadimos:** mapping Revit-category → Odoo product/analytic-account, con tabla de configuración en `config/revit_odoo_map.yaml`.
- **Flujo BOQ → presupuesto:**
  1. `revit.extract_boq(project, phase)` → lista `[{category, subcategory, qty, unit, material, level}]`.
  2. `qa.validate_boq(list)` → chequea unidades, huérfanos, duplicados.
  3. `odoo.upsert_budget_lines(project_code, list)` → crea/actualiza líneas en `account.analytic.line` o módulo de presupuestos que use (a confirmar: `sale.order.line` si es cotización, `mrp.bom` si es producción).

### 2.5 Pilar E — RAG de documentación (Firecrawl)

- **Cron semanal** corre `firecrawl map` sobre `revitapidocs.com` (todas las versiones 2024/2025/2026) y `odoo.com/documentation/18.0/`.
- Diffs → re-crawl → embeddings en **Qdrant local** (ligero, self-hosted).
- Tool MCP `docs.query(question, version="2024")` → devuelve top-k chunks con URL + snippet.
- **Beneficio concreto:** cuando el chat recibe "crea un muro de 3m en nivel Planta Baja", el LLM consulta `docs.query("Wall.Create method Revit 2024")` antes de llamar al comando → grounding real, no alucinación.

---

## 2.6 Modo Dev Standalone — usar el MCP directamente desde Claude Code aquí

**Problema que resuelve:** durante desarrollo no queremos levantar el dashboard React cada vez. Queremos iterar tool por tool, validar que el plugin C# responde, que los schemas están bien, que una transacción Revit funciona — todo desde Claude Code / Claude Desktop en esta misma máquina.

**Clave arquitectónica:** FastMCP soporta **stdio** como transporte nativo → cualquier cliente MCP (Claude Code, Claude Desktop, Cursor, mcp-inspector) puede conectarse sin cambios en el server.

### 2.6.1 Topología del modo dev

```
Claude Code (esta máquina, /opt/dev-arquitectura)
   │  stdio (JSON-RPC)
   ▼
djp-mcp server (FastMCP, modo stdio)          ← mismo binario que producción
   │  WebSocket ws://127.0.0.1:5005
   ▼
Revit 2024 con plugin .addin cargado          ← Revit corriendo en Windows/WSL
```

El dashboard NO interviene. Puedes decirle a Claude aquí: *"lista los niveles del archivo activo"*, *"crea 3 muros de 3m en el nivel Planta Baja"*, *"extrae BOQ de muros y muéstramelo"*, y la tool-use del LLM dispara las herramientas del FastMCP directamente.

### 2.6.2 Registro en Claude Code (archivo `.mcp.json`)

Dos niveles posibles:

**(a) Global — disponible en cualquier proyecto** → `~/.claude.json` (clave `mcpServers`):

```json
{
  "mcpServers": {
    "djp-revit": {
      "command": "/opt/dev-arquitectura/DJP-MCP-Revit/orchestrator/.venv/bin/python",
      "args": ["-m", "djp_mcp.server", "--transport", "stdio", "--dev"],
      "cwd": "/opt/dev-arquitectura/DJP-MCP-Revit/orchestrator",
      "env": {
        "DJP_REVIT_WS_URL": "ws://127.0.0.1:17820",
        "DJP_REVIT_WS_TOKEN": "dev-local-token",
        "DJP_ODOO_MCP_CONFIG": "/opt/odoo18/.mcp.json",
        "DJP_LOG_LEVEL": "DEBUG",
        "DJP_EMIT_MODE": "compact"
      }
    }
  }
}
```

**(b) Por proyecto** → `/opt/dev-arquitectura/DJP-MCP-Revit/.mcp.json` (checked-in, sin secretos; secretos vía `.env`). Claude Code lo detecta al abrir el proyecto.

### 2.6.3 Flag `--dev` del server

El flag `--dev` debe activar:
- `DJP_EMIT_MODE=compact` forzado (respuestas cortas).
- **Dry-run por defecto** en tools que escriban a Revit/Odoo — el LLM tiene que pasar explícitamente `apply=True` para ejecutar.
- Logging a `/tmp/djp-mcp-dev.log` con rotación.
- Hot-reload de tools cuando cambias código Python (uvicorn-style watchdog).
- Tool extra `dev.ping_revit()` que verifica conexión WebSocket en 1 call.
- Tool extra `dev.list_commands()` que enumera qué commands del CommandSet C# están disponibles en la versión Revit cargada.

### 2.6.4 Flujo de validación típico (dev diario)

1. Abres Revit 2024 con un modelo fixture + plugin cargado → plugin abre WS en `:5005`.
2. Abres Claude Code en `/opt/dev-arquitectura/DJP-MCP-Revit`.
3. Claude Code detecta `.mcp.json` local → registra server `djp-revit` automáticamente.
4. Le dices: *"usa `dev.ping_revit` y dime el nombre del documento activo"*.
5. Si falla, `tail -f /tmp/djp-mcp-dev.log` muestra el error real (payload WS, stack trace C#).
6. Iteras: editas el command C# → recompilas → el CommandSet hot-reloadable lo levanta → retest sin reiniciar Revit.

### 2.6.5 Servidor MCP "portable" (bonus)

Para que otros devs lo usen sin instalar todo el monorepo:

- Publicar `djp-mcp` en PyPI (`pip install djp-mcp`) → comando `djp-mcp` disponible globalmente.
- Imagen Docker `deyvijp/djp-mcp:dev` que expone el server por stdio (útil si Revit corre en Windows y Claude Code en WSL).
- Repo dedicado `deyvijp/djp-mcp-py` (sub-repo o subtree) para que el server Python viva fuera del plugin C# cuando convenga distribuirlo.

### 2.6.6 mcp-inspector para debugging puro

Además de Claude Code, usa **`mcp-inspector`** (CLI oficial de MCP):

```bash
npx @modelcontextprotocol/inspector \
  python -m djp_mcp.server --transport stdio --dev
```

Te abre una UI web en `localhost:5173` con: lista de tools, schemas JSON, invocación manual, historial de calls, inspección de resources/prompts. **Antes** de probar con Claude, valida aquí que la tool responde bien — ahorra tokens.

### 2.6.7 Aporte al plan general

Esto NO es trabajo adicional — es **cómo desarrollamos desde Fase 1 en adelante**. Cada tool nueva del CommandSet:

1. Se implementa en C# con TDD (TUnit).
2. Se expone como `@mcp.tool` en FastMCP.
3. Se valida en **mcp-inspector** (manual, sin LLM).
4. Se valida en **Claude Code aquí** (con LLM, lenguaje natural).
5. Se añade al dashboard sólo cuando pasa (3) y (4).

Pasos (3) y (4) son el "modo dev standalone" — activados con el flag `--dev` y el `.mcp.json` local del repo.

---

## 3. Estructura del repositorio (monorepo)

```
DJP-MCP-Revit/
├── plan.md                          ← este documento
├── README.md
├── CLAUDE.md                        ← contexto permanente del proyecto
├── .claude/
│   ├── settings.json                ← permisos, hooks, model defaults
│   ├── skills/                      ← patrón Superpowers
│   │   ├── extract-boq/
│   │   │   ├── SKILL.md
│   │   │   ├── implementer-prompt.md
│   │   │   └── bim-compliance-prompt.md
│   │   ├── sync-to-odoo/
│   │   ├── mass-edit-parameters/
│   │   ├── qa-bim-model/
│   │   ├── writing-revit-command/   ← meta-skill
│   │   └── verification-before-commit/
│   └── commands/                    ← slash commands proyecto
├── plugin-csharp/                   ← Pilar A
│   ├── DJPMCP.Revit2024.csproj
│   ├── DJPMCP.Revit2025.csproj
│   ├── DJPMCP.Revit2026.csproj
│   ├── src/
│   │   ├── Addin/                   ← IExternalApplication, .addin manifest
│   │   ├── WSServer/                ← WebSocket + auth
│   │   ├── CommandSet/
│   │   │   ├── Access/
│   │   │   ├── Architecture/
│   │   │   ├── Quantities/          ← ★ BOQ extractor
│   │   │   ├── OdooSync/            ← ★ mapping helper
│   │   │   ├── QA/
│   │   │   └── ExecuteDynamicCode/  ← escape hatch
│   │   └── Shared/                  ← DTOs, JSON serialization
│   └── tests/                       ← TUnit + Nice3point.Revit.Build
├── orchestrator/                    ← Pilar B (FastMCP) + modo dev standalone
│   ├── pyproject.toml               ← entrypoint `djp-mcp` (pipx-installable)
│   ├── .mcp.json                    ← ★ registro para Claude Code local
│   ├── .mcp.json.example            ← plantilla sin secretos
│   ├── src/djp_mcp/
│   │   ├── __main__.py              ← `python -m djp_mcp.server`
│   │   ├── server.py                ← FastMCP principal (stdio + http)
│   │   ├── dev_tools.py             ← ★ `dev.ping_revit`, `dev.list_commands`
│   │   ├── revit_client.py          ← WS client
│   │   ├── odoo_client.py           ← reusa mcp-odoo
│   │   ├── docs_client.py           ← firecrawl
│   │   ├── qa/                      ← validadores BIM/BOQ
│   │   └── mappings/
│   │       └── revit_odoo_map.yaml
│   └── tests/
├── dashboard/                       ← Pilar C (React)
│   ├── package.json
│   ├── vite.config.ts
│   └── src/
│       ├── features/
│       │   ├── viewer/
│       │   ├── filters/
│       │   ├── excel-io/
│       │   ├── chat/
│       │   └── odoo-panel/
│       └── lib/mcp-client.ts
├── docs/
│   ├── architecture.md
│   ├── revit-api-cheatsheet.md      ← generado por Firecrawl
│   └── odoo-mapping.md
├── .github/workflows/
│   ├── ci-plugin.yml                ← build Revit 2024/2025/2026
│   ├── ci-orchestrator.yml
│   └── ci-dashboard.yml
└── docker-compose.yml               ← Qdrant + Firecrawl self-host opcional
```

---

## 4. Hoja de ruta por fases

### Fase 0 — Bootstrap (Semana 1)
- [x] Repo `git@github.com:deyvijp/DJP-MCP-Revit.git` creado (privado, vacío, commit `5f7a884`).
- [ ] Primer commit real: añadir este `plan.md`, `README.md` completo, `CLAUDE.md`, `.gitignore` (Node + Python + C#/.NET + Revit), licencia.
- [ ] Decidir visibilidad final (privado para cliente / público para portafolio con sub-repo privado de secretos).
- [ ] Configurar `.claude/settings.json` (permisos, hooks de TDD, model defaults) usando la skill `update-config`.
- [ ] Forkear `mcp-servers-for-revit` a `deyvijp/DJP-MCP-Revit-plugin-base` como referencia.
- [ ] Clonar skills base de Superpowers (7 skills seleccionadas) a `.claude/skills/`.

### Fase 1 — Triángulo Mínimo Viable + Modo Dev (Semanas 2-3)
**Objetivo:** "hola mundo" end-to-end **dos veces**: una con el dashboard, otra desde Claude Code directo usando el MCP stdio.
- [ ] Plugin C# minimal: `.addin` + WSServer + 2 comandos (`GetActiveDocumentInfo`, `ListLevels`).
- [ ] FastMCP server con tools `revit.get_active_doc()`, `revit.list_levels()`, `dev.ping_revit()`, `dev.list_commands()`.
- [ ] Flag `--dev` (dry-run default, hot-reload, logging verbose a `/tmp/djp-mcp-dev.log`).
- [ ] `.mcp.json` del proyecto committeado (sin secretos) + `.mcp.json.example`.
- [ ] Validación en `mcp-inspector` → validación en Claude Code aquí → validación en dashboard (un solo botón).
- [ ] Dashboard con 1 botón que llama la tool y muestra el JSON.
- [ ] Test: TUnit con Revit 2024 abierto, assert que el nombre coincide.
- [ ] **Criterio de éxito:** puedo decirle a Claude aquí *"¿qué niveles tiene el modelo activo?"* y responde con la lista real.

### Fase 2 — CommandSet core (Semanas 4-6)
- [ ] Port de los ~30 comandos upstream al CommandSet propio (Architecture, Access, Delete, AIElementFilter, ColorSplash…).
- [ ] Categoría `Quantities/`: `WallsByLevel`, `FloorsByLevel`, `DoorsWindowsSchedule`, `MaterialTakeoff`.
- [ ] Validador `qa.validate_boq()` en Python.
- [ ] Tests TUnit contra un modelo Revit de fixture.

### Fase 3 — Integración Odoo (Semanas 7-8)
- [ ] `revit_odoo_map.yaml` inicial (muro → product `WALL-XXX`, piso → product `FLOOR-XXX`, etc.).
- [ ] Tool `odoo.upsert_budget_lines(project_code, boq)` que usa el MCP Odoo ya existente.
- [ ] Dry-run mode obligatorio antes de commit a Odoo (previsualiza diff).
- [ ] Test e2e: Revit fixture → extract BOQ → push to Odoo dev DB → assert líneas creadas.

### Fase 4 — Dashboard + Chat (Semanas 9-11)
- [ ] Viewer "rosco" D3 + filtros por parámetro.
- [ ] Excel bidireccional (SheetJS).
- [ ] Chat con Claude Sonnet 4.6 + voz.
- [ ] Panel Odoo: estado sync, diff viewer, botón "aprobar presupuesto".

### Fase 5 — RAG Firecrawl (Semanas 12-13)
- [ ] Docker compose con Qdrant local.
- [ ] Cron weekly: Firecrawl map+crawl de revitapidocs + docs Odoo.
- [ ] Tool `docs.query(q, version)` en FastMCP.
- [ ] Inyección automática de docstrings en cada tool C# a partir de la clase Revit equivalente.

### Fase 6 — Hardening (Semanas 14-16)
- [ ] Auth bearer en WebSocket + TLS opcional.
- [ ] Multi-año CI matrix (2024/2025/2026).
- [ ] Superpower `verification-before-completion` obligatoria en pre-commit.
- [ ] Telemetría: métricas de tokens/llamada, latencia Revit, éxito Odoo sync.

### Fase 7 — Futuro (backlog)
- Revit Server / BIM 360 Docs.
- MEP avanzado + Worksharing.
- Firma digital de presupuestos Odoo.
- Plugin de IFC bidireccional.

---

## 5. Recomendaciones estratégicas

1. **Apunta a Revit 2024 como baseline.** Tres razones: (a) .NET 8 ya establecido, (b) `ElementId` como `long` evita refactor futuro, (c) clientes corporativos rara vez van más nuevos que N-1. Multi-año llega en Fase 6, no antes.

2. **No reinventes el plugin.** `mcp-servers-for-revit` v1.0.0 ya resolvió el 60% del Pilar A. Forkear, renombrar namespace, añadir nuestros command-sets. Ahorras ~6 semanas.

3. **FastMCP > MCP vanilla siempre.** Por el auto-schema y la composición. Cada token que no gastas en re-definir tool signatures es un token que gastas en pensar mejor el modelo BIM.

4. **Skills Superpowers desde día 1, no al final.** La skill `verification-before-completion` aplicada a transacciones Revit evita que un bug destruya un archivo `.rvt` de un cliente. Coste de adoptar skills al inicio: ~2 días. Coste de no adoptarlas: un incidente.

5. **Odoo dry-run obligatorio.** Nunca escribir a Odoo sin preview. La skill `sync-to-odoo` debe tener dos modos: `--dry-run` (default) y `--apply`.

6. **Firecrawl self-hosted si presupuesto lo permite.** Cloud es más rápido arrancar, self-hosted te ahorra reindexar pagando tokens cada mes.

7. **Credenciales y secretos:** `.env` local + `doppler` o `1Password CLI`. El `/opt/odoo18/.mcp.json` actual tiene password en claro — aceptable en dev, **no** para producción. Mover a secret manager en Fase 3.

8. **Testing:** TUnit (Nice3point) con Revit vivo para commands C#; pytest + respx para FastMCP; Playwright para dashboard. Cobertura mínima 70% para mergear a `main`.

9. **Branching:** trunk-based + git worktrees por feature (Superpowers pattern). Nada de long-lived branches.

10. **Documentación viva:** `CLAUDE.md` en raíz + un `CLAUDE.md` por subcarpeta grande (`plugin-csharp/CLAUDE.md`, `orchestrator/CLAUDE.md`). Claude Code los lee automáticamente.

11. **Modo dev standalone desde día 1.** El FastMCP server debe ser invocable vía stdio y registrable en `.mcp.json` de Claude Code/Desktop antes de que exista el dashboard. Esto permite: (a) debug con `mcp-inspector`, (b) validar cada tool nueva conversacionalmente aquí, (c) que otros devs prueben el MCP sin levantar la UI. Publicar como `pip install djp-mcp` cuando madure.

---

## 6. Riesgos y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Revit API rompe entre 2024→2026 en features MEP | Media | Alto | Compilación condicional + CI matrix multi-año desde Fase 6 |
| Transacción destructiva en modelo cliente | Baja | Crítico | Skill `verification-before-completion` + `TransactionGroup` con rollback automático |
| Mapping Revit↔Odoo incorrecto (cantidades mal cargadas) | Alta | Alto | Dry-run obligatorio + diff viewer + QA validator |
| Costo tokens explota con chat+RAG | Media | Medio | FastMCP emit compact + caching Claude + Qdrant local vs cloud |
| `mcp-servers-for-revit` upstream diverge | Media | Bajo | Solo tomamos v1.0.0 como base, no trackeamos upstream |
| Usuario cliente tiene Revit <2024 | Media | Medio | Dejar 2022/2023 en backlog, no invertir hasta pedido real |

---

## 7. Métricas de éxito

- **MVP (fin Fase 2):** extraer BOQ de 1 modelo fixture en < 30 s, ver resultado en dashboard.
- **Beta (fin Fase 3):** sincronizar presupuesto Revit→Odoo con diff < 1% vs manual, sobre 3 proyectos piloto.
- **GA (fin Fase 6):** 10 proyectos en producción, latencia p95 de transacciones < 2 s, coste de tokens Claude < 5 USD por sesión típica.

---

**Próximo paso inmediato:** confirmar nombre/visibilidad del repo GitHub y proceder con Fase 0 (bootstrap).
