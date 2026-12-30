# Como publicar uma versão nova

O PC Turbo instalado procura versão nova sozinho ao abrir. Ele lê o arquivo `atualizacao.json` da versão mais recente em **Releases** do GitHub, baixa o `PC_Turbo_6.exe` dessa versão, confere o SHA-256 e troca o programa. Para isso funcionar, o repositório precisa ser **público**.

## Passo a passo

1. **Mude o número da versão** em `pcturbo/core.py`, na linha `VERSION = "6.1.0"`. Ela precisa ser maior que a anterior (por exemplo `6.1.1` ou `6.2.0`).
2. **Anote o que mudou** no `CHANGELOG.md`, numa seção nova no topo.
3. **Gere os arquivos:** dê dois cliques em `Gerar EXE v6.bat`. No fim, a pasta `dist_v6` tem:
   - `PC_Turbo_6.exe`: o programa;
   - `PC_Turbo_Setup.exe`: o instalador, para quem ainda não tem;
   - `atualizacao.json`: o arquivo que a atualização automática lê.
4. **Envie o código:** no GitHub Desktop, escreva um resumo, clique em **Commit to main** e depois em **Push origin**.
5. **Confira os testes:** no GitHub, na aba **Actions**, espere o teste do seu commit terminar. Com o certinho verde, siga. Com o X vermelho, clique nele para ver qual teste falhou e não publique a versão.
6. **Crie a versão no GitHub:** no site do repositório, clique em **Releases > Draft a new release**.
   - Em **Choose a tag**, digite `v` + a versão, igual à do `core.py` (por exemplo `v6.2.0`), e clique em **Create new tag**.
   - No título, `PC Turbo 6.2.0`. Na descrição, cole a parte nova do `CHANGELOG.md`.
   - Arraste os **três arquivos** da pasta `dist_v6`. Os nomes têm que ficar exatamente como estão. O botão de baixar da página do projeto aponta para o `PC_Turbo_Setup.exe` da última versão: sem ele, o botão dá erro.
   - Deixe marcado **Set as the latest release** e clique em **Publish release**.

Pronto: quem tem o PC Turbo instalado recebe o aviso "Versão nova disponível" na próxima vez que abrir, e atualiza em **Restauração > PC Turbo neste PC > Atualizar**.

## A chave de assinatura

Desde a 6.6.1, o PC Turbo instalado só aceita uma versão nova se o `atualizacao.json` tiver a sua assinatura. Assim, quem invadir a conta do GitHub não consegue mandar uma versão falsa para quem já instalou.

- **Na primeira vez**, o `Gerar EXE v6.bat` cria a chave em `C:\Users\<você>\PC Turbo - chave de atualizacao` e grava a parte pública em `pcturbo/update_key.py`. Envie esse arquivo no commit: ele é público mesmo.
- **Copie a pasta da chave para um pendrive.** Se ela se perder, quem já instalou não atualiza mais sozinho e precisa baixar o instalador à mão.
- **Proteja a chave deste PC** depois de ter a cópia no pendrive: `py -3 tools\gerar_atualizacao.py --proteger`. Ela passa a abrir só no seu usuário do Windows neste PC (`chave-privada.protegida`), e a em texto puro sai daqui. A do pendrive continua em texto puro: guarde bem, porque é a única que serve em outro PC.
- **Nunca** ponha a chave no GitHub, na nuvem ou numa conversa.
- **PC novo ou formatado:** copie a pasta do pendrive para o mesmo lugar antes de gerar e rode o `--proteger` de novo. Sem ela, o `.bat` para e avisa.
- **Verificação em duas etapas:** deixe ligada no GitHub, em Settings > Password and authentication.

## Cuidados

- **A tag precisa bater com a versão** do `core.py`: o `atualizacao.json` aponta para `releases/download/v<versão>/PC_Turbo_6.exe`.
- **Não troque o `.exe` de uma versão já publicada** sem gerar o `atualizacao.json` de novo: o SHA-256 deixa de conferir, e a atualização é recusada (de propósito).
- **Primeira instalação:** quem ainda não tem o PC Turbo baixa o `PC_Turbo_Setup.exe` em Releases. A partir daí, as atualizações chegam sozinhas.
- **Aviso do Windows:** o .exe não tem assinatura digital. Na primeira vez, o Windows pode mostrar "O Windows protegeu o computador": clique em **Mais informações > Executar assim mesmo**.
