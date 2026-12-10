@echo off
rem Stops the running demo (if any) and starts it again. Arguments are passed to start_demo.bat.
setlocal
cd /d "%~dp0"
set "MAVRYX_NOPAUSE_SAVED=%MAVRYX_NOPAUSE%"
set "MAVRYX_NOPAUSE=1"
call "%~dp0demo_stop.bat"
set "MAVRYX_NOPAUSE=%MAVRYX_NOPAUSE_SAVED%"
call "%~dp0start_demo.bat" %*
endlocal
