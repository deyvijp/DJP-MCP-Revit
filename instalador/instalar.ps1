<#
  Pascore · instalador por usuario (sin permisos de administrador).

  Copia el plugin, el agente y el conocimiento del estudio a la carpeta de
  complementos de cada Revit instalado (2024, 2025, 2026), comprueba lo que el
  chat necesita para funcionar y avisa de lo que falte. No toca nada fuera del
  perfil del usuario.

  Uso:  powershell -ExecutionPolicy Bypass -File instalar.ps1 [-Origen <carpeta dist>]
#>
param(
  [string]$Origen = (Join-Path $PSScriptRoot "..\plugin-csharp\dist")
)

$ErrorActionPreference = "Stop"
$avisos = @()

function Ok($t)    { Write-Host "  [ok] $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "  [!]  $t" -ForegroundColor Yellow; $script:avisos += $t }
function Falta($t) { Write-Host "  [x]  $t" -ForegroundColor Red; $script:avisos += $t }

Write-Host "`nPascore · instalación`n" -ForegroundColor Cyan

# ---------------------------------------------------------------- Revit abierto
if (Get-Process Revit -ErrorAction SilentlyContinue) {
  Falta "Revit está abierto. Ciérralo y vuelve a ejecutar el instalador (tiene el complemento bloqueado)."
  exit 1
}

# ---------------------------------------------------------------- años de Revit
$anos = @(2024, 2025, 2026) | Where-Object { Test-Path "C:\Program Files\Autodesk\Revit $_\Revit.exe" }
if (-not $anos) { Falta "No encuentro ninguna versión de Revit 2024, 2025 o 2026."; exit 1 }

foreach ($a in $anos) {
  $paquete = Join-Path $Origen "Revit$a"
  if (-not (Test-Path (Join-Path $paquete "DJPMCP.Plugin.dll"))) {
    Aviso "Revit $a está instalado pero no hay paquete compilado para él en $paquete."
    continue
  }
  $destino = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$a"
  New-Item -ItemType Directory -Force -Path $destino | Out-Null
  Copy-Item -Path (Join-Path $paquete "*") -Destination $destino -Recurse -Force
  Ok "Revit ${a}: complemento, agente y conocimiento copiados a $destino"

  # Una instalación antigua para todos los usuarios choca con esta.
  $vieja = "C:\ProgramData\Autodesk\Revit\Addins\$a\DJPMCP.addin"
  if (Test-Path $vieja) {
    Aviso "Hay una instalación antigua en C:\ProgramData\Autodesk\Revit\Addins\$a (DJPMCP.addin y DJPMCP.Plugin.dll). Revit la marca como duplicada: bórrala con permisos de administrador."
  }
}

# ---------------------------------------------------------------- requisitos del chat
Write-Host "`nRequisitos del asistente`n" -ForegroundColor Cyan

$python = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python.exe -ErrorAction SilentlyContinue }
if ($python -and $python.Source -notlike "*WindowsApps*") {
  Ok "Python: $($python.Source)"
  # Los servidores que conectan la IA con Revit viajan en agente\mcp; sus
  # dependencias se instalan aqui (unos 30 s) para que el primer chat no espere.
  $py = $python.Source -replace "pythonw\.exe$", "python.exe"
  $mcp = Join-Path $destino "agente\mcp"
  if (Test-Path (Join-Path $mcp "requisitos.txt")) {
    & $py -m pip install --quiet --target (Join-Path $mcp "_libs") -r (Join-Path $mcp "requisitos.txt") 2>$null
    if (Test-Path (Join-Path $mcp "_libs\mcp")) { Ok "Servidores de Revit listos (agente\mcp\_libs)" }
    else { Falta "No se instalaron las dependencias de los servidores de Revit; el agente lo reintenta al primer chat." }
  }
} else {
  Falta "Falta Python 3.11 o superior para Windows (python.org). El chat lo necesita para arrancar el agente."
}

$claudeWin = Get-Command claude.exe, claude.cmd -ErrorAction SilentlyContinue | Select-Object -First 1
$claudeWsl = $false
if (-not $claudeWin -and (Get-Command wsl.exe -ErrorAction SilentlyContinue)) {
  $r = & wsl.exe -- sh -c 'ls -1 $HOME/.local/bin/claude /usr/local/bin/claude /usr/bin/claude 2>/dev/null | head -1' 2>$null
  $claudeWsl = [bool]$r
}
if ($claudeWin) { Ok "Claude Code en Windows: $($claudeWin.Source)" }
elseif ($claudeWsl) { Ok "Claude Code en WSL" }
else { Aviso "No encuentro Claude Code. Para usar tu suscripción de Claude instálalo (claude.ai/code); también puedes elegir otro proveedor en Pascore > Configurar." }

if (Get-ChildItem (Join-Path $env:APPDATA "Autodesk\Revit\Addins") -Filter "pyRevit.addin" -Recurse -ErrorAction SilentlyContinue) {
  Ok "pyRevit instalado (el asistente lo usa para leer y modificar el modelo)"
} else {
  Aviso "No encuentro pyRevit. Sin él el asistente conversa y usa el conocimiento del estudio, pero no puede leer ni modificar el modelo."
}

# ---------------------------------------------------------------- resumen
Write-Host ""
if ($avisos.Count -eq 0) {
  Write-Host "Instalación completa. Abre Revit, pestaña Pascore, y pulsa Chat." -ForegroundColor Green
} else {
  Write-Host "Instalación hecha con $($avisos.Count) aviso(s): revísalos arriba." -ForegroundColor Yellow
}
Write-Host "La primera vez, Revit preguntará si carga el complemento: responde 'Cargar siempre'.`n"
