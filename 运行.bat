@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat"
"%~dp0.venv\Scripts\pythonw.exe" "%~dp0gui.py" 2>nul
if errorlevel 1 "%~dp0.venv\Scripts\python.exe" "%~dp0gui.py"
if errorlevel 1 pause
