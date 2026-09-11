# Plan — MCP remoto 100% con auto-deploy (Dokploy ← GitHub)

**Fecha**: 2026-04-20
**Objetivo**: que cualquier arquitecto con el plugin Revit DJP instalado pueda usar el MCP desde Claude Desktop apuntando a un único endpoint `https://mcp.djp-arquitectura.do/mcp/`. Cada `git push` a `main` redeploya la versión nueva sin intervención manual.

---

## Arquitectura objetivo — reverse connection

El cuello de botella actual: el plugin Revit escucha en `ws://127.0.0.1:17820` (solo localhost del PC del usuario). Un VPS remoto no puede alcanzar localhost ajenos. Solución: **invertir el sentido de la conexión** — el plugin sale HACIA el VPS.

```
    Usuario (Windows)                         VPS Dokploy
 ┌──────────────────────┐                ┌─────────────────────┐
 │ Revit + plugin DJP   │   wss:// ←─────│ MCP orchestrator    │
 │ (WS client, outbound)│   (token auth) │ + WS broker         │
 │                      │                │                     │
 └──────────────────────┘                │   HTTPS MCP         │
                                         │   (SSE / Streamable)│
                                         └──────────┬──────────┘
                                                    │
                                         ┌──────────┴──────────┐
                                         │ Claude Desktop       │
                                         │ (Connector URL)      │
                                         └─────────────────────┘
```

Ventajas:
- Cero puertos abiertos en el router del arquitecto.
- IP del usuario puede cambiar sin romper nada.
- TLS end-to-end (wss + https).
- Multi-tenant: cada usuario autentica con su token; el broker rutea al bridge correcto.

---

## Fases

### Fase 0 — Estado actual (listo)
- Plugin C# con 30 commands, WebSocket **listening** local.
- Orchestrator FastMCP en Python con stdio + HTTP transport.
- DXT funciona con Claude Desktop vía WSL.
- Dockerfile + docker-compose creados.

### Fase 1 — GitHub + CD Dokploy (sin Revit remoto aún)
**Entregable**: push a `main` → Dokploy rebuildea imagen → MCP remoto actualizado.

Tareas:
1. Crear repo privado en GitHub `DeyviJP/DJP-MCP-Revit`.
2. Push del código actual (plugin + orchestrator + dxt + docker-compose).
3. `.github/workflows/ci.yml`: lint + tests + build docker en cada PR.
4. `.github/workflows/release.yml`: tag `v*.*.*` → build + push image a GHCR.
5. Dokploy → nueva app tipo Compose → link GitHub → rama `main`.
6. Configurar dominio `mcp.djp-arquitectura.do` + TLS.
7. Env vars en Dokploy UI (sin `DJP_REVIT_WS_*` todavía).

Output: `https://mcp.djp-arquitectura.do/mcp/` funcionando con tools no-Revit (Odoo + normativas + docs RAG).

**Tiempo estimado**: 4 h (la mitad es wait de DNS + Let's Encrypt).

### Fase 2 — Plugin reverse-connection
**Entregable**: plugin Revit conecta hacia el VPS; tools `revit_*` funcionan desde el MCP remoto.

Cambios código:
1. `WsServer.cs` → renombrar a `WsBridgeClient.cs` y reescribir como cliente:
   - Conecta a `wss://mcp.djp-arquitectura.do/revit-bridge/`.
   - Headers: `Authorization: Bearer <user_token>`, `X-Machine-ID`, `X-Revit-Version`.
   - Auto-reconnect con backoff exponencial.
   - Recibe CommandRequest → ejecuta en `RevitDispatcher` → envía CommandResponse.
2. Orchestrator Python: agregar `relay_server.py`:
   - Endpoint WS `/revit-bridge/` recibe conexiones de plugins.
   - Mantiene mapa `{user_token: active_bridge_websocket}`.
   - Tool calls `revit_*` → routed al bridge del usuario autenticado.
3. Auth:
   - Tokens por usuario en `users.json` (fase inicial) o en Odoo `res.users` custom field.
   - Claude Desktop MCP pasa `Authorization: Bearer` → lookup user → find bridge.

Migration path:
- Plugin v2 sigue soportando modo local listen (backwards compat).
- Config env `DJP_MODE=client|server` decide comportamiento.

**Tiempo estimado**: 12 h.

### Fase 3 — Multi-tenant + billing
**Entregable**: SaaS funcional, cada arquitecto su Odoo, facturación Stripe.

- OAuth2 con Claude / Google.
- Plan gratis: 100 calls/mes.
- Plan Pro: $29/mes, unlimited.
- Dashboard web para ver usage.

**Tiempo estimado**: 40 h (sprint completo).

---

## Ejecución inmediata (esta sesión)

Priorizo lo que se puede hacer sin romper nada:

1. **S2 — loader Python de normativas** (20 min).
2. **S2 — exponer normativas como MCP Resources** (15 min).
3. **Dockerfile hardening** (.dockerignore ya hecho; falta multi-arch) (10 min).
4. **README de deploy Dokploy paso-a-paso** (20 min).
5. **GitHub Actions: `ci.yml` con ruff + mypy + pytest** (15 min).
6. **.github/workflows/release.yml: docker publish GHCR** (15 min).

Luego queda para el usuario:
- Crear repo GitHub y push inicial.
- Conectar Dokploy al repo.
- Apuntar DNS.

---

## Referencias

- Dokploy docs: https://dokploy.com/docs
- MCP Streamable HTTP transport: https://modelcontextprotocol.io/docs/concepts/transports
- DXT format: https://github.com/anthropics/dxt
- WSL + env vars: `WSLENV` whitelist
