# DJP-MCP-Revit — Windows prep
#
# Hace tres cosas:
#   1. Genera DJP_REVIT_WS_TOKEN aleatorio (o reutiliza el existente).
#   2. Setea DJP_REVIT_WS_URL y DJP_REVIT_WS_TOKEN como envs user-level.
#   3. Abre el puerto TCP 17820 en el firewall (pide UAC una sola vez).
#
# Idempotente: correrlo dos veces no invalida el token existente ni duplica la regla.
# Ejecutar: click derecho sobre windows-prep.bat -> "Ejecutar" (el .bat llama a este .ps1).

$ErrorActionPreference = 'Stop'

$port     = 17820
$urlEnv   = 'DJP_REVIT_WS_URL'
$tokenEnv = 'DJP_REVIT_WS_TOKEN'
$ruleName = 'DJP MCP'

Write-Host "=== DJP-MCP-Revit - Windows prep ==="
Write-Host ""

# --- 1. Token ---------------------------------------------------------------
$existing = [Environment]::GetEnvironmentVariable($tokenEnv, 'User')
$placeholder = 'change-me-before-installing-plugin'
if ([string]::IsNullOrWhiteSpace($existing) -or $existing -eq $placeholder) {
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    $bytes = New-Object byte[] 32
    $rng.GetBytes($bytes)
    $token = [Convert]::ToBase64String($bytes).TrimEnd('=')
    [Environment]::SetEnvironmentVariable($tokenEnv, $token, 'User')
    Write-Host "[OK] Token generado y guardado en $tokenEnv (user env)."
} else {
    $token = $existing
    Write-Host "[..] Token ya existia en $tokenEnv, reutilizando."
}

# --- 2. URL ----------------------------------------------------------------
$url = "ws://0.0.0.0:$port"
[Environment]::SetEnvironmentVariable($urlEnv, $url, 'User')
Write-Host "[OK] $urlEnv = $url"

# --- 3. Firewall (requiere admin) ------------------------------------------
$existingRule = Get-NetFirewallRule -DisplayName $ruleName -ErrorAction SilentlyContinue
if ($null -ne $existingRule) {
    Write-Host "[..] Regla de firewall '$ruleName' ya existe, saltando."
} else {
    $isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltinRole]::Administrator)
    if ($isAdmin) {
        New-NetFirewallRule -DisplayName $ruleName -Direction Inbound -LocalPort $port -Protocol TCP -Action Allow | Out-Null
        Write-Host "[OK] Regla de firewall '$ruleName' creada (puerto $port TCP)."
    } else {
        Write-Host "[!!] Abriendo firewall requiere admin. Vas a ver un prompt UAC."
        $cmd = "New-NetFirewallRule -DisplayName '$ruleName' -Direction Inbound -LocalPort $port -Protocol TCP -Action Allow | Out-Null"
        Start-Process powershell -Verb RunAs -ArgumentList "-NoProfile","-Command",$cmd -Wait
        Write-Host "[OK] Regla de firewall '$ruleName' creada."
    }
}

# --- 4. Respaldo del token en archivo ---------------------------------------
$infoDir  = Join-Path $env:LOCALAPPDATA 'DJPMCP'
New-Item -ItemType Directory -Force -Path $infoDir | Out-Null
$infoPath = Join-Path $infoDir 'install-info.txt'
@"
DJP-MCP-Revit install info - generado $(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')

$urlEnv   = $url
$tokenEnv = $token
"@ | Set-Content -Path $infoPath -Encoding utf8
Write-Host "[OK] Respaldo en $infoPath"

# --- 5. Detectar IP LAN (preferir RFC1918 privadas; ignorar VPN/tunnel) -----
$lanIp = (Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
    Where-Object {
        $_.PrefixOrigin -eq 'Dhcp' -or $_.PrefixOrigin -eq 'Manual'
    } |
    Where-Object {
        $_.IPAddress -match '^(10\.|192\.168\.|172\.(1[6-9]|2[0-9]|3[01])\.)'
    } |
    Select-Object -First 1).IPAddress

if (-not $lanIp) { $lanIp = '<IP-LAN-de-esta-PC>' }

Write-Host ""
Write-Host "========================================================"
Write-Host " Pega esto en el cliente Linux/WSL"
Write-Host " (archivo: orchestrator/.env.local - no commitear):"
Write-Host ""
Write-Host "   DJP_REVIT_WS_URL=ws://${lanIp}:$port"
Write-Host "   DJP_REVIT_WS_TOKEN=$token"
Write-Host "========================================================"
Write-Host ""
Write-Host "Cierra y reabre cualquier terminal para que los envs se apliquen."
Write-Host "Prep OK. Cuando tengas el .dll listo (Fase G) lo copias a:"
Write-Host "   %ProgramData%\Autodesk\Revit\Addins\2024\"
Write-Host ""
