@echo off
setlocal
cd /d "%~dp0" || goto failed
set "PY=.venv\Scripts\python.exe"
if exist "%PY%" goto check
echo Menyiapkan GestureCam untuk penggunaan pertama...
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
echo Memasang dependensi. Pastikan komputer terhubung ke internet.
"%PY%" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:run
"%PY%" app.py
if errorlevel 1 goto failed
exit /b 0
:missing
echo Instal Python 3.11 64-bit dengan Tcl/Tk dan Python Launcher dari https://www.python.org/downloads/windows/
echo Lalu buka GestureCam.bat lagi.
pause
exit /b 1
:failed
echo GestureCam gagal dibuka. Periksa pesan di atas.
pause
exit /b 1
