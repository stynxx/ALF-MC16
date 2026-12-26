@echo off
rem (2026) VMM - Vintage Micro Music
rem Windows: builds "VMM Disk Studio" in this folder / baut "VMM Disk Studio" in diesem Ordner
setlocal
cd /d "%~dp0"
set "PY=py -3"
%PY% -c "" >nul 2>&1 || set "PY=python"
%PY% -c "" >nul 2>&1 || goto fehlt
%PY% programm\start.py --bau
set "R=%errorlevel%"
if not defined CI pause
exit /b %R%
:fehlt
echo FEHLER / ERROR: Python fehlt / is missing.  https://www.python.org/downloads/windows/
pause
exit /b 1
