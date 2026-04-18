#!/usr/bin/env bash
# End-to-end deploy for the DJP-MCP Revit plugin from WSL.
#
# Runs the Windows `dotnet build` via interop, which triggers MSBuild's
# DeployPlugin target. The target copies the freshly-built bundle into
# %APPDATA%\Autodesk\Revit\Addins\<year>\ — user-scope, no admin required.
#
# Revit must be closed beforehand (it locks DJPMCP.Plugin.dll). The script
# aborts with a clear message if the Revit.exe process is running.
#
# Usage:
#   ./install/deploy-plugin.sh            # defaults to Revit 2024
#   ./install/deploy-plugin.sh 2025       # explicit year

set -euo pipefail

YEAR="${1:-2024}"
PROJ_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
WIN_PROJ=$(wslpath -w "$PROJ_DIR")

running=$(powershell.exe -NoProfile -Command "if (Get-Process Revit -ErrorAction SilentlyContinue) { 'yes' } else { 'no' }" | tr -d '\r\n')
if [[ "$running" == "yes" ]]; then
  echo "ERROR: Revit is running — close it (File → Exit) and retry." >&2
  exit 2
fi

echo "→ Building and deploying plugin for Revit $YEAR …"
powershell.exe -NoProfile -Command "pushd '$WIN_PROJ'; dotnet build -c Release -p:RevitVersion=$YEAR -t:Build,PackagePlugin,DeployPlugin -v minimal; popd"

echo "✔ Done. Open Revit $YEAR to pick up the new build."
