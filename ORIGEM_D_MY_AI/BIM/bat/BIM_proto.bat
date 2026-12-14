@echo off
setlocal
cd /d "%~dp0"
set "ARG=%~1"
echo %ARG% | findstr /i "stop" >nul && ( call "%~dp0BIM_v2_stop.bat" & exit /b )
echo %ARG% | findstr /i "pull" >nul && ( call "%~dp0BIM_pull_models.bat" & exit /b )
echo %ARG% | findstr /i "train" >nul && ( call "%~dp0BIM_train.bat" & exit /b )
echo %ARG% | findstr /i "abrir" >nul && ( call "%~dp0BIM_abrir.bat" & exit /b )
call "%~dp0BIM_v2_start.bat"
exit /b
