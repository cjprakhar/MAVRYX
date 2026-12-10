@echo off
rem MAVRYX demo: one-command start. Checks Python and packages, picks a free port, starts the server,
rem waits until it answers and opens the page. Extra arguments are passed on, for example:
rem   start_demo.bat --port 8766      start_demo.bat --recorded      start_demo.bat --present
setlocal
cd /d "%~dp0"
call "%~dp0prototype\bin\find_python.bat"
if not defined PY goto :nopython
"%PY%" -m prototype.launch %*
if errorlevel 1 goto :failed
goto :done
:nopython
echo.
echo  MAVRYX could not find Python 3 on this computer.
echo  Install Python 3.12 for Windows, 64-bit, then run demo_install_offline.bat.
echo  See prototype\RUNBOOK_demo.md for details.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
:failed
echo.
echo  The demo did not start. The message above says why.
echo  To show the saved sessions instead, run demo_recorded.bat.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
:done
endlocal
