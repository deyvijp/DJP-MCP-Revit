<#
  Pascore · instalador por usuario.

  Deja un equipo con Windows (sin WSL) listo para trabajar con Pascore en
  Revit 2024, 2025 o 2026:
    - complemento, agente, motor, conocimiento y métodos del estudio (skills)
      en la carpeta de complementos de cada Revit instalado;
    - pyRevit con las dos extensiones que dejan al asistente leer y modificar
      el modelo, y sus rutas encendidas;
    - Python para el agente y las librerías del motor (láminas, PDF, Excel);
    - Codex (ChatGPT) y Claude Code, los clientes oficiales con los que el
      asistente usa la suscripción de cada uno. Claude Code en Windows ejecuta
      sus órdenes con Git Bash, así que también Git para Windows.
  Lo que falta se instala con winget. Con -SinDescargas solo comprueba y avisa.

  Uso:  powershell -ExecutionPolicy Bypass -File instalar.ps1 [-SinDescargas] [-Origen <carpeta>]
#>
param(
  [string]$Origen = "",
  [switch]$SinDescargas
)

$ErrorActionPreference = "Stop"
$avisos = @()

function Ok($t)    { Write-Host "  [ok] $t" -ForegroundColor Green }
function Aviso($t) { Write-Host "  [!]  $t" -ForegroundColor Yellow; $script:avisos += $t }
function Falta($t) { Write-Host "  [x]  $t" -ForegroundColor Red; $script:avisos += $t }

function Refrescar-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}

# Instala con winget en el perfil del usuario; si el paquete no admite ese
# ámbito, en el suyo. Devuelve $true si winget terminó bien.
function Con-Winget([string]$id, [string]$nombre, [string]$override = "") {
  if ($SinDescargas) { return $false }
  if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
    Aviso "No encuentro winget para instalar ${nombre}: instálalo a mano."
    return $false
  }
  Write-Host "  ...  instalando $nombre" -ForegroundColor Gray
  $base = @("install", "-e", "--id", $id, "--silent", "--accept-package-agreements",
            "--accept-source-agreements", "--disable-interactivity")
  if ($override) { $base += @("--override", $override) }
  $usuario = $base + @("--scope", "user")
  & winget.exe @usuario | Out-Null
  if ($LASTEXITCODE -ne 0) { & winget.exe @base | Out-Null }
  $bien = ($LASTEXITCODE -eq 0)
  Refrescar-Path
  return $bien
}

# Un ejecutable por el PATH o por las carpetas donde lo dejan sus instaladores
# (el PATH de esta consola no ve lo recién instalado).
function Buscar-Exe([string[]]$nombres, [string[]]$carpetas) {
  foreach ($n in $nombres) {
    $c = Get-Command $n -ErrorAction SilentlyContinue | Where-Object { $_.Source -notlike "*WindowsApps*" } | Select-Object -First 1
    if ($c) { return $c.Source }
  }
  foreach ($d in $carpetas) {
    foreach ($n in $nombres) {
      $r = Join-Path ([Environment]::ExpandEnvironmentVariables($d)) $n
      if (Test-Path $r) { return $r }
    }
  }
  return $null
}

# Python 3.11 o superior: por el PATH o donde lo instala python.org / winget,
# nunca el alias de la Microsoft Store.
function Buscar-Python {
  $candidatos = @(Get-Command python.exe -All -ErrorAction SilentlyContinue | ForEach-Object { $_.Source })
  $candidatos += @(Get-ChildItem "$env:LOCALAPPDATA\Programs\Python\Python3*\python.exe", "$env:ProgramFiles\Python3*\python.exe" -ErrorAction SilentlyContinue |
                   Sort-Object { [int]($_.Directory.Name -replace '^Python3(\d+).*$', '$1') } -Descending | ForEach-Object { $_.FullName })
  foreach ($c in $candidatos) {
    if (-not $c -or $c -like "*WindowsApps*") { continue }
    $v = & $c -c "import sys; print(int(sys.version_info >= (3, 11)))" 2>$null
    if ("$v".Trim() -eq "1") { return $c }
  }
  return $null
}

function Hay-PyRevit {
  foreach ($raiz in @((Join-Path $env:APPDATA "Autodesk\Revit\Addins"), "C:\ProgramData\Autodesk\Revit\Addins")) {
    if (Get-ChildItem $raiz -Filter "pyRevit.addin" -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1) { return $true }
  }
  return $false
}

# Pone clave = valor en una sección del ini de pyRevit sin tocar lo demás.
# UTF-8 sin BOM: con BOM el lector de pyRevit no reconoce la primera sección.
function Poner-Ini([string]$ruta, [string]$seccion, [string]$clave, [string]$valor) {
  $lineas = New-Object System.Collections.Generic.List[string]
  if (Test-Path $ruta) { foreach ($l in [IO.File]::ReadAllLines($ruta)) { $lineas.Add($l) } }
  $ini = -1; $fin = $lineas.Count
  for ($i = 0; $i -lt $lineas.Count; $i++) {
    $t = $lineas[$i].Trim()
    if ($t -match '^\[.*\]$') {
      if ($ini -ge 0) { $fin = $i; break }
      if ($t -eq "[$seccion]") { $ini = $i }
    }
  }
  if ($ini -lt 0) {
    if ($lineas.Count -gt 0 -and $lineas[$lineas.Count - 1].Trim()) { $lineas.Add("") }
    $lineas.Add("[$seccion]")
    $lineas.Add("$clave = $valor")
  } else {
    $hecho = $false
    for ($i = $ini + 1; $i -lt $fin; $i++) {
      if ($lineas[$i] -match ("^\s*" + [regex]::Escape($clave) + "\s*=")) { $lineas[$i] = "$clave = $valor"; $hecho = $true; break }
    }
    if (-not $hecho) { $lineas.Insert($ini + 1, "$clave = $valor") }
  }
  [IO.File]::WriteAllLines($ruta, $lineas, (New-Object System.Text.UTF8Encoding $false))
}

Write-Host "`nPascore · instalación`n" -ForegroundColor Cyan

# ---------------------------------------------------------------- Revit abierto
if (Get-Process Revit -ErrorAction SilentlyContinue) {
  Falta "Revit está abierto. Ciérralo y vuelve a ejecutar el instalador (tiene el complemento bloqueado)."
  exit 1
}

# ---------------------------------------------------------------- de dónde se instala
# El .zip trae paquete\ junto a este archivo; en el repo, lo compilado en dist\.
if (-not $Origen) {
  $Origen = Join-Path $PSScriptRoot "paquete"
  if (-not (Test-Path $Origen)) { $Origen = Join-Path $PSScriptRoot "..\plugin-csharp\dist" }
}
$pyrevitOrigen = Join-Path $PSScriptRoot "pyrevit"

# ---------------------------------------------------------------- complemento por año
$anos = @(2024, 2025, 2026) | Where-Object { Test-Path "C:\Program Files\Autodesk\Revit $_\Revit.exe" }
if (-not $anos) { Falta "No encuentro ninguna versión de Revit 2024, 2025 o 2026."; exit 1 }

$destinos = @()
foreach ($a in $anos) {
  $paquete = Join-Path $Origen "Revit$a"
  if (-not (Test-Path (Join-Path $paquete "DJPMCP.Plugin.dll"))) {
    Aviso "Revit $a está instalado pero no hay paquete compilado para él en $paquete."
    continue
  }
  $destino = Join-Path $env:APPDATA "Autodesk\Revit\Addins\$a"
  New-Item -ItemType Directory -Force -Path $destino | Out-Null
  Copy-Item -Path (Join-Path $paquete "*") -Destination $destino -Recurse -Force
  # Lo que sale de un .zip descargado lleva la marca de Internet y Revit 2024
  # (.NET Framework) se niega a cargar un DLL marcado.
  Get-ChildItem $destino -Recurse -File | Unblock-File
  $destinos += $destino
  Ok "Revit ${a}: complemento, agente, motor, conocimiento y métodos del estudio en $destino"

  # Una instalación antigua para todos los usuarios choca con esta.
  $vieja = "C:\ProgramData\Autodesk\Revit\Addins\$a\DJPMCP.addin"
  if (Test-Path $vieja) {
    Aviso "Hay una instalación antigua en C:\ProgramData\Autodesk\Revit\Addins\$a (DJPMCP.addin y DJPMCP.Plugin.dll). Revit la marca como duplicada: bórrala con permisos de administrador."
  }
}

# ---------------------------------------------------------------- Python
Write-Host "`nPython y el motor`n" -ForegroundColor Cyan

$py = Buscar-Python
if (-not $py -and (Con-Winget "Python.Python.3.12" "Python 3.12" "/quiet InstallAllUsers=0 PrependPath=1 Include_launcher=0")) {
  $py = Buscar-Python
}
if ($py) {
  Ok "Python: $py"
  # Láminas de presentación (PIL, numpy) y presupuesto en PDF y Excel (reportlab, openpyxl).
  if (-not $SinDescargas) {
    & $py -m pip install --user --quiet --disable-pip-version-check pillow numpy reportlab openpyxl 2>$null | Out-Null
  }
  $faltan = & $py -c "import importlib.util as u; print(' '.join(m for m in ('PIL', 'numpy', 'reportlab', 'openpyxl') if not u.find_spec(m)))" 2>$null
  if ("$faltan".Trim()) { Aviso "Faltan librerías del motor: $faltan. Sin ellas no salen las láminas de presentación ni el presupuesto en PDF/Excel." }
  else { Ok "Librerías del motor (PIL, numpy, reportlab, openpyxl)" }

  # Los servidores que conectan la IA con Revit viajan en agente\mcp; sus
  # dependencias se instalan aquí (unos 30 s) para que el primer chat no espere.
  foreach ($d in $destinos) {
    $mcp = Join-Path $d "agente\mcp"
    if (-not (Test-Path (Join-Path $mcp "requisitos.txt"))) { continue }
    if (-not (Test-Path (Join-Path $mcp "_libs\mcp")) -and -not $SinDescargas) {
      & $py -m pip install --quiet --disable-pip-version-check --target (Join-Path $mcp "_libs") -r (Join-Path $mcp "requisitos.txt") 2>$null | Out-Null
    }
    if (Test-Path (Join-Path $mcp "_libs\mcp")) { Ok "Servidores de Revit listos en $mcp" }
    else { Aviso "Faltan las dependencias de los servidores de Revit en $mcp; el agente las instala en el primer chat." }
  }
} else {
  Falta "Falta Python 3.11 o superior para Windows (python.org o winget install Python.Python.3.12). El chat lo necesita para arrancar el agente."
}

# ---------------------------------------------------------------- pyRevit y sus extensiones
Write-Host "`nConexión del asistente con Revit (pyRevit)`n" -ForegroundColor Cyan

if (-not (Hay-PyRevit)) { Con-Winget "pyRevit.pyRevit" "pyRevit" | Out-Null }
if (Hay-PyRevit) { Ok "pyRevit instalado" }
else { Falta "No encuentro pyRevit (github.com/pyrevitlabs/pyRevit/releases). Sin él el asistente conversa, pero no ve ni modifica el modelo." }

$extensiones = Join-Path $env:APPDATA "pyRevit\Extensions"
foreach ($e in "revit-mcp-python.extension", "RevitMCP.extension") {
  $src = Join-Path $pyrevitOrigen $e
  if (-not (Test-Path $src)) { Aviso "El paquete no trae la extensión $e."; continue }
  $dst = Join-Path $extensiones $e
  New-Item -ItemType Directory -Force -Path $dst | Out-Null
  Copy-Item -Path (Join-Path $src "*") -Destination $dst -Recurse -Force
  Get-ChildItem $dst -Recurse -File | Unblock-File
  Ok "Extensión $e"
}

# Las rutas (Routes) son el canal por el que el asistente habla con Revit, y
# revit-mcp-python viene apagada de fábrica.
$ini = Join-Path $env:APPDATA "pyRevit\pyRevit_config.ini"
New-Item -ItemType Directory -Force -Path (Split-Path $ini) | Out-Null
if ((Test-Path $ini) -and -not (Test-Path "$ini.pascore-bak")) { Copy-Item $ini "$ini.pascore-bak" }
Poner-Ini $ini "routes" "enabled" "true"
Poner-Ini $ini "revit-mcp-python.extension" "disabled" "false"
Poner-Ini $ini "RevitMCP.extension" "disabled" "false"
Ok "Rutas de pyRevit encendidas y extensiones activadas ($ini)"

# ---------------------------------------------------------------- asistentes
Write-Host "`nAsistentes (tu suscripción de ChatGPT o de Claude)`n" -ForegroundColor Cyan

$links = "%LOCALAPPDATA%\Microsoft\WinGet\Links"
$rutasCodex = @("%USERPROFILE%\.codex\bin", "%LOCALAPPDATA%\Programs\codex", "%APPDATA%\npm", "%LOCALAPPDATA%\codex\bin", $links)
$codex = Buscar-Exe @("codex.exe", "codex.cmd") $rutasCodex
if (-not $codex -and (Con-Winget "OpenAI.Codex" "Codex (ChatGPT)")) { $codex = Buscar-Exe @("codex.exe", "codex.cmd") $rutasCodex }
if ($codex) { Ok "Codex (ChatGPT): $codex" }
else { Aviso "Falta Codex. Para trabajar con ChatGPT escribe /instalar codex en el chat." }

$rutasClaude = @("%USERPROFILE%\.local\bin", "%APPDATA%\npm", "%LOCALAPPDATA%\Programs\claude", $links)
$claude = Buscar-Exe @("claude.exe", "claude.cmd") $rutasClaude
if (-not $claude -and (Con-Winget "Anthropic.ClaudeCode" "Claude Code")) { $claude = Buscar-Exe @("claude.exe", "claude.cmd") $rutasClaude }
if ($claude) { Ok "Claude Code: $claude" }
else { Aviso "Falta Claude Code. Para trabajar con Claude escribe /instalar claude en el chat." }

$rutasGit = @("%ProgramFiles%\Git\cmd", "%LOCALAPPDATA%\Programs\Git\cmd")
$git = Buscar-Exe @("git.exe") $rutasGit
if (-not $git -and (Con-Winget "Git.Git" "Git para Windows")) { $git = Buscar-Exe @("git.exe") $rutasGit }
if ($git) { Ok "Git para Windows (Claude Code ejecuta con Git Bash): $git" }
else { Aviso "Falta Git para Windows (git-scm.com): Claude Code lo necesita para trabajar en Windows." }

# ---------------------------------------------------------------- resumen
Write-Host ""
if ($avisos.Count -eq 0) {
  Write-Host "Instalación completa." -ForegroundColor Green
} else {
  Write-Host "Instalación hecha con $($avisos.Count) aviso(s): revísalos arriba." -ForegroundColor Yellow
}
Write-Host @"

Siguiente:
  1. Abre Revit y un proyecto. Revit pregunta si carga el complemento: 'Cargar siempre'.
     (pyRevit también puede preguntar la primera vez.)
  2. Pestaña Pascore > Chat.
  3. Escribe en el chat 'iniciar sesión con ChatGPT' o 'usar Claude' y sigue el navegador.

"@
