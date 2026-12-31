; Build with Inno Setup 6.7.3. Full staging directory including manifests required.
#ifndef Version
  #define Version "1.0.6"
#endif
#ifndef Payload
  #define Payload "dist\1.0.6\GeneaCheck"
#endif
#ifdef Isolated
  #define Identity "GeneaCheckStudioQA106"
  #define Classes "Software\GeneaCheckStudioQA106\Classes"
  #define StartLink "{app}\QA Links\Start"
  #define DesktopLink "{app}\QA Links\Desktop"
#else
  #define Identity "GeneaCheckStudio"
  #define Classes "Software\Classes"
  #define StartLink "{userprograms}\GeneaCheck Studio"
  #define DesktopLink "{userdesktop}\GeneaCheck Studio"
#endif

[Setup]
AppId={#Identity}
AppName=GeneaCheck Studio
AppVersion={#Version}
VersionInfoVersion={#Version}.0
AppPublisher=GeneaCheck Studio
AppPublisherURL=https://github.com/danielveresbelgium/GeneaCheck-Studio
DefaultDirName={localappdata}\Programs\{#Identity}
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
DisableProgramGroupPage=yes
AllowNoIcons=yes
ChangesAssociations=yes
CloseApplications=no
RestartApplications=no
SetupIconFile=assets\geneacheck.ico
UninstallDisplayIcon={app}\GeneaCheck.exe
OutputDir=installer
OutputBaseFilename=GeneaCheck-Studio-{#Version}-Windows-x64-Setup
Compression=lzma2/fast
SolidCompression=no
WizardStyle=modern
LicenseFile=LICENSE

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "dutch"; MessagesFile: "compiler:Languages\Dutch.isl"

[CustomMessages]
english.Association=Add GeneaCheck Studio to Open with for .gcs projects
dutch.Association=GeneaCheck Studio toevoegen aan Openen met voor .gcs-projecten
english.Occupied=Choose an empty directory or an existing installed edition. Keep portable copies separate.
dutch.Occupied=Kies een lege map of een bestaande geïnstalleerde editie. Houd portable kopieën apart.

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked
Name: "gcs"; Description: "{cm:Association}"; Flags: unchecked

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{#StartLink}"; Filename: "{app}\GeneaCheck.exe"; WorkingDir: "{app}"
Name: "{#DesktopLink}"; Filename: "{app}\GeneaCheck.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[INI]
Filename: "{app}\installed.ini"; Section: "Studio"; Key: "Edition"; String: "{#Identity}"; Flags: uninsdeleteentry uninsdeletesectionifempty
Filename: "{app}\installed.ini"; Section: "Studio"; Key: "Version"; String: "{#Version}"; Flags: uninsdeleteentry uninsdeletesectionifempty

[UninstallDelete]
type: files; Name: "{app}\installed.ini"

[Registry]
Root: HKCU; Subkey: "{#Classes}\.gcs\OpenWithProgids"; ValueType: string; ValueName: "{#Identity}.Project"; ValueData: ""; Flags: uninsdeletevalue uninsdeletekeyifempty; Tasks: gcs
Root: HKCU; Subkey: "{#Classes}\{#Identity}.Project"; ValueType: string; ValueName: ""; ValueData: "GeneaCheck Studio"; Flags: uninsdeletekey; Tasks: gcs
Root: HKCU; Subkey: "{#Classes}\{#Identity}.Project\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: """{app}\GeneaCheck.exe"",0"; Tasks: gcs
Root: HKCU; Subkey: "{#Classes}\{#Identity}.Project\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\GeneaCheck.exe"" ""%1"""; Tasks: gcs

[Code]
function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Folder: String;
  Entry: TFindRec;
begin
  Result := '';
  Folder := AddBackslash(ExpandConstant('{app}'));
  if GetIniString('Studio', 'Edition', '', Folder + 'installed.ini') = '{#Identity}' then
    exit;
  if FindFirst(Folder + '*', Entry) then
  try
    repeat
      if (Entry.Name <> '.') and (Entry.Name <> '..') then begin
        Result := CustomMessage('Occupied');
        exit;
      end;
    until not FindNext(Entry);
  finally
    FindClose(Entry);
  end;
end;


