@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Stop
rem --- auto-elevacao para Administrador ---
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "SELF=BIM_v2_stop.bat"
echo(
echo  ============================================
echo   BIM v2  ::  desligando ...
echo  ============================================
echo(
echo [1/2] Parando Open WebUI...
docker stop open-webui >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - Open WebUI parado. ) else ( echo   Open WebUI nao estava rodando. )
echo(
echo [2/2] Parando Ollama...
taskkill /IM ollama.exe /F >nul 2>&1
if !errorlevel! EQU 0 ( echo   OK - Ollama parado. ) else ( echo   Ollama nao estava rodando. )
echo(
echo  BIM v2 desligado.
timeout /t 3 /nobreak >nul
exit /b 0
