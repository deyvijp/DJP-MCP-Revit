<#
  Pascore · arma el .zip para instalar en otro equipo.

  Toma lo compilado en plugin-csharp\dist (compilar antes cada año de Revit) y
  deja instalador\salida\Pascore-<versión del agente>-<fecha>.zip con:
    instalar.ps1, desinstalar.ps1, INSTALAR.md
    paquete\Revit<año>   complemento, agente, motor, conocimiento y skills
    pyrevit\             las dos extensiones que conectan el asistente con Revit

  Uso:  powershell -ExecutionPolicy Bypass -File empaquetar.ps1
#>
$ErrorActionPreference = "Stop"

$raiz = Split-Path $PSScriptRoot -Parent
$dist = Join-Path $raiz "plugin-csharp\dist"
$anos = @(2024, 2025, 2026) | Where-Object { Test-Path (Join-Path $dist "Revit$_\DJPMCP.Plugin.dll") }
if (-not $anos) { Write-Host "No hay nada compilado en $dist." -ForegroundColor Red; exit 1 }
foreach ($a in $anos) {
  if (-not (Test-Path (Join-Path $dist "Revit$a\agente\skills"))) {
    Write-Host "dist\Revit$a no trae las skills: vuelve a compilar ese año." -ForegroundColor Red; exit 1
  }
}

$agente = [IO.File]::ReadAllText((Join-Path $raiz "agente\pascore_agente.py"))
$version = "0"
if ($agente -match 'PascoreAgente/([0-9.]+)') { $version = $Matches[1] }
$nombre = "Pascore-$version-" + (Get-Date -Format "yyyyMMdd-HHmm")
$salida = Join-Path $PSScriptRoot "salida"
$armado = Join-Path $salida $nombre

Remove-Item $armado -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path (Join-Path $armado "paquete") | Out-Null
foreach ($f in "instalar.ps1", "desinstalar.ps1", "INSTALAR.md") { Copy-Item (Join-Path $PSScriptRoot $f) $armado }
foreach ($a in $anos) { Copy-Item (Join-Path $dist "Revit$a") (Join-Path $armado "paquete\Revit$a") -Recurse }
Copy-Item (Join-Path $PSScriptRoot "pyrevit") (Join-Path $armado "pyrevit") -Recurse

# Nada de lo que genera el equipo donde se compiló.
Get-ChildItem $armado -Recurse -Directory -Include "__pycache__", "_libs", "built" |
  Sort-Object { $_.FullName.Length } -Descending | Remove-Item -Recurse -Force -ErrorAction SilentlyContinue

$zip = "$armado.zip"
Compress-Archive -Path (Join-Path $armado "*") -DestinationPath $zip -Force
Remove-Item $armado -Recurse -Force
$mb = [math]::Round((Get-Item $zip).Length / 1MB, 1)
Write-Host "Paquete listo: $zip ($mb MB; Revit $($anos -join ', '))" -ForegroundColor Green
