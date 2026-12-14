@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Pull Modelos
rem --- auto-elevacao para Administrador ---
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "SELF=BIM_pull_models.bat"
echo(
echo  ============================================
echo   BIM v2  ::  Download de Modelos  - 30+ GB
echo  ============================================
echo(
curl -s http://localhost:11434/ >nul 2>&1
if !errorlevel! NEQ 0 (
    echo  Ollama parado. Iniciando...
    start "BIM-Ollama" /min cmd /c "ollama serve"
    timeout /t 8 /nobreak >nul
    curl -s http://localhost:11434/ >nul 2>&1
    if !errorlevel! NEQ 0 (
        >> "!LOG!" echo [%date% %time%] BIM_pull_models.bat - Ollama offline
        echo  ERRO: inicie o Ollama primeiro. Relatorio em !LOG!
        echo(
        pause
        exit /b 1
    )
)
echo  Modelos ja existentes sao ignorados automaticamente.
set "FAILED="
call :pull llama3.1:8b        "Echo - rapido - 5 GB"
call :pull llama3.1:70b       "Orion - principal - 40 GB"
call :pull codellama:34b      "Python Coder - 20 GB"
call :pull qwen2.5-coder:32b  "JS Builder e Game Forge - 20 GB"
echo(
if defined FAILED (
    echo  ============================================
    echo   Concluido COM FALHAS:!FAILED!
    echo   Veja o relatorio: !LOG!
    echo  ============================================
) else (
    echo  ============================================
    echo   Tudo baixado. Use: ollama list
    echo  ============================================
)
echo(
pause
exit /b 0

:pull
echo(
echo  -^> %~2
ollama pull %~1
if !errorlevel! NEQ 0 (
    set "FAILED=!FAILED! %~1"
    >> "!LOG!" echo [%date% %time%] pull falhou: %~1
    echo     FALHOU: %~1  - continuando os demais
)
goto :eof
