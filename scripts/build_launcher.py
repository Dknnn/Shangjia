"""生成不含中文的 bat（避免 CMD 编码问题），界面中文在 gui.py。"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# 仅 ASCII + CRLF，CMD 在中文 Windows 下可稳定执行
FILES = {
    "运行.bat": r"""@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat"
"%~dp0.venv\Scripts\pythonw.exe" "%~dp0gui.py" 2>nul
if errorlevel 1 "%~dp0.venv\Scripts\python.exe" "%~dp0gui.py"
if errorlevel 1 pause
""",
    "启动网页.bat": r"""@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" call "%~dp0setup.bat"
start "" http://127.0.0.1:5050
"%~dp0.venv\Scripts\python.exe" "%~dp0webui.py"
pause
""",
    "setup.bat": r"""@echo off
cd /d "%~dp0"
python -m venv .venv
"%~dp0.venv\Scripts\python.exe" -m pip install -r requirements.txt -q
if not exist .env copy /Y .env.example .env >nul
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\create_template.py"
"%~dp0.venv\Scripts\python.exe" "%~dp0scripts\notify_setup_done.py"
""",
    "运行.vbs": (
        'Set fso = CreateObject("Scripting.FileSystemObject")\r\n'
        'Set shell = CreateObject("WScript.Shell")\r\n'
        'dir = fso.GetParentFolderName(WScript.ScriptFullName)\r\n'
        'shell.CurrentDirectory = dir\r\n'
        'py = dir & "\\.venv\\Scripts\\pythonw.exe"\r\n'
        'gui = dir & "\\gui.py"\r\n'
        'If Not fso.FileExists(py) Then\r\n'
        '    shell.Run "cmd /c """ & dir & "\\setup.bat""", 1, True\r\n'
        'End If\r\n'
        'shell.Run """" & py & """ """ & gui & """", 1, False\r\n'
    ),
}


def main() -> None:
    for name, content in FILES.items():
        path = ROOT / name
        if name.endswith(".vbs"):
            path.write_bytes(content.encode("ascii"))
        else:
            path.write_bytes(content.replace("\n", "\r\n").encode("ascii"))
        print("wrote", path.name)


if __name__ == "__main__":
    main()
