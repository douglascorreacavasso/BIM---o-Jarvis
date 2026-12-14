@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Setup
rem --- auto-elevacao para Administrador ---
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "SELF=BIM_Setup.bat"
echo(
echo  ============================================
echo   BIM v2  ::  Setup e Pre-Requisitos
echo   Windows 10 / 11
echo  ============================================
echo(

echo [1/6] Winget...
where winget >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - Winget presente. ) else ( echo   AVISO: instale o Winget: https://aka.ms/getwinget )

echo(
echo [2/6] PowerShell 7...
where pwsh >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - ja instalado. ) else (
    winget install --id Microsoft.PowerShell --source winget --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! NEQ 0 ( echo   AVISO: instale manual: https://github.com/PowerShell/PowerShell )
)

echo(
echo [3/6] Ollama...
where ollama >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - ja instalado. ) else (
    winget install --id Ollama.Ollama --source winget --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! NEQ 0 ( echo   AVISO: instale manual: https://ollama.com/download )
)

echo(
echo [4/6] Docker Desktop...
where docker >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - ja instalado. ) else (
    winget install --id Docker.DockerDesktop --source winget --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! NEQ 0 ( echo   AVISO: instale manual: https://www.docker.com/products/docker-desktop )
)

echo(
echo [5/6] Node.js LTS...
where node >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - ja instalado. ) else (
    winget install --id OpenJS.NodeJS.LTS --source winget --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! NEQ 0 ( echo   AVISO: instale manual: https://nodejs.org )
)

echo(
echo [6/6] Git...
where git >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - ja instalado. ) else (
    winget install --id Git.Git --source winget --silent --accept-package-agreements --accept-source-agreements
    if !errorlevel! NEQ 0 ( echo   AVISO: instale manual: https://git-scm.com )
)

echo(
echo  ============================================
echo   SETUP CONCLUIDO
echo  ============================================
echo   1. REINICIE o computador
echo   2. Abra o Docker Desktop uma vez
echo   3. Rode BIM_v2_start.bat
echo(
pause
exit /b 0
