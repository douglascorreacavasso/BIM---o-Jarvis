@echo off
setlocal enabledelayedexpansion enableextensions
title BIM - Abrir
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "PORT=8470"
echo(
echo  ============================================
echo   BIM  ::  abrindo o sistema  - 1 clique
echo  ============================================
echo(

set "OLLAMA_APP=%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"

echo [1/4] Auto-start do Ollama no Windows...
rem  Detector: so registra 1x. Depois disso o Ollama sobe sozinho a cada login,
rem  mesmo abrindo o HTML no duplo-clique - sem depender deste .bat.
reg query "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "BIM-Ollama" >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - ja esta no auto-start.
) else (
    if exist "!OLLAMA_APP!" (
        reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Run" /v "BIM-Ollama" /t REG_SZ /d "\"!OLLAMA_APP!\"" /f >nul 2>&1
        if !errorlevel! EQU 0 (
            echo   OK - registrado. A partir de agora o Ollama liga sozinho no login.
        ) else (
            echo   AVISO: nao consegui registrar o auto-start ^(segue funcionando manual^).
        )
    ) else (
        echo   Ollama app nao encontrado - auto-start pulado ^(rode BIM_Setup.bat^).
    )
)

echo(
echo [2/4] Motor de IA - Ollama...
where ollama >nul 2>&1
if !errorlevel! NEQ 0 (
    echo   Ollama nao instalado. Rode BIM_Setup.bat primeiro.
    >> "!LOG!" echo [%date% %time%] BIM_abrir - ollama ausente
    echo(
    pause
    exit /b 1
)
curl -s http://localhost:11434/ >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - Ollama ja rodando.
) else (
    echo   Iniciando Ollama...
    if exist "!OLLAMA_APP!" ( start "" "!OLLAMA_APP!" ) else ( start "BIM-Ollama" /min cmd /c "ollama serve" )
    set /a TRIES=0
    :wait_ollama
    timeout /t 3 /nobreak >nul
    curl -s http://localhost:11434/ >nul 2>&1
    if !errorlevel! EQU 0 goto ollama_ok
    set /a TRIES+=1
    if !TRIES! GEQ 8 (
        echo   AVISO: Ollama nao respondeu ainda - o site abre e voce clica Verificar.
        goto server
    )
    goto wait_ollama
    :ollama_ok
    echo   OK - Ollama no ar.
)

:server
echo(
echo [3/5] Servidor local do site - porta %PORT%...
curl -s http://localhost:%PORT%/ >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - servidor ja rodando.
) else (
    start "BIM-Site" /min powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0BIM_server.ps1" -Port %PORT%
    timeout /t 2 /nobreak >nul
    echo   OK - site servido em http://localhost:%PORT%/
    echo   Com isso microfone, ver tela e chat funcionam de verdade.
)

echo(
echo [4/6] Ponte de arquivos locais - porta 8471...
curl -s http://127.0.0.1:8471/api/ping >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - ponte ja rodando.
) else (
    rem BIM V3 (15/11/2026): o Python do PATH ficou sem numpy e a ponte nao subia; usa o Python do projeto com numpy, fitz, docx e openpyxl
    set "PYEXE=python"
    where python >nul 2>&1 || set "PYEXE=py"
    if exist "C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe" set "PYEXE=C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\.venv\Scripts\python.exe"
    start "BIM-Bridge" /min "!PYEXE!" "%~dp0BIM_bridge.py" --port 8471
    timeout /t 2 /nobreak >nul
    echo   OK - ponte no ar. Agora a BIM LE de verdade a pasta/arquivo que voce apontar.
)

echo(
echo [5/6] Cerebro FINAL - motor v12 (Node) - porta 8479...
curl -s http://127.0.0.1:8479/status >nul 2>&1
if !errorlevel! EQU 0 (
    echo   OK - cerebro ja rodando.
) else (
    rem BIM V3.1 16/11/2026: o cerebro antigo nao sobe mais aqui com 8 GB. A ponte liga ele so quando precisa,
    rem com teto de RAM pela leitura com paginacao do projeto ARCH-NEURAL, ver BIM_bridge.py _v12_paginar.
    echo   OK - o cerebro sobe sozinho quando for usado, com teto de RAM e paginacao.
)

echo(
echo [6/6] Abrindo a BIM...
start "" "http://localhost:%PORT%/conversa_orbital/index.html"
echo(
echo  Pronto. Esta janela pode ficar aberta - ela mantem o servidor.
echo  Tela do BIM (a unica, desde 07/12): http://localhost:%PORT%/conversa_orbital/index.html
echo  Dica: Open WebUI e Docker so sao necessarios pro modo avancado
echo        - rode BIM_v2_start.bat quando quiser eles tambem.
echo(
pause >nul
exit /b 0
