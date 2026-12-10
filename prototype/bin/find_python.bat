@echo off
rem Sets PY to a usable Python 3 interpreter, in this order:
rem   1. the project environment  .venv-ortools  (development machine)
rem   2. the bundle environment   .venv-demo     (made by demo_install_offline.bat)
rem   3. Python 3.12 through the "py" launcher
rem   4. "python" on PATH (the Microsoft Store placeholder is ignored: it prints nothing)
rem Leaves PY undefined when none works. Call it as: call "%~dp0prototype\bin\find_python.bat"
set "PY="
set "MX_ROOT=%~dp0..\.."
if exist "%MX_ROOT%\.venv-ortools\Scripts\python.exe" (
  set "PY=%MX_ROOT%\.venv-ortools\Scripts\python.exe"
  goto :check
)
if exist "%MX_ROOT%\.venv-demo\Scripts\python.exe" (
  set "PY=%MX_ROOT%\.venv-demo\Scripts\python.exe"
  goto :check
)
for /f "delims=" %%i in ('py -3.12 -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if defined PY goto :check
for /f "delims=" %%i in ('python -c "import sys; print(sys.executable)" 2^>nul') do set "PY=%%i"
if defined PY goto :check
goto :eof
:check
"%PY%" -c "import sys; sys.exit(0 if sys.version_info[0] == 3 else 1)" >nul 2>nul
if errorlevel 1 set "PY="
goto :eof
