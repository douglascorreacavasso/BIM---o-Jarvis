@echo off
chcp 65001 >nul
title BIM - o Jarvis
cd /d "%~dp0PROGRAMA"
call "INICIAR_BIM.bat" %*
