@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Start
rem --- auto-elevacao para Administrador ---
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "SELF=BIM_v2_start.bat"
echo(
echo  ============================================
echo   BIM v2  ::  subindo o sistema ...
echo  ============================================
echo(

set "STEP=checar Ollama instalado"
where ollama >nul 2>&1
if !errorlevel! NEQ 0 ( set "MSG=Ollama nao encontrado. Rode BIM_Setup.bat" & goto fail )
set "STEP=checar Docker instalado"
where docker >nul 2>&1
if !errorlevel! NEQ 0 ( set "MSG=Docker nao encontrado. Rode BIM_Setup.bat" & goto fail )

echo [1/4] Verificando Ollama...
curl -s http://localhost:11434/ >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - Ollama ja rodando.
) else (
    echo   Iniciando Ollama...
    start "BIM-Ollama" /min cmd /c "ollama serve"
    set /a TRIES=0
    :wait_ollama
    timeout /t 5 /nobreak >nul
    curl -s http://localhost:11434/ >nul 2>&1
    if !errorlevel! EQU 0 goto ollama_ok
    set /a TRIES+=1
    if !TRIES! GEQ 6 ( set "STEP=iniciar Ollama" & set "MSG=Ollama nao respondeu em 30s" & goto fail )
    echo   Aguardando Ollama... tentativa !TRIES! de 6
    goto wait_ollama
    :ollama_ok
    echo   OK - Ollama iniciado.
)

echo(
echo [2/4] Verificando modelo minimo...
ollama list 2>nul | findstr "llama3.1:8b" >nul 2>&1
if !errorlevel! NEQ 0 (
    echo   Baixando llama3.1:8b ...
    ollama pull llama3.1:8b
    if !errorlevel! NEQ 0 ( set "STEP=baixar llama3.1:8b" & set "MSG=Falha no pull do modelo minimo" & goto fail )
) else ( echo   OK - llama3.1:8b disponivel. )

echo(
echo [3/4] Verificando Docker...
docker info >nul 2>&1
if !errorlevel! NEQ 0 (
    echo   Iniciando Docker Desktop...
    start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe" >nul 2>&1
    set /a TRIES=0
    :wait_docker
    timeout /t 5 /nobreak >nul
    docker info >nul 2>&1
    if !errorlevel! EQU 0 goto docker_ok
    set /a TRIES+=1
    if !TRIES! GEQ 12 ( set "STEP=iniciar Docker" & set "MSG=Docker nao subiu - abra o Docker Desktop manualmente" & goto fail )
    echo   Aguardando Docker... tentativa !TRIES! de 12
    goto wait_docker
    :docker_ok
    echo   OK - Docker iniciado.
) else ( echo   OK - Docker ja rodando. )

echo(
echo [4/4] Iniciando Open WebUI...
docker ps 2>nul | findstr "open-webui" >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - Open WebUI ja rodando.
) else (
    echo   Tentativa 1 de 2: GPU CUDA ...
    docker run -d --rm --name open-webui --gpus all --add-host=host.docker.internal:host-gateway -e OLLAMA_BASE_URL=http://host.docker.internal:11434 -v open-webui:/app/backend/data -p 3000:8080 ghcr.io/open-webui/open-webui:cuda
    if !errorlevel! NEQ 0 (
        echo   GPU falhou. Tentativa 2 de 2: modo CPU ...
        docker run -d --rm --name open-webui --add-host=host.docker.internal:host-gateway -e OLLAMA_BASE_URL=http://host.docker.internal:11434 -v open-webui:/app/backend/data -p 3000:8080 ghcr.io/open-webui/open-webui:main
        if !errorlevel! NEQ 0 ( set "STEP=iniciar Open WebUI" & set "MSG=Docker run falhou em GPU e CPU - veja se a porta 3000 esta livre" & goto fail )
    )
    echo   Aguardando Open WebUI...
    timeout /t 8 /nobreak >nul
    echo   OK - Open WebUI no ar.
)

echo(
echo  ============================================
echo   BIM v2 ONLINE  -  http://localhost:3000
echo  ============================================
echo(
start "" "http://localhost:3000"
echo  Dica: abra o BIM Console e clique em Verificar.
echo(
pause
exit /b 0

:fail
echo(
echo  [ERRO] Falhou em: !STEP!
echo         !MSG!
>> "!LOG!" echo ------------------------------------------------------------
>> "!LOG!" echo [%date% %time%] !SELF!
>> "!LOG!" echo   Etapa : !STEP!
>> "!LOG!" echo   Erro  : !MSG!
>> "!LOG!" echo   Code  : !errorlevel!
echo  Relatorio salvo em: !LOG!
echo  Dica: rode BIM_Setup.bat como Administrador primeiro.
echo(
pause
exit /b 1
