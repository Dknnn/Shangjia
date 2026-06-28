@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat"
start "" http://127.0.0.1:5050
"%~dp0.venv\Scripts\python.exe" "%~dp0webui.py"
pause
