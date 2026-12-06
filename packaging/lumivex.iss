; Inno Setup script: builds Lumivex-Setup-<version>.exe from the PyInstaller output in dist\Lumivex.
; Per-user install (no administrator rights). Compile with:  ISCC.exe /DMyAppVersion=4.0 packaging\lumivex.iss
#define MyAppName "Lumivex"
#ifndef MyAppVersion
  #define MyAppVersion "4.0"
#endif

[Setup]
AppId={{6B13CE64-D12A-445F-9B7A-2BC8998C5CC8}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher=Lumivex contributors
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=Lumivex-Setup-{#MyAppVersion}
SetupIconFile=..\assets\lumivex.ico
UninstallDisplayIcon={app}\Lumivex.exe
LicenseFile=..\LICENSE
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[CustomMessages]
spanish.AutostartTask=Iniciar el motor de luces con Windows
spanish.RunEngine=Iniciar las luces
spanish.AskRemoveData=¿Quieres borrar también tu configuración y tus perfiles de equipo?%n%nSi vas a volver a instalar Lumivex, elige «No».
english.AutostartTask=Start the lighting engine with Windows
english.RunEngine=Start the lights
english.AskRemoveData=Do you also want to delete your settings and device profiles?%n%nIf you plan to reinstall Lumivex, choose "No".

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "autostart"; Description: "{cm:AutostartTask}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "..\dist\Lumivex\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\Lumivex.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\lumivex.ico"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\Lumivex.exe"; WorkingDir: "{app}"; IconFilename: "{app}\assets\lumivex.ico"; Tasks: desktopicon
; same name the program itself uses for "Start with Windows", so the switch in the app stays in sync
Name: "{userstartup}\Lumivex Motor"; Filename: "{app}\Lumivex.exe"; Parameters: "--engine --delay 20"; WorkingDir: "{app}"; IconFilename: "{app}\assets\lumivex.ico"; Tasks: autostart

[Run]
Filename: "{app}\Lumivex.exe"; Parameters: "--engine"; Flags: nowait runhidden; Description: "{cm:RunEngine}"
Filename: "{app}\Lumivex.exe"; Flags: nowait postinstall skipifsilent; Description: "{cm:LaunchProgram,{#MyAppName}}"

[UninstallRun]
Filename: "powershell.exe"; Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\desinstalar.ps1"" -Silent"; Flags: runhidden waituntilterminated; RunOnceId: "LumivexCleanup"

[Code]
procedure StopRunning();
var R: Integer;
begin
  { engine and window must be closed to replace the files; the engine is asked to stop cleanly first }
  if FileExists(ExpandConstant('{app}\stop.ps1')) then
    Exec('powershell.exe', '-NoProfile -ExecutionPolicy Bypass -File "' + ExpandConstant('{app}\stop.ps1') + '"', '', SW_HIDE, ewWaitUntilTerminated, R);
  Exec('taskkill.exe', '/IM Lumivex.exe /F', '', SW_HIDE, ewWaitUntilTerminated, R);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopRunning();
  Result := '';
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
    if MsgBox(CustomMessage('AskRemoveData'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\Lumivex'), True, True, True);
end;
