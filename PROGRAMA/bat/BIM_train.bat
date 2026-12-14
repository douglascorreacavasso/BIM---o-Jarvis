@echo off
setlocal enabledelayedexpansion enableextensions
title BIM v2 - Treino (Self-Trainer)
net session >nul 2>&1
if !errorlevel! NEQ 0 ( powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs" & exit /b )
cd /d "%~dp0"
set "LOG=%~dp0BIM_error_report.txt"
echo(
echo  ============================================
echo   BIM v2  ::  Treino semanal (QLoRA)
echo  ============================================
echo(
echo  Melhor rodar sex/sab/dom (PC livre). Hoje: %date%
echo(
where python >nul 2>&1
if !errorlevel! NEQ 0 ( echo  Python nao encontrado. Rode BIM_Setup.bat. & echo( & pause & exit /b 1 )
set "TR=%~dp0..\agentes\self-trainer\self_trainer.py"
set "CUR=%~dp0..\agentes\curador-treino"
echo  [1/2] Curadoria dos dados (pre-treino)...
echo        (limpa duplicados, valida rotulos, separa held-out)
echo  [2/2] Disparando Self-Trainer...
if exist "%TR%" (
    python "%TR%"
    if !errorlevel! NEQ 0 ( >> "!LOG!" echo [%date% %time%] treino falhou & echo  Falha no treino. Relatorio: !LOG! )
) else (
    echo  Script do Self-Trainer nao encontrado em %TR%
    echo  (confira a pasta agentes\self-trainer)
)
echo(
echo  Treino concluido/registrado. Avalie antes de promover a versao nova.
echo(
pause
exit /b 0
