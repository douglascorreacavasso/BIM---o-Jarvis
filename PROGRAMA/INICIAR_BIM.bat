@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (
  py -3 "app\bim_programa.py"
) else (
  python "app\bim_programa.py"
)
if not %errorlevel%==0 (
  echo.
  echo O BIM nao conseguiu iniciar. Confirme a instalacao do Python e consulte LEIA_PRIMEIRO.md.
  pause
)
endlocal
