@echo off
setlocal
cd /d "%~dp0" || goto failed
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
echo Setting up GestureCam for the first time...
py -3.11 -c "import tkinter,struct,sys;sys.exit(struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto fallback
py -3.11 -m venv .venv
if errorlevel 1 goto failed
goto install
:fallback
python -c "import tkinter,struct,sys;sys.exit(sys.version_info[:2] not in [(3,11),(3,12)] or struct.calcsize('P')!=8)" >nul 2>&1
if errorlevel 1 goto missing
python -m venv .venv
if errorlevel 1 goto failed
goto install
:check
"%PY%" -c "import tkinter,cv2,numpy,mediapipe as mp,pyvirtualcam;from PIL import ImageTk;assert hasattr(mp,'solutions')" >nul 2>&1
if not errorlevel 1 goto run
:install
echo Installing dependencies. Keep your internet connection active.
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:run
"%PY%" app.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Install 64-bit Python 3.11 with Tcl/Tk and Python Launcher from https://www.python.org/downloads/windows/
echo Then open GestureCam.bat again.
pause
exit /b 1
:failed
echo Could not start GestureCam. Check the messages above.
pause
exit /b 1
