@echo off
title Configurando Ambiente Gráfico (Tkinter)...
color 0A
cls
echo [BIM v2] Verificando e instalando dependências gráficas nativas...

:: Tenta instalar via apt-get (Debian/Ubuntu/WSL)
echo Tentando instalar suporte gráfico via APT...
sudo apt-get update && sudo apt-get install -y python3-tk

:: Se você estiver usando uma versão específica como Python 3.14 compilada manualmente, use:
:: sudo apt-get install -y python3.14-tk

echo.
echo [BIM v2] Executando seu aplicativo...
python ola_mundo.py
pause