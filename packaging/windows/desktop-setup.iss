#define AppVersion "0.1.18"

[Setup]
AppId=KI-Sprachzentrale-Desktop
AppName=KI-Sprachzentrale
AppVersion={#AppVersion}
DefaultDirName={localappdata}\Programs\KI-Sprachzentrale-Desktop
DefaultGroupName=KI-Sprachzentrale Desktop
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
LicenseFile=..\..\TESTLIZENZ.txt
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\..\dist\setup
OutputBaseFilename=KI-Sprachzentrale-Setup-{#AppVersion}
Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no
UninstallDisplayIcon={app}\KI-Sprachzentrale-Desktop.exe

[Tasks]
Name: "desktopicon"; Description: "Desktop-Verknüpfung erstellen"

[InstallDelete]
Type: files; Name: "{app}\_internal\PySide6\plugins\imageformats\qpdf.dll"
Type: files; Name: "{app}\_internal\PySide6\plugins\platforminputcontexts\qtvirtualkeyboardplugin.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6Pdf.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6VirtualKeyboard.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6Qml.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6QmlMeta.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6QmlModels.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6QmlWorkerScript.dll"
Type: files; Name: "{app}\_internal\PySide6\Qt6Quick.dll"

[Files]
Source: "..\..\dist\release\KI-Sprachzentrale-Desktop\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{userprograms}\KI-Sprachzentrale"; Filename: "{app}\KI-Sprachzentrale-Desktop.exe"
Name: "{userprograms}\KI-Sprachzentrale Startanleitung"; Filename: "{app}\Startanleitung.html"
Name: "{userprograms}\KI-Sprachzentrale Profilkopie"; Filename: "{app}\KI-Sprachzentrale-Profilkopie.exe"
Name: "{userdesktop}\KI-Sprachzentrale"; Filename: "{app}\KI-Sprachzentrale-Desktop.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Startanleitung.html"; Description: "Startanleitung öffnen"; Flags: postinstall shellexec skipifsilent unchecked
