#ifndef MyVer
#define MyVer "0"
#endif
; Inno Setup script. Built by the GitHub workflow. Installs for the current user only (no admin rights needed).
[Setup]
AppId={{B7C2D5A0-6E4F-4C1B-9A33-5E0D1F7A2C48}
AppName=Production Studio
AppVersion={#MyVer}
AppVerName=Production Studio V{#MyVer}
AppPublisher=Eiger Visuals
DefaultDirName={localappdata}\Programs\ProductionStudio
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=dist
OutputBaseFilename=ProductionStudio-Setup
SetupIconFile=icon.ico
UninstallDisplayIcon={app}\ProductionStudio.exe
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"

[Files]
Source: "dist\ProductionStudio.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\Production Studio"; Filename: "{app}\ProductionStudio.exe"; Comment: "Production Studio V{#MyVer}"
Name: "{autodesktop}\Production Studio"; Filename: "{app}\ProductionStudio.exe"; Comment: "Production Studio V{#MyVer}"; Tasks: desktopicon

[Run]
Filename: "{app}\ProductionStudio.exe"; Description: "Start Production Studio"; Flags: nowait postinstall skipifsilent
