@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Registrar protocolo bim
rem --- auto-elevacao para Administrador ---
net session >nul 2>&1
if !errorlevel! NEQ 0 (
    echo Solicitando permissao de administrador...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
set "SELF=BIM_register.bat"
echo(
echo  Registrando o protocolo bim:// para os botoes do site...
set "DIR=%~dp0"
reg add "HKCR\bim" /ve /d "URL:BIM Protocol" /f >nul
reg add "HKCR\bim" /v "URL Protocol" /d "" /f >nul
reg add "HKCR\bim\shell\open\command" /ve /d "\"%DIR%BIM_proto.bat\" \"%%1\"" /f >nul
echo  OK - protocolo registrado.
echo  Agora o botao Executar do site consegue chamar o start/stop.
echo(
pause
exit /b 0
