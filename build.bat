@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe python -m venv .venv
call .venv\Scripts\activate.bat || exit /b 1
python -m pip install -r requirements.txt || exit /b 1
call npm.cmd install --prefix .tools --ignore-scripts --no-audit --no-fund @ffprobe-installer/win32-x64@5.1.0 playwright-core@1.66.1 || exit /b 1
python -m pytest -q || exit /b 1
python -m PyInstaller --noconfirm --windowed --onedir --distpath dist/1.2.1 --name PhoneBridge --icon assets/logo/PhoneBridge.ico --add-data "web;web" --add-binary ".tools/node_modules/@ffprobe-installer/win32-x64/ffprobe.exe;." --collect-all imageio_ffmpeg --collect-all pillow_heif --collect-submodules uvicorn --hidden-import websockets.server --exclude-module PySide6.QtWebEngineWidgets --exclude-module PySide6.QtWebEngineCore main.py || exit /b 1
start /wait "" "dist\1.2.1\PhoneBridge\PhoneBridge.exe" --smoke
if errorlevel 1 exit /b 1
python release.py
exit /b %errorlevel%
