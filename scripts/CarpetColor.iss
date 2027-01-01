[Setup]
AppId=CarpetColor.YeremyAcunaChavez
AppName=Carpet Color
AppVersion={#Version}
AppPublisher=Yeremy Acuña Chavez
AppPublisherURL=https://github.com/yeremyacuna/carpet-color
AppSupportURL=https://github.com/yeremyacuna/carpet-color/issues
VersionInfoVersion={#Version}
VersionInfoCompany=Yeremy Acuña Chavez
VersionInfoDescription=Carpet Color Setup
DefaultDirName={localappdata}\Programs\Carpet Color
DefaultGroupName=Carpet Color
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
WizardStyle=modern dynamic windows11
WizardImageFile={#Artwork}\wizard.bmp
WizardSmallImageFile={#Artwork}\small.bmp
WizardImageFileDynamicDark={#Artwork}\wizard.bmp
WizardSmallImageFileDynamicDark={#Artwork}\small.bmp
SetupIconFile=..\assets\icons\carpet-color.ico
UninstallDisplayIcon={app}\Carpet Color.exe
Uninstallable=not PortableMode
CreateUninstallRegKey=not PortableMode
UsePreviousAppDir=no
UsePreviousTasks=no
CloseApplications=yes
RestartApplications=no
OutputBaseFilename=Carpet-Color-Setup-x64
Compression=lzma2
SolidCompression=yes
SetupLogging=yes

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
spanish.Mode=Modo de instalación
english.Mode=Installation mode
spanish.Scope=Carpet Color funciona con los permisos de tu cuenta.
english.Scope=Carpet Color runs with your account permissions.
spanish.Choice=Elige cómo quieres usar Carpet Color. El menú de Explorer y el inicio con Windows se activan desde Ajustes.
english.Choice=Choose how to use Carpet Color. Enable the Explorer menu and Windows startup in Settings.
spanish.Install=Instalar para mi cuenta con acceso en Inicio y opción de desinstalar
english.Install=Install for my account with a Start menu shortcut and uninstaller
spanish.Portable=Extraer una copia portable sin accesos directos ni desinstalador
english.Portable=Extract a portable copy without shortcuts or an uninstaller
spanish.Desktop=Crear un acceso directo en el escritorio
english.Desktop=Create a desktop shortcut
spanish.Launch=Abrir Carpet Color
english.Launch=Launch Carpet Color
spanish.Conflict=Elige una carpeta vacía o una instalación existente de Carpet Color.
english.Conflict=Select an empty directory or an existing Carpet Color installation.
spanish.Locale=es
english.Locale=en

[Tasks]
Name: "desktopicon"; Description: "{cm:Desktop}"; Flags: unchecked; Check: not PortableMode

[Files]
Source: "{#Payload}\*"; DestDir: "{app}"; Excludes: ".DS_Store"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{userprograms}\Carpet Color"; Filename: "{app}\Carpet Color.exe"; Parameters: "--setup {cm:Locale}"; WorkingDir: "{app}"; Check: not PortableMode
Name: "{userdesktop}\Carpet Color"; Filename: "{app}\Carpet Color.exe"; Parameters: "--setup {cm:Locale}"; WorkingDir: "{app}"; Tasks: desktopicon; Check: not PortableMode

[Run]
Filename: "{app}\Carpet Color.exe"; Parameters: "--setup {cm:Locale}"; Description: "{cm:Launch}"; Flags: nowait postinstall skipifsilent; Check: not PortableMode and not Updating
Filename: "{app}\Carpet Color.exe"; Parameters: "--setup {cm:Locale}"; Flags: nowait; Check: Updating
Filename: "{app}\Carpet Color.exe"; Parameters: "--review"; Description: "{cm:Launch}"; Flags: nowait postinstall skipifsilent; Check: PortableMode

[UninstallRun]
Filename: "{app}\Carpet Color.exe"; Parameters: "--uninstall-integrations"; Flags: runhidden waituntilterminated; RunOnceId: "RemoveOwnedIntegrations"

[Code]
var
  ModePage: TInputOptionWizardPage;

function Updating: Boolean;
begin
  Result := ExpandConstant('{param:CCUpdate|0}') = '1';
end;

function PortableMode: Boolean;
begin
  Result := ExpandConstant('{param:portable|0}') = '1';
  if Assigned(ModePage) then
    Result := ModePage.SelectedValueIndex = 1;
end;

procedure InitializeWizard;
begin
  ModePage := CreateInputOptionPage(wpWelcome, CustomMessage('Mode'), CustomMessage('Scope'),
    CustomMessage('Choice'), True, False);
  ModePage.Add(CustomMessage('Install'));
  ModePage.Add(CustomMessage('Portable'));
  if not Updating and (ExpandConstant('{param:portable|0}') = '1') then
    ModePage.SelectedValueIndex := 1
  else
    ModePage.SelectedValueIndex := 0;
end;

function ShouldSkipPage(PageID: Integer): Boolean;
begin
  Result := Updating and ((PageID = ModePage.ID) or (PageID = wpSelectDir));
end;

function NextButtonClick(CurPageID: Integer): Boolean;
begin
  Result := True;
  if (CurPageID = ModePage.ID) and (ExpandConstant('{param:dir|}') = '') then
  begin
    if PortableMode then
      WizardForm.DirEdit.Text := ExpandConstant('{src}\Carpet Color Portable')
    else
      WizardForm.DirEdit.Text := ExpandConstant('{localappdata}\Programs\Carpet Color');
  end;
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Target, Existing: String;
  Entry: TFindRec;
begin
  Result := '';
  Target := ExpandConstant('{app}');
  if not PortableMode and RegQueryStringValue(HKCU,
     'Software\Microsoft\Windows\CurrentVersion\Uninstall\CarpetColor.YeremyAcunaChavez_is1',
     'InstallLocation', Existing) and (CompareText(RemoveBackslash(Existing), RemoveBackslash(Target)) = 0)
     and FileExists(Target + '\unins000.exe') and FileExists(Target + '\Carpet Color.exe') then
    Exit;
  if Updating then
  begin
    Result := CustomMessage('Conflict');
    Exit;
  end;
  if FindFirst(Target + '\*', Entry) then
  try
    repeat
      if (Entry.Name <> '.') and (Entry.Name <> '..') then
      begin
        Result := CustomMessage('Conflict');
        Exit;
      end;
    until not FindNext(Entry);
  finally
    FindClose(Entry);
  end;
end;
