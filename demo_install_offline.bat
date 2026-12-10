@echo off
rem Installs the demo's Python packages WITHOUT internet, from prototype\wheelhouse\, into .venv-demo.
rem Needs Python 3.12 (64-bit, Windows) already installed on this computer.
rem Add the word tests (demo_install_offline.bat tests) to also install pytest for the prototype tests.
setlocal
cd /d "%~dp0"
call "%~dp0prototype\bin\find_base_python.bat"
if not defined BASEPY goto :nopython
if not exist "%~dp0prototype\wheelhouse\" goto :nowheels
echo Using Python: %BASEPY%
if exist "%~dp0.venv-demo\Scripts\python.exe" goto :install
"%BASEPY%" -m venv "%~dp0.venv-demo"
if errorlevel 1 goto :failed
:install
"%~dp0.venv-demo\Scripts\python.exe" -m pip install --no-index --find-links "%~dp0prototype\wheelhouse" -r "%~dp0prototype\requirements-demo.txt"
if errorlevel 1 goto :failed
if /i not "%~1"=="tests" goto :done
rem Optional: "demo_install_offline.bat tests" also installs pytest, to run the prototype tests in the bundle.
"%~dp0.venv-demo\Scripts\python.exe" -m pip install --no-index --find-links "%~dp0prototype\wheelhouse" -r "%~dp0prototype\requirements-tests.txt"
if errorlevel 1 goto :failed
:done
echo.
echo  Installed. Next: run demo_selfcheck.bat, then start_demo.bat.
if not defined MAVRYX_NOPAUSE pause
exit /b 0
:nopython
echo.
echo  Python 3.12 was not found. Install Python 3.12 for Windows, 64-bit, from the installer on the USB stick
echo  or python.org, tick "Add python.exe to PATH", then run this file again.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
:nowheels
echo.
echo  The folder prototype\wheelhouse is missing, so nothing can be installed offline.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
:failed
echo.
echo  Installation failed. The message above says why. Nothing else was changed on this computer.
if not defined MAVRYX_NOPAUSE pause
exit /b 1
