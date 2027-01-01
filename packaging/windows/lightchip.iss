; Inno-Setup-Skript für den Windows-Installer von Lightchip (M9.1).
;
; Bauen (nach PyInstaller, siehe .github/workflows/tests.yml):
;   iscc /DAppVersion=0.9.33 /DSourceDir=..\..\dist\Lightchip packaging\windows\lightchip.iss
;
; Standard: für alle Benutzer in C:\Program Files\Lightchip (UAC erforderlich).
; Alternative: „nur für mich“, %LOCALAPPDATA%\Programs\Lightchip.
; Leise Installation: Lightchip-Setup.exe /VERYSILENT /ALLUSERS oder /CURRENTUSER.
; Bis 0.9.32 war „nur für mich“ der Standard. Eine solche Installation wird beim
; Installieren für alle Benutzer entfernt, sonst gäbe es zwei, und Projekte
; öffneten weiter die alte. Benutzerdaten bleiben immer stehen.

#ifndef AppVersion
  #define AppVersion "0.9.33"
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
; Sonst bliebe eine vorhandene Installation „nur für mich“ ohne Nachfrage dabei.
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
{ Vorhandene Installationen entfernen, jeweils mit ihrem eigenen Deinstallierer:
  - OpenMill (so hieß das Programm bis 0.9.31),
  - Lightchip „nur für mich“, wenn jetzt für alle Benutzer installiert wird.
  Einstellungen und Werkzeuge liegen im Benutzerordner und bleiben dabei stehen. }
const
  Uninstall = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\';
  OldId = '{6B1D2E57-4C1E-4E1F-9B6A-0A3F5D2C8E11}_is1';
  OwnId = '{C0E3B7A4-52D9-4F6E-8A1B-7D94E26F3C58}_is1';
  ShellFolders = 'Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders';

var
  OldDesktopIcon: Boolean;

function HadDesktopIcon: Boolean;
begin
  Result := OldDesktopIcon;
end;

{ Liefert False, wenn die Installation danach noch da ist. }
function RemoveInstall(Root: Integer; Key: String; AsUser: Boolean): Boolean;
var
  Command: String;
  Code, I: Integer;
  Started: Boolean;
begin
  Result := True;
  if not RegQueryStringValue(Root, Key, 'UninstallString', Command) then
    Exit;
  Command := RemoveQuotes(Command);
  if not FileExists(Command) then
    Exit;
  Log('Entferne vorhandene Installation: ' + Command);
  if AsUser then
    Started := ExecAsOriginalUser(Command, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '',
                                  SW_HIDE, ewWaitUntilTerminated, Code)
  else
    Started := ShellExec('', Command, '/VERYSILENT /SUPPRESSMSGBOXES /NORESTART', '', SW_HIDE,
                         ewWaitUntilTerminated, Code);
  if not Started then
    Log('Deinstallieren nicht möglich: ' + SysErrorMessage(Code))
  else
    { Der Deinstallierer arbeitet aus einer Kopie weiter: auf sein Ende warten }
    for I := 1 to 120 do
    begin
      if not RegKeyExists(Root, Key) and not FileExists(Command) then
        Break;
      Sleep(250);
    end;
  Result := not RegKeyExists(Root, Key);
end;

function HasIcon(Root: Integer; Prefix: String): Boolean;
var
  Desktop: String;
begin
  Result := (RegKeyExists(Root, Prefix + Uninstall + OldId)
             or RegKeyExists(Root, Prefix + Uninstall + OwnId))
    and RegQueryStringValue(Root, Prefix + ShellFolders, 'Desktop', Desktop)
    and FileExists(AddBackslash(Desktop) + 'Lightchip.lnk');
end;

{ Für alle Benutzer: Installationen der angemeldeten Benutzer suchen. Gibt ein
  anderes Konto die Installation frei, wäre HKCU das Konto des Administrators,
  deshalb über HKEY_USERS und mit den Rechten des Benutzers, der gestartet hat. }
procedure RemoveUserInstalls;
var
  Users: TArrayOfString;
  I: Integer;
  Prefix: String;
  Clean: Boolean;
begin
  Clean := True;
  if not RegGetSubkeyNames(HKU, '', Users) then
    Exit;
  for I := 0 to GetArrayLength(Users) - 1 do
  begin
    Prefix := Users[I] + '\';
    if HasIcon(HKU, Prefix) then
      OldDesktopIcon := True;
    if not RemoveInstall(HKU, Prefix + Uninstall + OldId, True) then
      Clean := False;
    if not RemoveInstall(HKU, Prefix + Uninstall + OwnId, True) then
      Clean := False;
  end;
  if not Clean then
    SuppressibleMsgBox('In einem Benutzerkonto ist noch eine ältere Version nur für diesen '
      + 'Benutzer installiert und ließ sich nicht entfernen. Bitte dort über '
      + '„Einstellungen → Apps“ deinstallieren, sonst öffnen Projekte weiter die alte Version.',
      mbInformation, MB_OK, IDOK);
end;

function InitializeSetup: Boolean;
begin
  Result := True;
  if not IsAdminInstallMode and RegKeyExists(HKLM64, Uninstall + OwnId) then
  begin
    SuppressibleMsgBox('Lightchip ist auf diesem PC schon für alle Benutzer installiert. '
      + 'Bitte das Setup neu starten und „Für alle Benutzer installieren“ wählen.',
      mbError, MB_OK, IDOK);
    Result := False;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    if IsAdminInstallMode then
      RemoveUserInstalls
    else
    begin
      OldDesktopIcon := HasIcon(HKCU, '');
      RemoveInstall(HKCU, Uninstall + OldId, False);
    end;
    if RegKeyExists(HKLM, Uninstall + OldId)
       and FileExists(ExpandConstant('{commondesktop}\Lightchip.lnk')) then
      OldDesktopIcon := True;
    RemoveInstall(HKLM, Uninstall + OldId, False);
  end;
end;
