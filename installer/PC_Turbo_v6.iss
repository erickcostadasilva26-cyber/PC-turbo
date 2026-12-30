; Instalador do PC Turbo (Inno Setup 6). Quem chama é o "Gerar EXE v6.bat", passando /DMyAppVersion=x.y.z.
; Instala em Arquivos de Programas (como administrador), a mesma pasta que o botão "Instalar neste PC" usa.
; Ali só administrador troca o .exe: um programa comum não consegue substituir o PC Turbo (que abre como administrador).
#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#define MyAppName "PC Turbo"
#define MyAppExe "PC_Turbo_6.exe"

[Setup]
; AppId fixo: com ele o Windows reconhece versões novas como atualização, não como outro programa.
AppId=PCTurbo
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppName}
DefaultDirName={autopf}\PC Turbo
DisableDirPage=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=admin
; 64 bits: {autopf} vira C:\Program Files (a mesma pasta que o programa usa), e não Program Files (x86)
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
OutputDir=..\dist_v6
; Nome sem a versao: o botao de baixar da pagina aponta sempre para este arquivo. A versao fica nas propriedades dele.
OutputBaseFilename=PC_Turbo_Setup
VersionInfoVersion={#MyAppVersion}
SetupIconFile=..\assets\pc_turbo.ico
UninstallDisplayIcon={app}\{#MyAppExe}
UninstallDisplayName={#MyAppName}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Fecha o PC Turbo aberto antes de trocar o .exe (mesmo nome do controle de instância única do programa).
AppMutex=PCTurbo_SingleInstance
CloseApplications=yes
MinVersion=10.0

[Languages]
Name: "ptbr"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "Criar atalho na Área de Trabalho"; GroupDescription: "Atalhos:"

[Files]
Source: "..\dist_v6\{#MyAppExe}"; DestDir: "{app}"; Flags: ignoreversion

[Dirs]
; onde o .exe se extrai ao abrir (runtime_tmpdir do PC_Turbo_v6.spec)
Name: "{commonpf64}\PC Turbo\temp"

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
; So programa aberto como administrador grava ali. Vem antes de abrir o PC Turbo pela primeira vez.
Filename: "{sys}\icacls.exe"; Parameters: """{commonpf64}\PC Turbo\temp"" /setintegritylevel (OI)(CI)H"; Flags: runhidden
; shellexec: o programa pede Administrador, e só assim o Windows mostra o pedido de permissão.
Filename: "{app}\{#MyAppExe}"; Description: "Abrir o PC Turbo agora"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
; versão antiga guardada pela atualização automática
Type: files; Name: "{app}\{#MyAppExe}.old"
Type: filesandordirs; Name: "{commonpf64}\PC Turbo\temp"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\PC Turbo')) then
    if MsgBox('Apagar também os dados do PC Turbo (histórico de mudanças, jogos adicionados e registros)?' + #13#10#13#10 +
              'Os ajustes feitos no Windows continuam. Para desfazer, use a tela Restauração antes de desinstalar.',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
    begin
      DelTree(ExpandConstant('{localappdata}\PC Turbo'), True, True, True);
      DelTree(ExpandConstant('{commonappdata}\PC Turbo'), True, True, True);
    end;
end;
