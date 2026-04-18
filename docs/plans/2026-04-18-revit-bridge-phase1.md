# Plan: Puente bidireccional MCP ↔ Revit — Fase 1

**Goal:** desde Claude Code en Linux/WSL, llamar un tool MCP que cree un muro en una sesión viva de Revit 2024 en Windows, con dry-run por defecto y rollback transaccional.

**Blast radius:** repo (código) + una PC Windows con Revit + modelo `.rvt` de prueba (no cliente real). Red: puerto local en la máquina Windows.

**Reversibility:**
- Código: `git revert` trivial.
- Plugin instalado: borrar `.addin` de `%ProgramData%\Autodesk\Revit\Addins\2024\` — reversible.
- Modelo `.rvt` de prueba: se trabaja sobre fixture versionado o archivo nuevo en blanco — nunca sobre modelo cliente.
- Transaction rollback garantiza que una falla a mitad de comando no deja geometría parcial.

**Convenciones:**
- `[LINUX]` = corre en este host (orchestrator/Python).
- `[WINDOWS]` = corre en la PC con Revit (plugin/C#).
- `[BOTH]` = acciones de repo, CI, docs.
- Cada tarea ≤ 5 min; si parece más, está mal escrita y hay que partirla.

**Contrato de protocolo (fijado antes de empezar):**
- Transporte: WebSocket texto, JSON por frame.
- Request: `{"id": "<uuid>", "method": "<CommandName>", "params": {...}}`
- Response OK: `{"id": "<uuid>", "result": {...}}`
- Response error: `{"id": "<uuid>", "error": {"code": "...", "message": "..."}}`
- Auth: primer frame del cliente = `{"type": "hello", "token": "<bearer>"}`. Si no matchea `DJP_REVIT_WS_TOKEN` del plugin → cierre con código 4401.
- Heartbeat: `{"type": "ping"}` / `{"type": "pong"}` cada 15 s.

---

## Fase 1.A — Contratos y dependencias (ambos lados)

- [ ] A1. **[BOTH]** Documentar el contrato de protocolo en `docs/architecture.md` sección nueva *"WS protocol"*. — `docs/architecture.md` — Verify: `grep -c "WS protocol" docs/architecture.md` → `1`.
- [ ] A2. **[WINDOWS]** Elegir lib WS C#: añadir `Fleck` 1.2.x a `DJPMCP.Plugin.csproj` como PackageReference. — `plugin-csharp/DJPMCP.Plugin.csproj` — Verify: `dotnet restore -p:RevitVersion=2024` → sin errores.
- [ ] A3. **[LINUX]** Añadir `websockets>=12` a `orchestrator/pyproject.toml` deps. — `orchestrator/pyproject.toml` — Verify: `cd orchestrator && uv sync` → instala sin error.
- [ ] A4. **[BOTH]** Añadir variables env `DJP_REVIT_WS_URL` (ej. `ws://192.168.1.50:17820`) y `DJP_REVIT_WS_TOKEN` en `orchestrator/.mcp.json.example` y en `plugin-csharp/README.md`. — esos dos archivos — Verify: `grep DJP_REVIT_WS_TOKEN orchestrator/.mcp.json.example plugin-csharp/README.md` → 2 matches.

---

## Fase 1.B — Plugin: WS server + auth + handshake (Windows)

- [ ] B1. **[WINDOWS]** Crear `WsServer.cs` con `Start(string url, string token)` / `Stop()` usando Fleck. Acepta conexiones, guarda sessions en `ConcurrentDictionary`. — `plugin-csharp/src/WSServer/WsServer.cs` — Verify: `dotnet build -p:RevitVersion=2024` → compila.
- [ ] B2. **[WINDOWS]** Añadir handshake en `WsServer`: primer mensaje debe ser `{type:"hello", token}`; si token != env → cerrar con código 4401. — mismo archivo — Verify: TUnit test `WsServerAuthTests.RejectsBadToken` → pasa.
- [ ] B3. **[WINDOWS]** Añadir heartbeat en `WsServer`: responder `{type:"pong"}` a `{type:"ping"}`. — mismo archivo — Verify: TUnit test `WsServerAuthTests.HeartbeatRoundTrip` → pasa.
- [ ] B4. **[WINDOWS]** Wire `WsServer.Start()` en `DjpApplication.OnStartup` leyendo `DJP_REVIT_WS_URL` / `DJP_REVIT_WS_TOKEN`; `OnShutdown` llama `Stop()`. Si faltan envs → log + `Result.Succeeded` sin abrir socket (no crashea Revit). — `plugin-csharp/src/Addin/DjpApplication.cs` — Verify: `dotnet build` → OK; inspección manual del código.
- [ ] B5. **[WINDOWS]** Añadir logger de archivo en `%LOCALAPPDATA%\DJPMCP\plugin.log` (NLog o `System.IO.File` append simple). Logear startup, conexiones, auth fail, shutdown. — `plugin-csharp/src/Addin/Logger.cs` (nuevo) — Verify: TUnit test escribe línea y valida archivo.

---

## Fase 1.C — Plugin: ExternalEvent + CommandRegistry + Ping (Windows)

- [ ] C1. **[WINDOWS]** Crear `CommandRegistry.cs` con `Register(IDjpCommand)` + `TryGet(name)`; singleton estático. — `plugin-csharp/src/WSServer/CommandRegistry.cs` — Verify: TUnit `CommandRegistryTests.RegistersAndRetrieves` → pasa.
- [ ] C2. **[WINDOWS]** Crear `RevitDispatcher : IExternalEventHandler`. `Raise(request, tcs)` encola; `Execute(UIApplication)` drena la cola, busca el comando en `CommandRegistry`, ejecuta contra `doc`, completa el `TaskCompletionSource`. — `plugin-csharp/src/WSServer/RevitDispatcher.cs` — Verify: compila; inspección.
- [ ] C3. **[WINDOWS]** Conectar `WsServer` → `RevitDispatcher`: al recibir request JSON-RPC, crear `TCS<string>`, `Raise`, `await`, serializar respuesta. Errores → `{error:{code,message}}`. — `plugin-csharp/src/WSServer/WsServer.cs` — Verify: TUnit integration con `FakeDispatcher` → request fluye end-to-end.
- [ ] C4. **[WINDOWS]** Implementar `PingCommand : IDjpCommand` (`System.Ping`) que retorna `{revit_version, document_title}`. Read-only, NO Transaction. — `plugin-csharp/src/CommandSet/Access/PingCommand.cs` — Verify: TUnit `PingCommandTests.ReturnsVersionAndTitle` con mock `Document` → pasa.
- [ ] C5. **[WINDOWS]** Implementar `ListCommandsCommand` (`System.ListCommands`) que retorna todos los `Name`/`Description` del registry. Read-only. — `plugin-csharp/src/CommandSet/Access/ListCommandsCommand.cs` — Verify: TUnit `ListCommandsTests.EnumeratesRegistered` → pasa con 2 comandos registrados.
- [ ] C6. **[WINDOWS]** Registrar `PingCommand` y `ListCommandsCommand` en `DjpApplication.OnStartup` antes de `WsServer.Start()`. — `DjpApplication.cs` — Verify: build OK.

---

## Fase 1.D — Plugin: primer comando de escritura `Architecture.CreateWall` (Windows)

- [ ] D1. **[WINDOWS]** Definir DTO `CreateWallArgs { double x1, y1, x2, y2; string levelName; double height; string? wallTypeName; bool apply; }`. — `plugin-csharp/src/CommandSet/Architecture/CreateWallArgs.cs` — Verify: build OK.
- [ ] D2. **[WINDOWS]** Implementar `CreateWallCommand.Execute` **dry-run branch** (`apply=false`): resolver `Level` por nombre, resolver `WallType`, validar que exista; devolver `{preview:{level_id, walltype_id, length_mm, height_mm, would_create:"Wall"}}` SIN transacción. — `plugin-csharp/src/CommandSet/Architecture/CreateWallCommand.cs` — Verify: TUnit `CreateWallCommandTests.DryRunReturnsPreview` → pasa sin tocar doc.
- [ ] D3. **[WINDOWS]** Implementar branch `apply=true`: `using var tx = new Transaction(doc, "DJP CreateWall"); tx.Start();` → `Wall.Create(...)` → `tx.Commit()`; `catch { tx.RollBack(); throw; }`. Retorna `{wall_id, element_unique_id}`. — mismo archivo — Verify: TUnit `CreateWallCommandTests.AppliesAndCommits` con fixture `.rvt` en blanco → muro existe post-commit.
- [ ] D4. **[WINDOWS]** TUnit test `CreateWallCommandTests.RollbackOnException` — inyectar `Level` inválido a mitad, esperar `tx.RollBack()` + `ElementId.InvalidElementId` no presente en doc. — `plugin-csharp/tests/CreateWallCommandTests.cs` — Verify: `dotnet test -p:RevitVersion=2024 --filter RollbackOnException` → pasa.
- [ ] D5. **[WINDOWS]** Registrar `CreateWallCommand` con nombre `Architecture.CreateWall` en `DjpApplication.OnStartup`. — `DjpApplication.cs` — Verify: build OK.
- [ ] D6. **[WINDOWS]** Multi-año: envolver cualquier llamada a `Wall.Create` que difiera entre 2024/2025/2026 en `#if REVIT2024/2025/2026`. Hoy la firma es igual; dejar `#if REVIT2026 // ensayo futuro` comentado como recordatorio. — `CreateWallCommand.cs` — Verify: `dotnet build -p:RevitVersion=2024` y `-p:RevitVersion=2025` → ambos compilan (si 2025 SDK disponible; si no, skip y anotar).

---

## Fase 1.E — Orchestrator: WS client real (Linux)

- [ ] E1. **[LINUX]** Reemplazar `RevitClient._send` stub por cliente `websockets` con reconexión, heartbeat, correlación por `id` (uuid4) usando `asyncio.Future` por pendiente. — `orchestrator/src/djp_mcp/revit_client.py` — Verify: `ruff check src/` y `mypy src/` → sin errores.
- [ ] E2. **[LINUX]** Añadir handshake cliente: al conectar enviar `{type:"hello", token}`; si servidor cierra con 4401 → `RevitAuthError`. — mismo archivo — Verify: pytest `test_revit_client.py::test_rejects_bad_token` con server fake (websockets) → pasa.
- [ ] E3. **[LINUX]** Test pytest+respx/websockets: `test_ping_roundtrip` levanta server fake que responde `System.Ping` con versión/título; cliente recibe `{ok:true, latency_ms, revit_version, document_title}`. — `orchestrator/tests/test_revit_client.py` — Verify: `pytest tests/test_revit_client.py -k ping_roundtrip` → pasa.
- [ ] E4. **[LINUX]** Test `test_not_connected_reason`: sin server → `{ok:false, reason, hint}` sin excepción. — mismo archivo — Verify: `pytest -k not_connected` → pasa.

---

## Fase 1.F — Orchestrator: tool `revit_apply_create_wall` con dry-run (Linux)

- [ ] F1. **[LINUX]** Crear sub-módulo `architecture_tools.py` con `register_architecture_tools(mcp, revit)`. — `orchestrator/src/djp_mcp/architecture_tools.py` — Verify: import en `server.py`; `mypy` OK.
- [ ] F2. **[LINUX]** Implementar tool `revit_apply_create_wall(x1, y1, x2, y2, level_name, height_m, wall_type=None, apply=False, ctx)`. Tipo de retorno: `dict[str, Any]`. — mismo archivo — Verify: schema autogenerado se ve en `mcp-inspector` con `apply` default `false`.
- [ ] F3. **[LINUX]** Dry-run path (`apply=False`): llama `revit.call("Architecture.CreateWall", {...args, apply:false})`; retorna `{mode:"dry_run", preview: {...}}`. Sin flag → NUNCA escribir. — mismo archivo — Verify: pytest `test_create_wall_dry_run_does_not_write` con fake server que falla si ve `apply:true` cuando no debe → pasa.
- [ ] F4. **[LINUX]** Apply path (`apply=True`): llama el mismo comando con `apply:true`; retorna `{mode:"applied", wall_id, element_unique_id}`. — mismo archivo — Verify: pytest `test_create_wall_apply_returns_id` con fake server → pasa.
- [ ] F5. **[LINUX]** Registrar `register_architecture_tools` en `server.py`. — `orchestrator/src/djp_mcp/server.py` — Verify: `mcp-inspector` lista `revit_apply_create_wall` en tools.

---

## Fase 1.G — Build + empaquetado `.addin` (Windows)

- [ ] G1. **[WINDOWS]** Crear manifest `DJPMCP.addin` con `VendorId=DJP`, `AssemblyName=DJPMCP.Plugin.dll`, `AddInId=<GUID fijo>`, `FullClassName=DJPMCP.Plugin.Addin.DjpApplication`. — `plugin-csharp/install/DJPMCP.addin` — Verify: inspección; GUID no en `.gitignore`.
- [ ] G2. **[WINDOWS]** Añadir target MSBuild `PackagePlugin` que copia `DJPMCP.Plugin.dll + DJPMCP.addin + Fleck.dll` a `plugin-csharp/dist/Revit2024/`. — `plugin-csharp/DJPMCP.Plugin.csproj` — Verify: `dotnet build -p:RevitVersion=2024 -t:PackagePlugin` → `dist/Revit2024/` tiene 3 archivos.
- [ ] G3. **[WINDOWS]** Documentar instalación en `plugin-csharp/install/README.md`: copiar `dist/Revit2024/*` a `%ProgramData%\Autodesk\Revit\Addins\2024\`. — nuevo archivo — Verify: sección *"Installation"* presente con la ruta exacta.

---

## Fase 1.H — Instalación en la PC Windows (manual, usuario)

- [ ] H1. **[WINDOWS]** Cerrar Revit si está abierto. — N/A — Verify: Task Manager no muestra `Revit.exe`.
- [ ] H2. **[WINDOWS]** Copiar `plugin-csharp/dist/Revit2024/DJPMCP.addin` y `.dll`s a `%ProgramData%\Autodesk\Revit\Addins\2024\`. — carpeta Revit Addins — Verify: `dir "%ProgramData%\Autodesk\Revit\Addins\2024\DJPMCP*"` → lista 3 archivos.
- [ ] H3. **[WINDOWS]** Setear envs user-level: `setx DJP_REVIT_WS_URL "ws://0.0.0.0:17820"` y `setx DJP_REVIT_WS_TOKEN "<token-largo-aleatorio>"`. Anotar token para el cliente Linux. — registro user env — Verify: nueva terminal → `echo %DJP_REVIT_WS_TOKEN%` → valor.
- [ ] H4. **[WINDOWS]** Abrir firewall: `New-NetFirewallRule -DisplayName "DJP MCP" -Direction Inbound -LocalPort 17820 -Protocol TCP -Action Allow` (PowerShell admin). — N/A — Verify: `Get-NetFirewallRule -DisplayName "DJP MCP"` → existe.
- [ ] H5. **[WINDOWS]** Lanzar Revit 2024; menú Add-Ins debe mostrar el plugin sin popup de error. — N/A — Verify: revisar `%LOCALAPPDATA%\DJPMCP\plugin.log` → línea *"WsServer started on ws://0.0.0.0:17820"*.
- [ ] H6. **[WINDOWS]** Abrir un proyecto `.rvt` en blanco (plantilla arquitectónica métrica) — NO un modelo cliente. — N/A — Verify: título de la ventana muestra nombre de archivo nuevo.

---

## Fase 1.I — Configurar cliente Linux contra la PC Windows

- [ ] I1. **[LINUX]** Obtener IP LAN de la PC Windows (`ipconfig` en Windows). Actualizar `orchestrator/.env.local` con `DJP_REVIT_WS_URL=ws://<IP>:17820` y `DJP_REVIT_WS_TOKEN=<token-de-H3>`. — `orchestrator/.env.local` (gitignored) — Verify: `grep DJP_REVIT_WS_URL orchestrator/.env.local` → valor correcto.
- [ ] I2. **[LINUX]** Verificar alcance de red: `nc -zv <IP> 17820` desde WSL. — N/A — Verify: `succeeded`. Si falla → revisar firewall H4 y que Revit esté abierto (H5).

---

## Fase 1.J — Humo end-to-end (dry-run primero, apply después)

- [ ] J1. **[LINUX]** Desde Claude Code llamar `dev_ping_revit`. — N/A — Verify: respuesta `{ok:true, latency_ms:<num>, revit_version:"2024.x", document_title:"<archivo>"}`.
- [ ] J2. **[LINUX]** Llamar `dev_list_commands`. — N/A — Verify: respuesta incluye `["System.Ping","System.ListCommands","Architecture.CreateWall"]`.
- [ ] J3. **[LINUX] DRY-RUN** Llamar `revit_apply_create_wall(x1=0, y1=0, x2=5, y2=0, level_name="Nivel 1", height_m=3.0)` (sin `apply`). — N/A — Verify: respuesta `{mode:"dry_run", preview:{level_id:..., length_mm:5000, height_mm:3000, would_create:"Wall"}}` y el modelo Revit NO cambia (contar muros antes/después).
- [ ] J4. **[LINUX] APPLY** Mismo call con `apply=True`. — N/A — Verify: respuesta `{mode:"applied", wall_id, element_unique_id}`; en Revit aparece el muro y el contador sube +1.
- [ ] J5. **[WINDOWS]** Hacer `Ctrl+Z` en Revit. — N/A — Verify: el muro desaparece (el commit es una sola transacción nombrada "DJP CreateWall" → 1 undo limpio).
- [ ] J6. **[LINUX] ROLLBACK** Llamar `revit_apply_create_wall(apply=True, level_name="Nivel Inexistente", ...)`. — N/A — Verify: respuesta con `error.code="LEVEL_NOT_FOUND"`, el modelo NO tiene geometría parcial, y `plugin.log` muestra *"Transaction rolled back: LEVEL_NOT_FOUND"*.
- [ ] J7. **[LINUX] AUTH** Poner `DJP_REVIT_WS_TOKEN` mal en el cliente y llamar `dev_ping_revit`. — N/A — Verify: `{ok:false, reason:"auth failed"}`; restaurar token.

---

## Fase 1.K — Cierre

- [ ] K1. **[BOTH]** Correr skill `verification-before-completion`. — N/A — Verify: checklist sin ítems abiertos.
- [ ] K2. **[BOTH]** Commit por fase (A→K como PRs separadas, trunk-based) con mensaje `feat(bridge): <fase>`. — git — Verify: `git log --oneline main..HEAD` → lista limpia.
- [ ] K3. **[BOTH]** Actualizar `docs/architecture.md` con diagrama ASCII del flujo final. — `docs/architecture.md` — Verify: sección *"Bridge data flow"* presente.

---

## Rollback

- **Si falla cualquier task A–G (solo código):** `git reset --hard <SHA previo>` en el worktree afectado. No se instaló nada aún.
- **Si falla en H (instalación Windows):** borrar `%ProgramData%\Autodesk\Revit\Addins\2024\DJPMCP.*`; reiniciar Revit; eliminar envs con `setx DJP_REVIT_WS_URL ""`; remover regla de firewall con `Remove-NetFirewallRule -DisplayName "DJP MCP"`.
- **Si J4 (apply) escribió algo no deseado:** `Ctrl+Z` en Revit (commit es 1 undo); o cerrar sin guardar. Nunca probar sobre modelo cliente — el plan exige archivo en blanco en H6.
- **Si J6 (rollback test) no rolbackea:** bug crítico. Marcar `CreateWallCommand` como `Experimental`, remover del registry (C6 rollback), abrir issue bloqueante. Revit no debe quedar con geometría huérfana: revisar manualmente el archivo, descartar cambios.

---

## Notas para el arquitecto

- Después de J5 OK, este puente es válido para **una** operación de escritura. Los casos del ADR `revit-generate-variants` (generar N variantes) construyen sobre esto: cada variante = 1 `TransactionGroup` assimilated compuesto de varios `IDjpCommand` de escritura del mismo patrón que `CreateWall`.
- La regla *"apply=False por defecto"* se mantiene en **todos** los tools de escritura futuros — es la misma disciplina que Odoo en `CLAUDE.md`.
- Nunca probar contra `.rvt` de cliente hasta que pase Fase 2 (solver + compliance checker) con firma de arquitecto responsable.
