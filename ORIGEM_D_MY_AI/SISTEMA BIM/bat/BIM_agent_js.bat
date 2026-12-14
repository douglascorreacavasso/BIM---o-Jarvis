@echo off
title BIM v2 - JS / TS Builder
cd /d "%~dp0"
echo(
echo  Abrindo agente: JS / TS Builder  [qwen2.5-coder:32b]
curl -s http://localhost:11434/ >nul 2>&1
if %errorlevel% NEQ 0 (
    echo  Ollama parado. Rode BIM_v2_start.bat primeiro.
    echo(
    pause
    exit /b 1
)
echo  Pre-carregando qwen2.5-coder:32b ...
ollama run qwen2.5-coder:32b "" >nul 2>&1
start "" "http://localhost:3000"
echo  OK - abra o chat e selecione o modelo qwen2.5-coder:32b.
echo(
pause
exit /b 0
