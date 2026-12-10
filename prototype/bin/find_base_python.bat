@echo off
rem Sets BASEPY to an installed Python 3.12 (not a virtual environment), for demo_install_offline.bat.
set "BASEPY="
for /f "delims=" %%i in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "BASEPY=%%i"
if defined BASEPY goto :eof
for /f "delims=" %%i in ('python -c "import sys; print(sys.executable if sys.version_info[:2] == (3, 12) else '')" 2^>nul') do set "BASEPY=%%i"
goto :eof
