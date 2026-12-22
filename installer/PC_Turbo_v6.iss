; Instalador do PC Turbo (Inno Setup 6). Quem chama é o "Gerar EXE v6.bat", passando /DMyAppVersion=x.y.z.
; Instala só para o usuário atual, na mesma pasta que o botão "Instalar neste PC" do programa usa,
; assim a atualização automática e a tela Restauração enxergam a instalação.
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
DefaultDirName={localappdata}\Programs\PC Turbo
DisableDirPage=yes
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputDir=..\dist_v6
OutputBaseFilename=PC_Turbo_Setup_{#MyAppVersion}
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

[Icons]
Name: "{userprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExe}"; Tasks: desktopicon

[Run]
; shellexec: o programa pede Administrador, e só assim o Windows mostra o pedido de permissão.
Filename: "{app}\{#MyAppExe}"; Description: "Abrir o PC Turbo agora"; Flags: postinstall nowait skipifsilent shellexec

[UninstallDelete]
; versão antiga guardada pela atualização automática
Type: files; Name: "{app}\{#MyAppExe}.old"

[Code]
procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if (CurUninstallStep = usPostUninstall) and DirExists(ExpandConstant('{localappdata}\PC Turbo')) then
    if MsgBox('Apagar também os dados do PC Turbo (histórico de mudanças, jogos adicionados e registros)?' + #13#10#13#10 +
              'Os ajustes feitos no Windows continuam. Para desfazer, use a tela Restauração antes de desinstalar.',
              mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then
      DelTree(ExpandConstant('{localappdata}\PC Turbo'), True, True, True);
end;
