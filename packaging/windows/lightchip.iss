; Inno-Setup-Skript für den Windows-Installer von Lightchip (M9.1).
;
; Bauen (nach PyInstaller, siehe .github/workflows/tests.yml):
;   iscc /DAppVersion=0.9.32 /DSourceDir=..\..\dist\Lightchip packaging\windows\lightchip.iss
;
; Standard: für alle Benutzer in C:\Program Files\Lightchip (UAC erforderlich).
; Alternative: „nur für mich“, %LOCALAPPDATA%\Programs\Lightchip.
; Leise Installation: Lightchip-Setup.exe /VERYSILENT /ALLUSERS oder /CURRENTUSER.
; Beim Wechsel des Installationsmodus zuerst die alte Lightchip-Installation
; über Windows deinstallieren; Benutzerdaten werden nicht mit deinstalliert.

#ifndef AppVersion
  #define AppVersion "0.9.32"
#endif
#ifndef SourceDir
  #define SourceDir "..\..\dist\Lightchip"
#endif

[Setup]
AppId={{C0E3B7A4-52D9-4F6E-8A1B-7D94E26F3C58}
AppName=Lightchip
AppVersion={#AppVersion}
AppVerName=Lightchip {#AppVersion}
AppPublisher=Lightchip
DefaultDirName={autopf}\Lightchip
DefaultGroupName=Lightchip
DisableProgramGroupPage=yes
UsePreviousGroup=no
PrivilegesRequired=admin
PrivilegesRequiredOverridesAllowed=dialog commandline
UsePreviousPrivileges=no
ChangesAssociations=yes
OutputDir=..\..\dist
OutputBaseFilename=Lightchip-Setup
SetupIconFile=lightchip.ico
UninstallDisplayIcon={app}\Lightchip.exe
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

[Icons]
Name: "{group}\Lightchip"; Filename: "{app}\Lightchip.exe"
Name: "{group}\Lightchip deinstallieren"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Lightchip"; Filename: "{app}\Lightchip.exe"; Tasks: desktopicon
; Wer bisher ein Symbol auf dem Desktop hatte, behält es
Name: "{autodesktop}\Lightchip"; Filename: "{app}\Lightchip.exe"; Check: HadDesktopIcon

[Registry]
; Dateizuordnung .lightchip und .omp (Endung bis 0.9.31) → Lightchip (HKA = je nach Installationsart HKCU oder HKLM)
Root: HKA; Subkey: "Software\Classes\.lightchip"; ValueType: string; ValueName: ""; ValueData: "Lightchip.Projekt"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\.omp"; ValueType: string; ValueName: ""; ValueData: "Lightchip.Projekt"; Flags: uninsdeletevalue
Root: HKA; Subkey: "Software\Classes\Lightchip.Projekt"; ValueType: string; ValueName: ""; ValueData: "Lightchip-Projekt"; Flags: uninsdeletekey
Root: HKA; Subkey: "Software\Classes\Lightchip.Projekt\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Lightchip.exe,0"
Root: HKA; Subkey: "Software\Classes\Lightchip.Projekt\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Lightchip.exe"" ""%1"""

[Run]
Filename: "{app}\Lightchip.exe"; Description: "{cm:LaunchProgram,Lightchip}"; Flags: nowait postinstall skipifsilent

[Code]
{ Bis 0.9.31 hieß das Programm OpenMill und lag in einem eigenen Ordner. Die alte
  Installation wird vor dem Kopieren mit ihrem eigenen Deinstallierer entfernt.
  Einstellungen und Werkzeuge liegen im Benutzerordner und bleiben dabei stehen. }
const
  OldKey = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\{6B1D2E57-4C1E-4E1F-9B6A-0A3F5D2C8E11}_is1';

var
  OldDesktopIcon: Boolean;

function HadDesktopIcon: Boolean;
begin
  Result := OldDesktopIcon;
end;

procedure RemoveOld(Root: Integer);
var
  Command: String;
  Code, I: Integer;
begin
  if not RegQueryStringValue(Root, OldKey, 'UninstallString', Command) then
    Exit;
  Command := RemoveQuotes(Command);
  if not FileExists(Command) then
    Exit;
  Log('Entferne alte Installation: ' + Command);
  if not ShellExec('', Command, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
                   ewWaitUntilTerminated, Code) then
  begin
    Log('Deinstallieren nicht möglich: ' + SysErrorMessage(Code));
    Exit;
  end;
  { Der Deinstallierer arbeitet aus einer Kopie weiter: auf sein Ende warten }
  for I := 1 to 120 do
  begin
    if not RegKeyExists(Root, OldKey) and not FileExists(Command) then
      Break;
    Sleep(250);
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    OldDesktopIcon :=
      (RegKeyExists(HKCU, OldKey) and FileExists(ExpandConstant('{userdesktop}\Lightchip.lnk'))) or
      (RegKeyExists(HKLM, OldKey) and FileExists(ExpandConstant('{commondesktop}\Lightchip.lnk')));
    RemoveOld(HKCU);
    RemoveOld(HKLM);
  end;
end;
