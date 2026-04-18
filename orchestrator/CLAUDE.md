# orchestrator/ — contexto Claude

FastMCP Python. Punto de entrada: `src/djp_mcp/server.py`.

## Reglas locales

- **FastMCP 2.x** (no `mcp.server.*` SDK low-level).
- **Type hints obligatorios** — FastMCP genera schemas desde ellos.
- **Tools `dev_*`** sólo bajo `--dev` — nunca mergear una PR que las registre incondicionalmente.
- **Tests**: pytest + pytest-asyncio + respx. Nada de HTTP real en unit tests.
- **Lint/types**: `ruff check src/ tests/` y `mypy src/`.

## Cómo añadir una tool nueva

1. Editar el sub-server correspondiente (`revit_client.py` + tool en `server.py` bajo un prefix, o `dev_tools.py` si es dev).
2. Schema se auto-genera desde type hints — usar `Annotated`/`Field` si necesitas descripción por parámetro.
3. Añadir test en `tests/` (mock WebSocket con `respx`).
4. Validar en mcp-inspector.
5. Validar en Claude Code (llamar la tool en conversación).
6. Ejecutar skill `verification-before-completion`.

## Errores comunes

- Olvidar `await` en un tool async → FastMCP devuelve corutina literal.
- Retornar objetos no serializables (datetime sin isoformat, Path sin str()).
- Bloquear el loop con `requests` síncrono en lugar de `httpx.AsyncClient`.
