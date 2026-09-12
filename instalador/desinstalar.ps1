<#
  Pascore · desinstalador por usuario.

  Quita el complemento, el agente y el conocimiento de las carpetas de
  complementos de Revit del usuario. La configuración del modelo y la clave
  (%APPDATA%\Pascore) solo se borran con -Todo.

  Uso:  powershell -ExecutionPolicy Bypass -File desinstalar.ps1 [-Todo]
#>
param([switch]$Todo)

if (Get-Process Revit -ErrorAction SilentlyContinue) {
  Write-Host "Revit está abierto. Ciérralo y vuelve a ejecutar el desinstalador." -ForegroundColor Red
  exit 1
}

# Solo lo que instala Pascore: el resto de complementos del usuario no se toca.
$propios = @("DJPMCP.addin", "DJPMCP.Plugin.dll", "DJPMCP.Plugin.pdb", "Fleck.dll",
             "Nice3point.Revit.Toolkit.dll", "agente")

foreach ($a in 2024, 2025, 2026) {
  $carpeta = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$a"
  if (-not (Test-Path (Join-Path $carpeta "DJPMCP.addin"))) { continue }
  foreach ($n in $propios) {
    $ruta = Join-Path $carpeta $n
    if (Test-Path $ruta) { Remove-Item $ruta -Recurse -Force }
  }
  Write-Host "  Revit ${a}: Pascore quitado" -ForegroundColor Green
}

Get-Process pythonw -ErrorAction SilentlyContinue |
  Where-Object { $_.Path -and (Get-CimInstance Win32_Process -Filter "ProcessId=$($_.Id)").CommandLine -like "*pascore_agente.py*" } |
  Stop-Process -Force -ErrorAction SilentlyContinue

if ($Todo) {
  Remove-Item (Join-Path $env:APPDATA "Pascore") -Recurse -Force -ErrorAction SilentlyContinue
  Write-Host "  Configuración, clave local y registro borrados" -ForegroundColor Green
}
Write-Host "Listo."
