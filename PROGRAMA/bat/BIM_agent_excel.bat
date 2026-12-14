@echo off
title BIM v2 - Excel Analyst
cd /d "%~dp0"
echo(
echo  Abrindo agente: Excel Analyst  [llama3.1:70b]
curl -s http://localhost:11434/ >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  Ollama parado. Rode BIM_v2_start.bat primeiro.
    echo(
    pause
    exit /b 1
)
echo  Pre-carregando llama3.1:70b ...
ollama run llama3.1:70b "" >nul 2>&1
start "" "http://localhost:3000"
echo  OK - abra o chat e selecione o modelo llama3.1:70b.
echo(
pause
exit /b 0
