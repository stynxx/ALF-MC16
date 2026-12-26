@echo off
rem (2026) VMM - Vintage Micro Music
rem Windows: builds "VMM Disk Studio" and "VMM Editor" in this folder / baut beide in diesem Ordner
setlocal
cd /d "%~dp0"
rem a Python from 3.9 to 3.14; "py -3" alone could be a newer one
set "PY="
for %%P in ("python" "py -3.14" "py -3.13" "py -3.12" "py -3.11" "py -3.10" "py -3.9") do if not defined PY (
  %%~P -c "import sys; sys.exit(not (3, 9) <= sys.version_info[:2] <= (3, 14))" >nul 2>&1 && set "PY=%%~P"
)
if not defined PY goto fehlt
%PY% programm\start.py --bau
set "R=%errorlevel%"
if not defined CI pause
exit /b %R%
:fehlt
echo FEHLER / ERROR: Kein passendes Python gefunden, 3.9 bis 3.14.
echo No suitable Python found, 3.9 to 3.14.  https://www.python.org/downloads/windows/
pause
exit /b 1
