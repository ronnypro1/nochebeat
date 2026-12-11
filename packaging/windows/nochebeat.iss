; Instalador de NocheBeat para Windows (Inno Setup 6).
; Se arma con:  ISCC /DAppVersion=0.9.0 packaging\windows\nochebeat.iss
; La carpeta build\windows\dist\NocheBeat la deja packaging\windows\build.py.
#ifndef AppVersion
  #define AppVersion "0.0.0"
#endif

[Setup]
; Este GUID identifica la app para que cada versión nueva se instale encima de la anterior.
AppId={{B6D575E0-FBB5-4A8B-9649-26B007A73517}
AppName=NocheBeat
AppVersion={#AppVersion}
AppPublisher=ronnypro1
AppPublisherURL=https://github.com/ronnypro1/nochebeat
AppSupportURL=https://github.com/ronnypro1/nochebeat/issues
AppUpdatesURL=https://github.com/ronnypro1/nochebeat/releases
DefaultDirName={autopf}\NocheBeat
DefaultGroupName=NocheBeat
DisableProgramGroupPage=yes
; Sin permisos de administrador: se instala solo para quien lo abre, en su carpeta de usuario.
PrivilegesRequired=lowest
OutputDir=..\..\dist
OutputBaseFilename=NocheBeat-Setup
SetupIconFile=nochebeat.ico
UninstallDisplayIcon={app}\NocheBeat.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "..\..\build\windows\dist\NocheBeat\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\NocheBeat"; Filename: "{app}\NocheBeat.exe"; AppUserModelID: "io.github.ronnypro1.NocheBeat"
Name: "{autodesktop}\NocheBeat"; Filename: "{app}\NocheBeat.exe"; AppUserModelID: "io.github.ronnypro1.NocheBeat"; Tasks: desktopicon

[Run]
; Instalación normal: casilla «Abrir NocheBeat» al terminar.
Filename: "{app}\NocheBeat.exe"; Description: "{cm:LaunchProgram,NocheBeat}"; Flags: nowait postinstall skipifsilent
; Actualización desde la propia app (modo silencioso): se vuelve a abrir sola.
Filename: "{app}\NocheBeat.exe"; Flags: nowait; Check: WizardSilent
