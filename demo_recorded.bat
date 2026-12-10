@echo off
rem MAVRYX demo in RECORDED mode: replays the saved sessions in prototype\recorded\ (no live engine needed).
setlocal
cd /d "%~dp0"
call "%~dp0start_demo.bat" --recorded %*
endlocal
