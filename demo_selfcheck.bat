@echo off
rem Quick pass/fail check of this computer for the MAVRYX demo (about 1 to 2 minutes).
rem Writes a one-page summary to prototype\logs\selfcheck_<date>_<time>.md; send that file.
setlocal
cd /d "%~dp0"
call "%~dp0prototype\bin\find_python.bat"
if not defined PY goto :nopython
"%PY%" -m prototype.selfcheck %*
set "RC=%errorlevel%"
if not defined MAVRYX_NOPAUSE pause
exit /b %RC%
:nopython
echo.
echo  MAVRYX could not find Python 3 on this computer.
echo  Install Python 3.12 for Windows, 64-bit, then run demo_install_offline.bat.
echo  See prototype\RUNBOOK_demo.md for details.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
