@echo off
rem Stops the demo started with start_demo.bat (clean shutdown; ends the process only if it does not stop).
setlocal
cd /d "%~dp0"
call "%~dp0prototype\bin\find_python.bat"
if not defined PY goto :nopython
"%PY%" -m prototype.control stop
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
if not defined MAVRYX_NOPAUSE pause
exit /b 1
:done
endlocal
