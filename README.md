# PC Turbo

[![Testes](https://github.com/erickcostadasilva26-cyber/PC-turbo/actions/workflows/testes.yml/badge.svg)](https://github.com/erickcostadasilva26-cyber/PC-turbo/actions/workflows/testes.yml)

Otimizador para Windows 10 e 11, feito em Python com Tkinter. Ele diagnostica o PC, aplica ajustes seguros com um clique, limpa arquivos temporários, cuida de drivers, programas e rede, e guarda o que mudou para você poder desfazer depois.

![Tela Otimizações](docs/imagens/otimizacoes.png)

## O que ele faz

| Tela | Para quê |
|---|---|
| **Início e Painel** | Nota do PC, uso de CPU e memória, ações recomendadas e o botão **Acelerar meu PC** |
| **Diagnóstico** | Dispositivos com erro, impressão travada, Microsoft Defender (estado e verificação rápida), atualizações do Windows, relatório HTML e pacote de suporte |
| **Otimizações** | Ajustes de desempenho reversíveis e **perfis prontos** (Jogos, Trabalho, PC fraco) |
| **Jogos** | Prioridade alta para qualquer jogo (com o ícone do jogo), perfil para Counter-Strike 2, ajustes de mouse e teclado |
| **Rede** | Teste de conexão (roteador, internet, perda de pacotes, DNS e download) e reparo da rede (Winsock, TCP/IP e DNS) |
| **Serviços e Inicialização** | O que roda em segundo plano e o que abre com o Windows, com explicação antes de desligar |
| **Drivers** | Drivers com atualização no Windows Update, ligados ao aparelho certo, para atualizar um ou todos |
| **Programas** | Programas desatualizados, instalar e desinstalar pelo winget, backup antes de formatar |
| **Sistema e Limpeza** | Saúde e velocidade dos discos, saúde da bateria (notebooks), limpeza rápida, o que ocupa espaço e arquivos duplicados |
| **Restauração** | Histórico de tudo que o PC Turbo mudou, com desfazer; ponto de restauração; Reparar o Windows (DISM e SFC) |

Também tem busca com **Ctrl+K**, navegação pelo teclado, suporte ao alto contraste e ao tamanho de texto do Windows.

| Diagnóstico | Jogos | Rede |
|---|---|---|
| ![Diagnóstico](docs/imagens/diagnostico.png) | ![Jogos](docs/imagens/jogos.png) | ![Rede](docs/imagens/rede.png) |

## Segurança

- **Pergunta antes** de qualquer coisa que apaga, desinstala ou mexe fundo no sistema.
- **Dá para desfazer:** cada ajuste guarda o valor original, e a tela Restauração volta atrás. Antes dos ajustes maiores, o programa oferece criar um ponto de restauração do Windows.
- **Usa o próprio Windows:** Windows Update, Microsoft Defender, DISM, SFC e winget. Não instala "aceleradores" de terceiros.
- **Sem conta e sem telemetria.** Ele só usa a internet no que você pede (atualizações, programas, teste de velocidade) e para procurar uma versão nova dele mesmo.
- **Nem tudo tem volta:** arquivos apagados pela limpeza, programas desinstalados e drivers instalados não voltam pelo PC Turbo. Por isso ele avisa antes.

## Como usar

**Pelo instalador** (recomendado): em [Releases](../../releases), baixe o `PC_Turbo_Setup_<versão>.exe` e instale. O Windows pede permissão de administrador ao abrir o programa. Depois disso, as versões novas chegam sozinhas.

**Pelo código-fonte:**

1. Instale o [Python](https://www.python.org/downloads/) 3.10 ou mais novo (testado no 3.14), com o Tkinter (vem marcado por padrão).
2. Baixe este repositório e dê dois cliques em `Abrir PC Turbo.bat`, ou rode:
   ```
   py -3 PC_Turbo_v6.py
   ```

Não há dependências além do Python: só a biblioteca padrão.

## Atualizações

O PC Turbo instalado procura versão nova sozinho ao abrir e se atualiza com um clique, conferindo o SHA-256 do arquivo antes de trocar. Como publicar uma versão nova está em [docs/PUBLICAR.md](docs/PUBLICAR.md).

## Testes

```
py -3 PC_Turbo_v6.py --self-test
```

Os testes não mudam nada no Windows.

## Gerar o .exe e o instalador

Dê dois cliques em `Gerar EXE v6.bat`. Ele roda os testes, gera `dist_v6\PC_Turbo_6.exe` com o [PyInstaller](https://pyinstaller.org), o `atualizacao.json` da atualização automática e o instalador `dist_v6\PC_Turbo_Setup_<versão>.exe` com o [Inno Setup](https://jrsoftware.org/isinfo.php). Se faltar um dos dois, o `.bat` instala só para o seu usuário na primeira vez.

## Para quem vai mexer no código

O mapa do código, as regras de segurança dos comandos e a atualização automática estão em [docs/ARQUITETURA.md](docs/ARQUITETURA.md). O que mudou em cada versão está no [CHANGELOG.md](CHANGELOG.md).

## Requisitos

- Windows 10 ou 11.
- Permissão de administrador para a maior parte das ações.
- winget (Instalador de Aplicativo, já vem no Windows) para a tela Programas.

## Licença

[MIT](LICENSE).
