# Deploy — Dokploy + GitHub

Guía paso-a-paso para correr el MCP en un VPS con actualizaciones automáticas
cada push a `main`.

## Requisitos

- VPS con Dokploy ya instalado (tuyo: ✓).
- Repo en GitHub (privado o público).
- Dominio apuntado al VPS vía DNS A record.

## 1. GitHub — primer push

```bash
cd /opt/dev-arquitectura/DJP-MCP-Revit

# Crear repo en GitHub vía gh CLI (o web UI).
gh repo create DeyviJP/DJP-MCP-Revit --private --source=. --push

# Alternativa: ya creado el repo en web, agregar remote:
# git remote add origin git@github.com:DeyviJP/DJP-MCP-Revit.git
# git push -u origin main
```

El workflow `.github/workflows/ci.yml` corre ruff + mypy + docker-build en
cada PR. El `release.yml` sube imagen a GHCR en cada push a `main`.

## 2. Dokploy — crear la app

1. Login en Dokploy.
2. **Projects** → **Create Project** → nombre: `djp-mcp`.
3. Dentro del project → **Create Service** → tipo **"Compose"**.
4. **General**:
   - Name: `djp-mcp-orchestrator`
   - Source type: **Git**
   - Provider: GitHub (autorizar OAuth) o Git Manual.
   - Repository: `DeyviJP/DJP-MCP-Revit`
   - Branch: `main`
   - Build path: `/` (raíz del repo)
   - Compose file: `docker-compose.yml`

5. **Environment** → paste:
   ```
   DJP_LOG_LEVEL=INFO
   DJP_EMIT_MODE=compact
   # DJP_REVIT_WS_URL y _TOKEN se dejan vacíos mientras el plugin no
   # tenga modo reverse-connection (ver docs/plans/2026-04-20-remote-mcp).
   FIRECRAWL_API_KEY=fc-xxxxx
   ODOO_URL=https://odoo.tudominio.com
   ODOO_DB=pe-sy
   ODOO_USER=admin
   ODOO_PASSWORD=xxxxx
   ```

6. **Domains** → Add Domain:
   - Host: `mcp.djp-arquitectura.do` (ajustar a tu dominio)
   - Port: `8765` (el del compose)
   - HTTPS: ✓ (Let's Encrypt, certificación automática via Traefik)

7. **Deploy**: botón verde **Deploy**. Tarda 1–3 min la primera vez.

## 3. Webhook auto-deploy

En Dokploy:
- Settings del servicio → **Webhook**.
- Copiar la URL webhook de Dokploy.
- En GitHub → repo → Settings → Webhooks → Add webhook.
- Paste URL + secret.
- Trigger: **Just the push event**.

Cada push a `main` Dokploy pulls + builds + redeploya. Tiempo promedio: 90 s
(con cache Docker de GHA).

## 4. Verificar

```bash
curl -sS https://mcp.djp-arquitectura.do/mcp/
# Debería devolver un handshake MCP (stream SSE).
```

## 5. Conectar Claude Desktop

Claude Desktop → Settings → Connectors → **Add Custom**:
- Name: `djp-mcp-remote`
- URL: `https://mcp.djp-arquitectura.do/mcp/`

El usuario tiene ahora DOS servers MCP:
- `djp-revit` (local, vía DXT, stdio wsl.exe) — tools `revit_*`
- `djp-mcp-remote` (remoto, HTTPS) — tools no-Revit: Odoo, normativas, docs

## Rollback

Si un deploy rompe algo:

```bash
# Opción A — redeploy commit anterior vía Dokploy UI.
# Opción B — pin a imagen GHCR versionada:
# en docker-compose.yml, cambiar "build:" por:
#   image: ghcr.io/deyvijp/djp-mcp-revit:v0.0.1
# push + redeploy.
```

## Logs en vivo

Dokploy UI → servicio → **Logs** tab. O vía SSH:
```bash
docker logs -f djp-mcp
```

## Troubleshooting

| Síntoma | Causa probable | Fix |
|---|---|---|
| `curl` responde 502 Bad Gateway | Container crashed en startup | Ver logs; revisar env vars Odoo |
| `claude_desktop_config error parse` | Stderr del server llega por stdout | Verificar `transport=http`, no stdio, en env |
| `tools/list` vacío | FastMCP no cargó ninguno | Logs `uv run` suelen mostrar ImportError |
| Dokploy no re-deploya | Webhook mal configurado | Probar manual desde UI |
