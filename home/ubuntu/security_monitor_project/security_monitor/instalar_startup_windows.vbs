Set WshShell = CreateObject("WScript.Shell")
Set FSO = CreateObject("Scripting.FileSystemObject")

scriptPath = FSO.GetParentFolderName(WScript.ScriptFullName) & "\monitor.py"
pythonPath = "C:\Users\lenovo\AppData\Local\Programs\Python\Python314\python.exe"

' Verifica se python.exe existe, senao usa do PATH
If Not FSO.FileExists(pythonPath) Then
    pythonPath = "python.exe"
End If

' Cria atalho na pasta de inicializacao
startupFolder = WshShell.SpecialFolders("Startup")
Set oLink = WshShell.CreateShortcut(startupFolder & "\MonitorSeguranca.lnk")
oLink.TargetPath = pythonPath
oLink.Arguments = """" & scriptPath & """"
oLink.WorkingDirectory = FSO.GetParentFolderName(WScript.ScriptFullName)
oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,44"
oLink.Description = "Monitor de Seguranca - Vigilancia de Acesso"
oLink.WindowStyle = 7  ' Minimizado
oLink.Save

MsgBox "Monitor de Seguranca configurado para iniciar automaticamente!" & vbCrLf & vbCrLf & _
       "O monitor vai rodar toda vez que voce ligar o PC." & vbCrLf & _
       "Para remover: delete o atalho em:" & vbCrLf & startupFolder, vbInformation, "Sucesso"
