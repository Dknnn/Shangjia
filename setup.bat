@echo off
cd /d "%~dp0"
python -m venv .venv
"%~dp0.venv\Scripts\python.exe" -m pip install -r requirements.txt -q
if not exist .env copy /Y .env.example .env >nul
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\create_template.py"
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\notify_setup_done.py"
