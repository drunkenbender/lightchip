; Inno-Setup-Skript für den Windows-Installer von Lightchip (M9.1).
;
; Bauen (nach PyInstaller, siehe .github/workflows/tests.yml):
;   iscc /DAppVersion=0.9.34 /DSourceDir=..\..\dist\Lightchip packaging\windows\lightchip.iss
;
; Standard: für alle Benutzer in C:\Program Files\Lightchip (UAC erforderlich).
; Alternative: „nur für mich“, %LOCALAPPDATA%\Programs\Lightchip.
; Leise Installation: Lightchip-Setup.exe /VERYSILENT /ALLUSERS oder /CURRENTUSER.
; Bis 0.9.32 war „nur für mich“ der Standard. Eine solche Installation wird beim
; Installieren für alle Benutzer entfernt, sonst gäbe es zwei, und Projekte
; öffneten weiter die alte. Benutzerdaten bleiben immer stehen.

#ifndef AppVersion
  #define AppVersion "0.9.34"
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
; Alte Installation „nur für mich“ entfernt das Programm selbst, als angemeldeter Benutzer
; ohne erhöhte Rechte. Das Setup startet nie etwas, dessen Pfad aus einem Benutzerkonto kommt.
Filename: "{app}\Lightchip.exe"; Parameters: "--alte-version-entfernen"; StatusMsg: "Ältere Version wird entfernt …"; Flags: runasoriginaluser; Check: IsAdminInstallMode
Filename: "{app}\Lightchip.exe"; Description: "{cm:LaunchProgram,Lightchip}"; Flags: nowait postinstall skipifsilent
; Nach „Aktualisieren“ im Programm startet die neue Version von selbst, ohne erhöhte Rechte.
Filename: "{app}\Lightchip.exe"; Flags: nowait runasoriginaluser; Check: IsUpdate

[Code]
{ OpenMill (so hieß das Programm bis 0.9.31) mit seinem eigenen Deinstallierer
  entfernen. Einstellungen und Werkzeuge liegen im Benutzerordner und bleiben.
  Im Modus „für alle Benutzer“ zählt hier nur HKLM: Was im Benutzerkonto steht,
  darf nicht mit erhöhten Rechten laufen (siehe [Run] und old_install.py). }
const
  Uninstall = 'Software\Microsoft\Windows\CurrentVersion\Uninstall\';
  OldId = '{6B1D2E57-4C1E-4E1F-9B6A-0A3F5D2C8E11}_is1';
  OwnId = '{C0E3B7A4-52D9-4F6E-8A1B-7D94E26F3C58}_is1';
  ShellFolders = 'Software\Microsoft\Windows\CurrentVersion\Explorer\Shell Folders';

var
  OldDesktopIcon: Boolean;
  OwnFile: TFileStream;

{ „Aktualisieren“ im Programm startet das Setup mit /LIGHTCHIPUPDATE=<Kennung>.
  Ältere Versionen rufen neuere Setups so auf: Parameter und Mutex-Namen nicht
  ändern (Gegenstück: src/lightchip/update.py). }
function UpdateToken: String;
begin
  Result := ExpandConstant('{param:lightchipupdate}');
end;

function IsUpdate: Boolean;
begin
  Result := UpdateToken <> '';
end;

{ Lightchip hält die geprüfte Setup-Datei gesperrt, bis das Setup sie selbst gesperrt
  hat. So kann sie bis zum Ende der Installation niemand austauschen. }
function TakeOverFromApp: Boolean;
var
  I: Integer;
begin
  Result := True;
  if not IsUpdate or (IsAdminInstallMode and not IsAdmin) then
    Exit;
  try
    { $20 = fmOpenRead + fmShareDenyWrite }
    OwnFile := TFileStream.Create(ExpandConstant('{srcexe}'), $20);
  except
    SuppressibleMsgBox('Die Setup-Datei lässt sich nicht sperren. Es wurde nichts installiert.',
      mbError, MB_OK, IDOK);
    Result := False;
    Exit;
  end;
  CreateMutex('Lightchip-Update-' + UpdateToken);
  for I := 1 to 40 do
  begin
    if not CheckForMutexes('Lightchip-laeuft') then
      Break;
    Sleep(250);
  end;
  while CheckForMutexes('Lightchip-laeuft') do
    if SuppressibleMsgBox('Lightchip ist noch geöffnet. Bitte alle Lightchip-Fenster '
      + 'schließen, dann „Wiederholen“.', mbError, MB_RETRYCANCEL, IDCANCEL) <> IDRETRY then
    begin
      Result := False;
      Exit;
    end;
end;

function HadDesktopIcon: Boolean;
begin
  Result := OldDesktopIcon;
end;

procedure RemoveOld(Root: Integer);
var
  Command: String;
  Code, I: Integer;
begin
  if not RegQueryStringValue(Root, Uninstall + OldId, 'UninstallString', Command) then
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
    if not RegKeyExists(Root, Uninstall + OldId) and not FileExists(Command) then
      Break;
    Sleep(250);
  end;
end;

{ Hatte der Benutzer ein Symbol auf dem Desktop? Nur nachsehen, nichts starten. }
function UserHadIcon: Boolean;
var
  Desktop: String;
begin
  Result := (RegKeyExists(HKCU, Uninstall + OldId) or RegKeyExists(HKCU, Uninstall + OwnId))
    and RegQueryStringValue(HKCU, ShellFolders, 'Desktop', Desktop)
    and FileExists(AddBackslash(Desktop) + 'Lightchip.lnk');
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
    Exit;
  end;
  Result := TakeOverFromApp;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssInstall then
  begin
    OldDesktopIcon := UserHadIcon or (RegKeyExists(HKLM, Uninstall + OldId)
      and FileExists(ExpandConstant('{commondesktop}\Lightchip.lnk')));
    if not IsAdminInstallMode then
      RemoveOld(HKCU);
    RemoveOld(HKLM);
  end;
end;
