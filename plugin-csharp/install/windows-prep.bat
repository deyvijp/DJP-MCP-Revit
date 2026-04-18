@echo off
REM DJP-MCP-Revit - Windows prep launcher
REM Doble-click para correr. El .ps1 pide UAC una sola vez para el firewall.

powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0windows-prep.ps1"
echo.
pause
