# DJP-MCP Revit plugin — Windows install

## Pre-requisitos (una sola vez)

1. Abrir `install/windows-prep.bat` con doble click.
   Genera un token aleatorio, setea `DJP_REVIT_WS_URL` y `DJP_REVIT_WS_TOKEN` como
   variables de entorno de usuario, y abre el puerto 17820 en el firewall.
2. El script guarda un backup en `%LOCALAPPDATA%\DJPMCP\install-info.txt`. **Copiá
   esos valores al `.env.local` del orquestador** (WSL/Linux).

## Compilar e instalar el plugin

Desde Windows PowerShell, en la raíz del repo:

```powershell
cd plugin-csharp
dotnet build -c Release -p:RevitVersion=2024 -t:PackagePlugin
```

Al terminar, la carpeta `plugin-csharp\dist\Revit2024\` contiene lo listo para copiar:

- `DJPMCP.Plugin.dll`
- `DJPMCP.addin`
- `Fleck.dll`
- (y los `.pdb` / `System.Text.Json.dll` si aplica)

Copiá **todo el contenido** de esa carpeta a:

```
%ProgramData%\Autodesk\Revit\Addins\2024\
```

(ruta típica: `C:\ProgramData\Autodesk\Revit\Addins\2024\`). Necesitás permisos de admin.

## Verificación

1. Abrir Revit 2024 con cualquier documento (o uno vacío — el plugin expone `System.Ping` sin doc).
2. Revit debe preguntar si aceptar el addin de `DeyviJP`; aceptar.
3. El log del plugin se escribe en `%LOCALAPPDATA%\DJPMCP\plugin.log`. Debe aparecer
   `WsServer started on ws://0.0.0.0:17820`.
4. Desde el orquestador (WSL), ejecutar el smoke test:

   ```bash
   cd orchestrator
   uv run pytest tests/test_revit_client.py -v
   ```

   Los tests usan un servidor fake local; para probar contra Revit real hay un
   `dev_ping_revit` tool bajo `--dev` en el MCP server.

## Troubleshooting

| Síntoma                                             | Causa / Fix                                                                        |
| --------------------------------------------------- | ---------------------------------------------------------------------------------- |
| Revit no carga el addin                             | GUID inválido o `Assembly` no encontrado — ver `plugin.log`.                        |
| `auth failed: bad DJP_REVIT_WS_TOKEN` desde Linux   | WSL no ve la env de Windows. Copiar el token de `install-info.txt` a `.env.local`. |
| `cannot reach ws://...`                             | Firewall o IP incorrecta. Verificar con `netstat -ano \| findstr 17820` en Windows. |
| Plugin se niega a iniciar con mensaje "change-me..." | `DJP_REVIT_WS_TOKEN` no seteada; re-correr `windows-prep.bat`.                      |
