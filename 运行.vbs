Set fso = CreateObject("Scripting.FileSystemObject")
Set shell = CreateObject("WScript.Shell")
dir = fso.GetParentFolderName(WScript.ScriptFullName)
shell.CurrentDirectory = dir
py = dir & "\.venv\Scripts\pythonw.exe"
gui = dir & "\gui.py"
If Not fso.FileExists(py) Then
    shell.Run "cmd /c """ & dir & "\setup.bat""", 1, True
End If
shell.Run """" & py & """ """ & gui & """", 1, False
