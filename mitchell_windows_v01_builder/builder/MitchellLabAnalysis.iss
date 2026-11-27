; Optional Windows installer. Built with Inno Setup on the Windows build machine.
#define ReleaseDir "..\Release_v0.1"
#define AppDir "..\Release_v0.1\Mitchell Lab Analysis"

[Setup]
AppId={{2FEC549A-47C4-4948-A731-99C83ED01FB2}
AppName=Mitchell Lab Analysis
AppVersion=0.1.0
AppPublisher=Mitchell Lab
DefaultDirName={localappdata}\Programs\Mitchell Lab Analysis
DefaultGroupName=Mitchell Lab Analysis
PrivilegesRequired=lowest
DisableProgramGroupPage=yes
OutputDir={#ReleaseDir}
OutputBaseFilename=Mitchell_Lab_Analysis_v0.1_Windows_x64_Setup
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
UninstallDisplayIcon={app}\Mitchell Lab Analysis.exe

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "{#AppDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Mitchell Lab Analysis"; Filename: "{app}\Mitchell Lab Analysis.exe"
Name: "{autodesktop}\Mitchell Lab Analysis"; Filename: "{app}\Mitchell Lab Analysis.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Mitchell Lab Analysis.exe"; Description: "Launch Mitchell Lab Analysis"; Flags: nowait postinstall skipifsilent
