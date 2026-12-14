@echo off
title BIM v2 - Python Coder
cd /d "%~dp0"
echo(
echo  Abrindo agente: Python Coder  [codellama:34b]
curl -s http://localhost:11434/ >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  Ollama parado. Rode BIM_v2_start.bat primeiro.
    echo(
    pause
    exit /b 1
)
echo  Pre-carregando codellama:34b ...
ollama run codellama:34b "" >nul 2>&1
start "" "http://localhost:3000"
echo  OK - abra o chat e selecione o modelo codellama:34b.
echo(
pause
exit /b 0
