@echo off
rem (2026) VMM - Vintage Micro Music
rem Windows: starts the program without building an app / startet das Programm, ohne eine App zu bauen
setlocal
cd /d "%~dp0"
set "PY=py -3"
%PY% -c "" >nul 2>&1 || set "PY=python"
%PY% -c "" >nul 2>&1 || goto fehlt
%PY% programm\start.py %*
if errorlevel 1 pause
exit /b %errorlevel%
:fehlt
echo FEHLER / ERROR: Python fehlt / is missing.  https://www.python.org/downloads/windows/
pause
exit /b 1
