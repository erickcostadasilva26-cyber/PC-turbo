# Arquitetura do PC Turbo

Para quem vai mexer no código. O que mudou em cada versão está no `CHANGELOG.md`.

## Como rodar

- **Abrir:** `Abrir PC Turbo.bat` (ou `py -3 PC_Turbo_v6.py`). O programa pede administrador ao abrir.
- **Testar:** `py -3 PC_Turbo_v6.py --self-test`. Os testes não mudam nada no Windows. O `Gerar EXE v6.bat` roda os testes antes e não gera o .exe se algum falhar.
- **Gerar o .exe:** `Gerar EXE v6.bat` (PyInstaller, a partir do `PC_Turbo_v6.spec`). Sai em `dist_v6\PC_Turbo_6.exe`.

## Onde fica cada coisa

`PC_Turbo_v6.py` é só o ponto de entrada. O código fica em `pcturbo/`, um módulo por assunto, nesta ordem (cada um importa os anteriores):

| Módulo | O que tem |
|---|---|
| `core.py` | Constantes (nome, versão, pastas), `run`/`ps` para comandos do Windows, registro, histórico reversível (`Journal`), favoritos, preferências (`SETTINGS`), instância única |
| `system.py` | Personalização (`CUSTOM`), jogos, serviços, energia, limpeza (`purge_dir`), CS2 |
| `tasks.py` | Grupos do menu (`GROUPS`), o catálogo de ajustes (`build_tasks`, classe `Task`), o botão Acelerar, a nota de velocidade |
| `diagnostics.py` | Saúde dos discos, programas desatualizados (winget) e Reparar o Windows (DISM/SFC) e erros no disco (chkdsk) |
| `inventory.py` | Inicialização (StartupApproved), drivers e a busca (Ctrl+K) |
| `theme.py` | Paleta `C`, tema escuro (sem claro) e alto contraste, tamanho do texto, cor de destaque |
| `widgets.py` | Componentes: `Card`, `PillButton`, `CheckBadge`, `draw_line_icon`, `NavItem`, `Scrollable` |
| `tools.py` | Monitor de CPU/RAM e catálogo da limpeza detalhada |
| `maintenance.py` | Dispositivos com problema, Microsoft Defender, Windows Update, consertos rápidos (`QUICK_FIXES`), análise do espaço, arquivos duplicados (Lixeira) |
| `caches.py` | Cache de navegadores e programas: lista `CACHE_APPS`, procura, limpeza e recibos (`%LOCALAPPDATA%\PC Turbo\recibos`). Nunca incluir cookies, senhas ou histórico |
| `report.py` | Relatório do PC (HTML), pacote de suporte (zip), backup antes de formatar |
| `updates.py` | winget (buscar, listar, instalar, desinstalar), instalação no PC (`--install` pela tela, `--uninstall` pelo Windows) e atualização automática |
| `pages_extra.py` | Telas Diagnóstico e Programas, seções novas da Limpeza, Sobre (com Relatar problema; o envio fica em `report.py` e só guarda a chave pública do Web3Forms, nunca o e-mail) e "PC Turbo neste PC" (classe `MaintenancePages`, que a `App` herda) |
| `app.py` | A janela (classe `App`): cada tela é um método `page_*`; as ações rodam em thread e voltam pela `self.ui()` |
| `selftest.py` | Os testes do `--self-test` |
| `main.py` | `main()`: administrador, instância única, avisos de erro |

## Regras que evitam problemas

- **Comandos do Windows:** sempre por `run()` ou `ps()`. Valor que vem de fora (nome de arquivo, tarefa, pacote) vai em `env=` e é lido no script como `$env:NOME`; nunca dentro do texto do comando. Processo aberto por fora de `run()` usa `tool_path("nome")`.
- **Pastas do usuário:** qualquer programa pode trocá-las por links, e o PC Turbo roda como administrador. Antes de apagar, confira com `_plain_path()`.
- **Mudanças no sistema:** passam pelo `JOURNAL` para poder desfazer em Restauração.
- **Preferências:** `save_settings(chave=valor)`. `SETTINGS` e `CUSTOM` são atualizados no lugar, porque todos os módulos usam o mesmo dicionário.
- **Cores:** o desenho é feito no tema escuro (`C` em `theme.py`). Não existe tema claro (decisão de design). Só o alto contraste do Windows é traduzido na hora de pintar (`install_theme_layer`). Use as cores de `C`.
- **Ícones:** de traço, em `draw_line_icon` (`widgets.py`). Para um ícone novo, acrescente um `elif key == "nome"` no mesmo estilo.
- **Teste novo:** acrescente um `check("o que confere", lambda: ...)` em `selftest.py`. Se o teste precisa trocar uma função (por exemplo `run`), use `_setg("run", falsa)` e volte com `_setg("run", original)`.

## Instalação e atualização automática

- **Instalador:** o `Gerar EXE v6.bat` gera `dist_v6\PC_Turbo_Setup.exe` a partir de `installer\PC_Turbo_v6.iss` (Inno Setup). Ele instala na mesma pasta descrita abaixo e registra em Configurações > Aplicativos (`PCTurbo_is1`).
- **Instalar pelo programa:** o `PC_Turbo_6.exe` aberto de fora da pasta instalada oferece instalar (uma vez). Vai para `%ProgramFiles%\PC Turbo`, cria o atalho no Menu Iniciar e registra em Configurações > Aplicativos (`HKCU\...\Uninstall\PCTurbo`). Não pede administrador.
- **Pasta de extração:** o `.exe` é um arquivo só e se extrai em `C:\Program Files\PC Turbo\temp` (`runtime_tmpdir` do `.spec`). O instalador e o `close_extract_dir` fecham essa pasta com etiqueta de integridade alta. O endereço é fixo: num Windows sem unidade C: o `.exe` não abre.
- **Desinstalar:** Configurações > Aplicativos chama `PC_Turbo_6.exe --uninstall`.
- **Atualizar sozinho:** já ligado: `UPDATE_MANIFEST_URL` em `updates.py` aponta para o `atualizacao.json` da versão mais nova em Releases do GitHub. O `Gerar EXE v6.bat` gera esse arquivo (`tools/gerar_atualizacao.py`); o passo a passo está em `docs/PUBLICAR.md`. O formato do JSON:
  ```json
  {"version": "6.2.0", "url": "https://.../PC_Turbo_6.exe", "sha256": "<SHA-256 do .exe>", "notes": "O que mudou", "sig": "<assinatura>"}
  ```
  `sig` é uma assinatura RSA (PKCS#1 v1.5, SHA-256) dos outros quatro campos, feita com a chave privada de quem publica e conferida com `UPDATE_KEY` (`update_key.py`). O programa só aceita https e assinatura válida, confere o SHA-256 na memória, grava com nome aleatório, tranca o .exe já trocado (`LockedFile`), confere de novo e abre ainda trancado. Se algo mudou no meio, volta o antigo e não abre nada. Fora de Arquivos de Programas, o .exe fica trancado enquanto o programa está aberto (`hold_running_exe`).

## Dados do programa

Ficam em `%LOCALAPPDATA%\PC Turbo`: `settings.json` (preferências e histórico de limpeza), `personalizacao.json`, `favorites.json`, `pc_turbo.log`. O `journal.json` (mudanças para desfazer, assinadas) e a `journal.key` ficam em `%ProgramData%\PC Turbo`, que só administrador altera.
