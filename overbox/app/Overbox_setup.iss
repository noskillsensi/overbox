; Instalador do Overbox (Inno Setup). Compilar: ISCC Overbox_setup.iss   (gera Overbox-Setup.exe na pasta saida)
; Instala por usuario (sem pedir administrador) em %LOCALAPPDATA%\Programs\Overbox e cria atalho na area de trabalho.
#define Versao "0.7.4"

[Setup]
AppId={{8C2B6E14-5A7D-4F3B-9D21-6E0A4B7C9F15}
AppName=Overbox
AppVersion={#Versao}
AppPublisher=Overise
DefaultDirName={localappdata}\Programs\Overbox
DisableProgramGroupPage=yes
DisableDirPage=yes
PrivilegesRequired=lowest
OutputDir=saida
OutputBaseFilename=Overbox-Setup
SetupIconFile=overbox.ico
UninstallDisplayIcon={app}\Overbox.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "pt"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Files]
Source: "dist\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autodesktop}\Overbox"; Filename: "{app}\Overbox.exe"
Name: "{autoprograms}\Overbox"; Filename: "{app}\Overbox.exe"

[Run]
Filename: "{app}\Overbox.exe"; Description: "Abrir o Overbox"; Flags: nowait postinstall skipifsilent shellexec
