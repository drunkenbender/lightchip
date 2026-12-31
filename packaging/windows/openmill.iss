; Inno-Setup-Skript für den Windows-Installer von OpenMill (M9.1).
;
; Bauen (nach PyInstaller, siehe .github/workflows/tests.yml):
;   iscc /DAppVersion=0.9.27 /DSourceDir=..\..\dist\OpenMill packaging\windows\openmill.iss
;
; Der Installer braucht keine Administratorrechte: Standard ist „nur für mich“
; (Ordner %LOCALAPPDATA%\Programs\OpenMill). Mit Adminrechten kann man im
; Dialog „für alle Benutzer“ wählen (C:\Program Files\OpenMill).
; Leise Installation: OpenMill-Setup.exe /VERYSILENT /CURRENTUSER

#ifndef AppVersion
  #define AppVersion "0.9.27"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\OpenMill"
#endif

[Setup]
AppId={{6B1D2E57-4C1E-4E1F-9B6A-0A3F5D2C8E11}
AppName=Lightchip
AppVersion={#AppVersion}
AppVerName=Lightchip {#AppVersion}
AppPublisher=Lightchip
DefaultDirName={autopf}\OpenMill
DefaultGroupName=Lightchip
DisableProgramGroupPage=yes
UsePreviousGroup=no
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ChangesAssociations=yes
OutputDir=..\..\dist
OutputBaseFilename=OpenMill-Setup
SetupIconFile=openmill.ico
UninstallDisplayIcon={app}\OpenMill.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "german"; MessagesFile: "compiler:Languages\German.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "{#SourceDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[InstallDelete]
; Ab 0.9.25 heißt das Programm Lightchip: alte Verknüpfungen „OpenMill“ entfernen
Type: files; Name: "{autoprograms}\OpenMill\OpenMill.lnk"
Type: files; Name: "{autoprograms}\OpenMill\OpenMill deinstallieren.lnk"
Type: dirifempty; Name: "{autoprograms}\OpenMill"
Type: files; Name: "{autodesktop}\OpenMill.lnk"

[Icons]
Name: "{group}\Lightchip"; Filename: "{app}\OpenMill.exe"
Name: "{group}\Lightchip deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Lightchip"; Filename: "{app}\OpenMill.exe"; Tasks: desktopicon

[Registry]
; Dateizuordnung .omp → OpenMill (HKA = je nach Installationsart HKCU oder HKLM)
Root: HKA; Subkey: "Software\Classes\.omp"; ValueType: string; ValueName: ""; ValueData: "OpenMill.Projekt"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\OpenMill.Projekt"; ValueType: string; ValueName: ""; ValueData: "Lightchip-Projekt"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\OpenMill.Projekt\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\OpenMill.exe,0"
Root: HKA; Subkey: "Software\Classes\OpenMill.Projekt\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\OpenMill.exe"" ""%1"""

[Run]
Filename: "{app}\OpenMill.exe"; Description: "{cm:LaunchProgram,OpenMill}"; Flags: nowait postinstall skipifsilent
