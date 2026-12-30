# O que mudou no PC Turbo

## 6.7.8 — dezembro de 2026

**Correções**
- Programas instalados só para o seu usuário, como o Claude Code, agora atualizam e desinstalam.
- Atualizar vários programas não falha mais com o erro 0x8A150001 do winget.
- Quando o winget recusa uma atualização, o motivo aparece em português claro.

## 6.7.7 — dezembro de 2026

**Visual**
- As janelas do programa agora têm bordas arredondadas, como o aviso de atualização.

## 6.7.6 — dezembro de 2026

**Novidades**
- Na Limpeza, o botão Detalhes mostra o que será apagado, e cada pasta abre para ver dentro.

## 6.7.5 — dezembro de 2026

**Segurança**
- A limpeza personalizada não pode mais mirar pastas do sistema por um atalho de nome.

## 6.7.4 — dezembro de 2026

**Segurança**
- Os arquivos que o PC Turbo usa ao abrir ficam numa pasta que programas comuns não alteram.

## 6.7.3 — dezembro de 2026

**Segurança**
- A versão nova é conferida de novo antes de abrir. Se alguém mexeu no arquivo, ela não abre.
- O PC Turbo sem instalar não pode mais ser trocado por outro programa enquanto está aberto.
- Caminhos de rede vindos do registro não são mais abertos (ícones, Inicialização e Steam).
- Links deixados por outros programas não desviam mais o que o PC Turbo grava ou apaga.

## 6.7.2 — dezembro de 2026

**Novidades**
- Diagnóstico: aparelho USB não reconhecido tem o botão Resolver, com passo a passo.
- Diagnóstico: dá para ignorar um aviso de dispositivo e mostrar de novo depois.
- Drivers: diz quando o Windows não tem driver para uma peça e onde procurar.

## 6.7.1 — dezembro de 2026

**Novidades**
- O aviso de versão nova mostra o ícone do PC Turbo.
- As novidades do aviso não são mais cortadas no meio da frase.
- Novidades e Relatar problema ganharam o mesmo visual arredondado do aviso.
- Relatar problema pede o seu nome e não perde o texto se a janela for fechada.
- Relatar problema avisa que o serviço de entrega pode registrar o endereço IP.

## 6.7.0 — dezembro de 2026

**Novidades**
- Tela Sobre: a versão, quem criou e as novidades de cada versão.
- Relatar problema: escreva o que aconteceu e envie direto pelo programa.

## 6.6.5 — dezembro de 2026

**Correções**
- O botão "Registro" não sai mais cortado embaixo.
- Janela baixa: o rodapé do menu, com a versão e o aviso de administrador, aparece inteiro.

## 6.6.4 — dezembro de 2026

**Correções**
- Serviços: desfazer logo depois de desligar deixava o serviço (o SysMain, por exemplo) parado até reiniciar. Agora o programa espera ele terminar de parar e liga de novo.
- "Plano de energia máximo" leva junto o "Desafogar núcleos da CPU" que já estava aplicado. Antes ele voltava a aparecer como não aplicado.
- Windows Update: não mostra mais tamanhos impossíveis, como 104 GB.

## 6.6.3 — dezembro de 2026

**Novidades**
- Programas: enquanto atualiza, mostra quanto já baixou e quanto tempo falta, com a barra andando.

**Correções**
- Proteção contra vírus: dizia "atualizadas" sem conferir, e a tela continuava em "desatualizada". Agora confere a versão, tenta também direto da Microsoft e, se nada mudar, explica o motivo.
- Proteção contra vírus: em PC que nunca fez uma verificação, a leitura falhava.
- Programas: o que foi atualizado sai da lista na hora. Se o programa estava aberto e o Windows ainda mostra a versão antiga, aparece em "Falta fechar o programa", com um botão que termina a troca. O aviso some sozinho quando a versão muda.
- Desinstalar confere se o programa saiu mesmo. Instalar mostra "Instalado" no lugar do botão.
- Windows Update e Drivers: o que já foi instalado sai da lista e, se faltar reiniciar, a tela avisa.
- Drivers: o Diagnóstico e a Placa de vídeo leem de novo depois da troca.
- Início e Painel: espaço livre e programas que abrem com o Windows mudam logo depois de limpar, desinstalar ou desfazer.
- Serviços: ligar ou desligar também atualiza o ajuste em Otimizações.
- Rede: a medição antiga some depois do reparo.
- Programas da Store com serviço de fundo, como o ChatGPT: "Já fechei, terminar" também para esse serviço, que segurava a versão antiga mesmo com o programa fechado.
- Serviços: religar e desfazer valem na hora. Antes o Windows só percebia depois de reiniciar, e a impressão não voltava.
- "Desligar o SysMain" aplicava, por engano, o ajuste das teclas de acessibilidade no lugar de parte do seu.
- Mouse, animações e teclas de acessibilidade: valem na hora, sem sair da conta.
- Perfil multimídia: usa 10%, o menor valor que o Windows aceita. O 0 de antes era ignorado, por isso o ajuste pode aparecer para aplicar de novo.
- Drivers: sem internet, dizia "em dia". Agora avisa que não deu para pesquisar.
- Limpeza semanal: a tarefa agendada não tinha permissão para rodar sozinha.
- Restauração: ajuste revertido sai da conta de mudanças, e "Desfazer tudo" não chama de desfeito o que não tem volta.
- Ponto de restauração: só diz que criou depois de conferir.
- Desinstalar o PC Turbo apaga a pasta e a tarefa semanal; antes a pasta podia ficar.
- Inicialização abre sem travar a janela. O Painel não sugere mais ajuste do CS2 em PC sem o jogo.
- Acentos certos no nome do plano de energia.
- Jogos: jogo desfeito em Restauração não aparece mais com prioridade alta, e dá para remover ou aplicar de novo.

## 6.6.2 — dezembro de 2026

**Novidades**
- Restauração: execução que falhou, ficou pela metade ou foi interrompida ganhou um botão ao lado que explica o que aconteceu e o que fazer.

**Mudanças**
- As cores têm significado no programa inteiro: verde melhora, azul só olha, amarelo pede para pensar antes, vermelho é problema ou o que não dá para desfazer. O botão "Acelerar meu PC" ficou verde.
- Todas as telas: itens separados pelo cuidado que cada um pede, com o próximo passo no topo. Serviço que não existe no PC não aparece mais.
- Limpeza: um botão só para os temporários, com o total no topo. O cache de shaders começa desmarcado, porque apagar pode causar engasgos nos jogos.
- "Reparar o Windows" mudou de Restauração para Diagnóstico, junto dos outros consertos.
- Drivers e Programas procuram versões novas sozinhos ao abrir a tela, sem travar o resto do programa.
- Inicialização: separa o que pode desligar do que protege o PC, com um botão que desliga vários de uma vez.
- O programa abre na tela Início.
- Início reorganizado: a nota fica junto do botão "Acelerar meu PC", e os cartões ocupam a largura toda da janela.
- Início: a nota do PC agora é um anel que muda de cor (verde, amarelo ou vermelho) e diz em uma palavra se ela é boa.
- Painel: o topo agora tem quatro cartões (nota, processador, memória e disco). CPU e memória não aparecem mais duas vezes, e a nota é a mesma do Início.
- Painel: saíram o "Liberar memória do app", que só reduzia a memória do próprio PC Turbo, a comparação com a primeira abertura e o cartão "Estado da manutenção", que repetia números.
- Painel: a análise roda sozinha ao abrir e já mostra processador, placa de vídeo, memória e armazenamento. O botão "Verificar" saiu; para escolher ajustes, use "Revisar todas" em Ações recomendadas.

**Correções**
- Histórico: execução parcial ou cancelada aparecia com o nome em inglês.
- Janela "Detalhes" dos ajustes: textos longos não saem mais cortados nas bordas.

## 6.6.1 — dezembro de 2026

**Segurança**
- Limpeza: pasta trocada por um link não leva mais a limpeza para outro lugar do PC.
- Histórico de desfazer: só vale o que o próprio PC Turbo gravou. Um histórico deixado por outro programa é ignorado.
- Atualização: a versão nova precisa ter a assinatura de quem publica o PC Turbo, além do SHA-256.
- Programas do Windows, winget e PowerShell são abertos pelo caminho completo e conferidos antes.
- Relatórios e pastas abrem sem passar o administrador para o navegador.

**Mudanças**
- Quem atualiza direto da 6.3.0 ou mais antiga não consegue mais desfazer pelo PC Turbo o que foi mudado naquela época.

## 6.6.0 — dezembro de 2026

**Novidades**
- Placa de vídeo: tela nova no menu, que mostra os ajustes da marca do seu PC (NVIDIA, AMD ou Intel): telemetria, tarefas em segundo plano, gravação da NVIDIA, painel que abre sozinho e ULPS da AMD. Todos têm Reverter. Também corrige tela piscando (MPO), limpa o cache de sombreadores e reinicia o driver de vídeo. Dá para marcar vários ajustes e aplicar ou reverter de uma vez.
- O histórico de desfazer agora também guarda tarefas agendadas do Windows.
- Diagnóstico: "Consertos rápidos" para som que sumiu, Bluetooth que não conecta, Microsoft Store que não abre e Windows Update travado. Cada um explica o que faz e pergunta antes. "Impressão travada" agora fica junto deles.

**Mudanças**
- Sistema, Diagnóstico, Limpeza, Programas, Rede e Restauração: as seções ficam lado a lado, até 3 por linha conforme o tamanho da janela. Seção com lista de resultados usa a linha inteira, e textos e botões descem de linha em vez de cortar.
- Telas de cartões: a última linha se divide por igual e não deixa mais espaço vazio no canto.

**Correções**
- Placa de vídeo: o modo de desempenho máximo só aparece em placa NVIDIA (em AMD não fazia nada), e o agendamento por hardware só em placa que aceita.
- Telas com cartões lado a lado: cartão pequeno não estica mais até a altura do grande; os pequenos se empilham ao lado dele.
- Corrigido em janela pequena ou com texto aumentado: velocímetro e textos cortados no Início, nota e cartões cortados no Painel, e textos cortados em Serviços e Drivers.
- Corrigido: a janela podia travar quando a altura da tela ficava no limite de precisar da barra de rolagem.
- Menu lateral: em tela baixa (notebook de 768 px) o último item não fica mais cortado ao abrir.
- Inicialização: programas com espaço no caminho (OpenVPN, Lightshot) agora mostram o próprio ícone.

## 6.5.0 — dezembro de 2026

**Novidades**
- Limpeza: "Cache de navegadores e programas" encontra o cache de Chrome, Edge, Firefox, Brave, Opera, Vivaldi, Discord, Spotify, Teams, Steam, VS Code e outros, e mostra quanto cada um ocupa. Senhas, logins, histórico, favoritos e downloads não são tocados.
- "Ver arquivos" mostra cada arquivo antes de apagar. Desmarque um programa para ele ficar sempre de fora.
- Programa aberto aparece com a etiqueta "Aberto agora". Ao limpar, o PC Turbo pergunta se pode fechar esses programas e limpar tudo, ou limpar só os que já estão fechados.
- "Ver último recibo" mostra o que saiu, o que não saiu e o que foi pulado. Os 10 últimos ficam guardados.

**Correções**
- Ícones de programas não saem mais com as bordas cortadas (o do Chrome parecia quadrado) em Desinstalar um programa, Programas pesados agora e no cache de programas.

## 6.4.1 — dezembro de 2026

**Mudanças**
- Erros no disco (chkdsk): agora dá para escolher quais discos verificar. O disco do Windows já vem marcado.

## 6.4.0 — dezembro de 2026

**Novidades**
- Sistema: "Erros no disco (chkdsk)" procura erros no sistema de arquivos de cada disco com o PC em uso. Erro simples o Windows conserta na hora; quando precisa do disco livre, o botão "Consertar ao reiniciar" marca o conserto para o próximo reinício. Também aparece na busca (Ctrl+K).

## 6.3.4 — dezembro de 2026

**Mudanças**
- Inicialização e Serviços: as cores agora seguem o que é melhor para o PC. "Desativado" e o botão Desativar ficam em verde; "Ativado", "Rodando" e os botões Ativar/Reativar ficam em vermelho; Detalhes fica em cinza.

## 6.3.3 — dezembro de 2026

**Mudanças**
- Fechar a janela volta a fechar o PC Turbo de verdade: saiu o ícone que ficava perto do relógio.

## 6.3.2 — dezembro de 2026

**Correções**
- Ao mudar a instalação de pasta (e ao desinstalar), não aparece mais uma janela preta do cmd fazendo "ping": a espera para apagar a pasta antiga roda escondida.

## 6.3.1 — dezembro de 2026

**Segurança**
- O programa passa a ficar em Arquivos de Programas (antes em AppData): ali só administrador troca o .exe. Quem já tem o PC Turbo instalado é levado para lá sozinho na primeira vez que abrir esta versão (atalhos e Aplicativos acompanham).
- O histórico de desfazer foi para C:\ProgramData\PC Turbo, numa pasta que só administrador altera, e cada alteração anotada é assinada. Histórico mexido por fora é recusado: o Desfazer, o Reverter e a Restauração não gravam nada a partir dele.
- A atualização só baixa o .exe da página de versões do PC Turbo no GitHub.
- O pacote de suporte troca a sua pasta de usuário e o seu nome por marcadores antes de ir para outra pessoa.
- O instalador (PC_Turbo_Setup) instala em Arquivos de Programas e pede administrador; desinstalar também pede.

## 6.3.0 — dezembro de 2026

**Novidades**
- Botão "Reverter" nos ajustes aplicados: volta só aquele ajuste ao que era antes do PC Turbo, usando o histórico de desfazer. Aparece quando o histórico tem o valor de antes.
- Cores dos botões dos ajustes: Aplicar e Aplicar perfil em verde (fazer), Reverter com borda vermelha (desfazer), Detalhes em cinza (só ler).

**Correções**
- Ajuste já feito mostra a etiqueta verde "Aplicado" e some o botão Aplicar: o PC Turbo lê o estado de todos os ajustes ao abrir (antes só lia depois de Verificar), e o cartão se atualiza na hora.

## 6.2.9 — dezembro de 2026

**Correções**
- "Desafogar núcleos da CPU (Unpark)" e "Turbo Boost" continuavam com "Aplicar" depois de aplicados: a configuração é escondida no Windows e o texto do powercfg em português não era lido. Agora lê as escondidas e entende o texto em qualquer idioma.
- "Plano de energia máximo" aparece como aplicado quando o plano ativo é uma cópia do Desempenho Máximo feita por outro programa.

## 6.2.8 — dezembro de 2026

**Novidades**
- Início: velocímetro novo, minimalista, num disco em relevo e maior; o arco vermelho sobe até a nota ao abrir.
- Sistema: saúde e velocidade do disco num cartão só, com o botão "Verificar velocidade do disco" ao lado de "Verificar discos"; o ícone de disco agora é um HD.
- Cada otimização tem o ícone do que ela mexe: processador, placa de vídeo, memória, controle de Xbox, impressora, mouse, teclado, USB, mira do CS2, olho riscado na telemetria, lua na hibernação; a Saúde da bateria ganhou uma bateria e a Proteção contra vírus um escudo.
- Barra de busca com uma lupa 3D nova, de vidro, no lugar da lupa de traço.
- Painel: gráficos de CPU e memória com a área preenchida em degradê, brilho na linha e um ponto aceso no valor de agora.
- Mais 3D: logo laranja em relevo, medidor "otimizado" num disco, barras de CPU e RAM em tubo com ícones 3D, blocos de Serviços com faixa colorida, janela "Aplicando" com disco girando e relógio 3D, e um presente 3D no aviso de versão nova.
- Telas vazias com ícone e próximo passo; "carregando" com linhas que pulsam no lugar de só "Lendo…"; etiquetas de estado com visto ou ponto aceso; avisos com ícone 3D e botão Desfazer; Programas pesados com barrinha de uso; Painel com "Bom dia/Boa tarde/Boa noite", a data e um resumo em etiquetas.
- Busca: janela arredondada com borda, lupa 3D e os mesmos ícones do menu lateral; ajustes e seções aparecem com o ícone 3D do que mexem.
- Ícone perto do relógio: fechar a janela deixa o PC Turbo ali; clique abre, botão direito tem Liberar memória, Limpar temporários e Sair.
- Limpeza automática (tela Limpeza): os temporários são apagados sozinhos toda segunda pelo Agendador do Windows; se o PC estava desligado, roda ao abrir o PC Turbo, e um aviso mostra quanto liberou.
- Início: gráfico "Nota nos últimos dias" (até 30 dias) ao lado do velocímetro.
- Botão Desfazer no aviso ao desativar serviços e na janela de resultado de qualquer otimização; ícones novos em Relatório e suporte (documento), Arquivos duplicados (cópias) e PC Turbo neste PC (logo); busca com o item escolhido em destaque arredondado; "carregando" pulsando também em Rede, Relatório e Backup.

## 6.2.5 — dezembro de 2026

**Novidades**
- Menu lateral com ícones 3D coloridos, uma cor para cada tela (os originais em 256 px ficam na pasta `icones`).
- Os ícones de dentro das telas também ficaram 3D, no mesmo padrão do menu: seções, cartões do Painel (processador, placa de vídeo, memória, disco), dispositivos, drivers e ações recomendadas.
- Aviso de versão nova ao abrir: um cartão arredondado no meio da tela mostra a versão que você tem, a nova, o que mudou e o botão "Instalar agora".
- Psicologia das cores nos botões: vermelho para a ação principal e para o que apaga ou desliga; verde para o que devolve ou conclui (Reativar, Ativar, Restaurar, Criar ponto de restauração, Atualizar o PC Turbo); azul para o que só lê (Verificar, Procurar, Testar, Analisar, Gerar relatório).
- Serviços: três blocos no topo da tela. Sempre: quantos serviços do Windows estão rodando agora. Depois de desativar serviços pelo PC Turbo: quantos rodavam antes e quantos a menos (ex.: 122 antes, 115 agora, −7). Antes disso: quantos do catálogo já estão desligados.

## 6.2.4 — dezembro de 2026

**Projeto**
- Segurança: `.gitignore` bloqueia `.env`, chaves e certificados; o teste automático do GitHub roda com permissão só de leitura.

**Correções**
- Painel: depois de abrir a tela Início, o botão Verificar não analisava o hardware, e Processador, Placa de vídeo, Memória, Armazenamento e Sistema ficavam em "Clique em Verificar". Agora a análise sempre roda antes da revisão.

## 6.2.3 — dezembro de 2026

**Novidades**
- Atualizações do Windows: o tamanho de cada uma fica numa pílula com borda laranja, em MB ou GB (1521 MB vira 1.5 GB).
- Programas: depois de atualizar, aparece um cartão com cada programa, o ícone e a versão para a qual ele foi atualizado. O que não atualizou aparece com o motivo, no lugar da janela de aviso.
- O cartão "Atualizando…" mostra o tamanho do download de cada programa (ex.: 185.5 MB), perguntado ao site do instalador antes de baixar.
- O cartão "Atualizando…" mostra há quanto tempo está rodando, para ficar claro que não travou quando um programa grande demora.

## 6.2.2 — dezembro de 2026

**Visual (polimento geral)**
- Cabeçalhos iguais em todas as telas: o Início ganhou título e subtítulo como as outras, e o "Modo avançado / Voltar ao modo simples" virou botão.
- Cartões acendem numa cor só (vermelho) ao passar o mouse, em vez de azul, verde, amarelo ou vermelho dependendo do cartão.
- Nenhum texto abaixo de 9 pt; etiquetas (Seguro, Avançado, Reversível, Desativado...) no mesmo formato de pílula.
- Cartões já aplicados não mostram mais o botão apagado "✓ Aplicado" repetindo a etiqueta.
- Limpeza: marcadores verdes com certinho, iguais aos das outras telas.
- Programas pesados: linha vazia não mostra botão Fechar.
- A barrinha de progresso de baixo só aparece durante uma tarefa.
- Drivers: aviso com ícone antes da primeira pesquisa. Jogos: estrela de favorito desenhada, maior e mais nítida.

## 6.2.1 — dezembro de 2026

**Visual**
- Botões secundários (Procurar, Verificar, Mostrar, Detalhes, Gerenciador de Dispositivos...) ganharam cor: fundo vinho, borda vermelha e texto branco, fáceis de achar em todas as telas. Remover e Fechar ficaram em vermelho escuro com borda; Cancelar e Fechar janela, neutros com borda clara.
- Dois botões secundários na mesma linha não ficam mais iguais: o segundo (ex.: "Gerenciador de Dispositivos" ao lado de "Verificar de novo") fica neutro com borda clara.
- Windows Update: "Instalar selecionadas" fica verde quando há atualização marcada, igual ao "Atualizar selecionados" de Programas.

## 6.2.0 — dezembro de 2026

**Novidades**
- Avisos ao abrir: o PC Turbo confere sozinho a saúde dos discos, o espaço livre (menos de 10% em algum disco) e o Microsoft Defender (proteção desligada ou definições com mais de 7 dias). O que piorou aparece num aviso e acende a bolinha verde da tela certa no menu: Sistema, Limpeza ou Diagnóstico.

## 6.1.9 — dezembro de 2026

**Novidades**
- Painel: "Programas pesados agora" mostra os 5 programas que mais usam o processador e os 5 que mais usam a memória, com o ícone de cada um, atualizando a cada 3 segundos. O botão Fechar encerra o programa (pede confirmação); partes do Windows e do antivírus não têm o botão.
- Depois de atualizar, o PC Turbo abre uma janela com as novidades da versão nova.

## 6.1.8 — dezembro de 2026

**Projeto**
- Testes automáticos no GitHub (Actions): a cada push, um Windows do GitHub compila os arquivos e roda os testes seguros. Se algo quebrar, o commit fica com um X vermelho e o GitHub avisa por e-mail.

**Novidades**
- Ao aplicar algo, um cartão aparece no meio da tela com o que está sendo feito, o passo atual e a barra de progresso, e some sozinho no fim. Vale para otimizações e perfis, limpeza, atualizar programas, instalar drivers, preparar jogo e reparar o Windows.

**Correções**
- Instalação de driver com erro deixava a barra de status presa; agora ela volta para "Pronto.".

## 6.1.7 — dezembro de 2026

**Novidades**
- Bolinha verde no menu lateral, como a de mensagem nova do WhatsApp: aparece em Restauração quando há versão nova do PC Turbo e some quando você abre a tela.

## 6.1.6 — dezembro de 2026

**Correções**
- Saúde dos discos: além do estado do Windows (que só acusa falha com o disco quase morto), o PC Turbo agora lê o SMART do próprio disco, como o CrystalDiskInfo. Em SSD e HD SATA: setores realocados, pendentes e ilegíveis (Atenção), indicador que passou do limite e aviso de falha do disco (Com problema). Em SSD NVMe: aviso crítico, área reserva, erros de mídia, temperatura, desgaste e horas ligado.

## 6.1.5 — dezembro de 2026

**Visual**
- Marcadores das janelas de revisão (perfis prontos, perfil CS2, otimizar com 1 clique, ações recomendadas e "Criar ponto de restauração") trocados pelo marcador verde com certinho, igual ao da tela Programas. Clicar no texto também marca.
- A barra de título do Windows abria branca e só ficava escura depois de clicar em outra janela. Agora ela já abre escura.

## 6.1.4 — dezembro de 2026

**Visual**
- Programas: o botão "Atualizar selecionados" fica verde quando há pelo menos um programa marcado, e volta ao cinza quando nenhum está marcado.

## 6.1.3 — dezembro de 2026

**Correções**
- Atualizando a partir da 6.1.0 ou 6.1.1, a versão nova ainda podia falhar ao abrir sozinha (`auto.tcl` não encontrado). Agora, quando é aberta logo depois de uma atualização, ela sempre se reabre uma vez do zero, sem depender da pasta temporária da versão antiga.

## 6.1.2 — dezembro de 2026

**Correções**
- Depois de atualizar pelo próprio programa, a versão nova não abria ("O PC Turbo não conseguiu abrir": `Can't find a usable init.tcl`). Ela herdava a pasta temporária da versão antiga, que é apagada quando a antiga fecha. Agora a cópia nova abre limpa, e, se mesmo assim abrir com a pasta antiga, ela se reabre sozinha.

## 6.1.1 — dezembro de 2026

**Correções**
- Atualizar e instalar programas falhava com o erro 0x8A15005E ("O certificado do servidor não correspondeu…") em PCs com antivírus ou proxy que inspeciona HTTPS. O PC Turbo agora pede ao winget só a origem de onde o programa vem, sem consultar a Microsoft Store à toa, e explica o erro em português quando ele acontece.

## 6.1.0 — dezembro de 2026

**Novo**
- **Reparar o Windows** (Restauração): roda DISM /RestoreHealth e SFC /scannow, cria um ponto de restauração antes e diz o resultado em português.
- **Busca (Ctrl+K)** na barra lateral: acha telas, ajustes, serviços e ações, sem acento, com erro de digitação e por sinônimo.
- **Saúde dos discos** (Sistema): estado, tipo, temperatura e desgaste de cada SSD/HD.
- **Programas desatualizados** (Programas): lista pelo winget, com caixinhas para escolher e os botões Atualizar selecionados e Atualizar todos.
- **Histórico neste PC** (Início): espaço liberado nas limpezas, mudanças anotadas e quantas dá para desfazer.
- **Tema**: só escuro (sem tema claro); alto contraste do Windows; tamanho do texto do Windows (até 150%); barra de título no mesmo tema.
- **Rede**: Testar a conexão (roteador, internet, perda de pacotes, DNS e download) e Reparar a rede (Winsock, TCP/IP e DNS).
- **Impressão travada** (Diagnóstico): mostra a fila de cada impressora e destrava a fila presa.
- **Perfis prontos** (Otimizações): Jogos, Trabalho e PC fraco, com revisão antes de aplicar.
- **Saúde da bateria** (Sistema): capacidade atual x original e ciclos de carga, para notebooks.
- **Velocidade do disco** (Sistema): leitura e gravação de verdade, sem o cache do Windows, em cada disco fixo.
- **O .exe sempre abre como Administrador**: o Windows pede a permissão ao abrir.
- **Instalador** `PC_Turbo_Setup_<versão>.exe` (Inno Setup), gerado junto pelo Gerar EXE v6.bat: instala para o usuário atual, atalho no Menu Iniciar (e na Área de Trabalho, se quiser) e desinstalar por Configurações > Aplicativos.
- **Teclado**: Tab chega no menu, na busca, nos botões, nas caixinhas e nos cartões; Enter ou Espaço acionam; a página rola até o item.

- **Diagnóstico** (tela nova): dispositivos com problema, proteção contra vírus (Microsoft Defender, com verificação rápida e atualizar definições), atualizações do Windows para escolher e instalar, relatório do PC em HTML e pacote de suporte.
- **Programas** (tela nova): programas desatualizados, instalar e desinstalar pelo winget, e backup antes de formatar (programas, Wi-Fi, impressoras e unidades de rede).
- **Limpeza:** o que ocupa espaço na sua pasta e arquivos duplicados (as cópias vão para a Lixeira; uma de cada grupo sempre fica).
- **Atualização automática** ligada às Releases do GitHub: o `Gerar EXE v6.bat` gera o `atualizacao.json` e o programa instalado se atualiza sozinho (ver `docs/PUBLICAR.md`).

**Visual**
- Um destaque só: o vermelho do Acelerar (o roxo saiu do menu e dos realces).
- Ícones de traço iguais em todas as telas, inclusive Painel, menu (Jogos, Restauração) e um ícone por tipo de driver.
- Cartões que levam a outra tela têm uma seta no canto.
- Bordas arredondadas no popup de verificação; tela Início com o velocímetro no centro e o resumo ao lado.
- O programa abre direto no Painel.
- Menu lateral em cartões arredondados discretos, com zoom ao passar o mouse; caixa Buscar com cantos lisos.
- Jogos em cartões separados, com o ícone de verdade do jogo; ícones reais dos programas também nas listas de atualizar e desinstalar (inclusive apps da Microsoft Store).
- Troca de tela sem piscar: a página nova é montada escondida e aparece com uma dissolução de 0,3 s.

**Correções**
- A roda do mouse parava em cima de listas.
- Com a janela estreita, títulos e botões dos cartões novos eram cortados.
- Os ícones de driver eram sempre genéricos (o Windows manda a classe em maiúsculas).
- A tela voltava para o topo e piscava quando um resultado chegava (Verificar, Procurar, caixinhas).
- Com a janela baixa, os últimos itens do menu sumiam; agora os itens encolhem para caber.
- O teste de velocidade falhava com erro 403 e não usava o proxy e os certificados do Windows.
- Drivers: a lista ligava atualizações a aparelhos pelo nome do fabricante (o "Intel Processor" recebia o pacote do chipset e voltava depois de instalado). Agora cada atualização do Windows Update aparece uma vez, ligada ao aparelho pelo ID de hardware, sem pacotes mais antigos que o driver instalado.
- Drivers: instalar dava erro 0x80240004 (a lista de atualizações não era montada).
- Nomes muito longos em Inicialização quebravam em três linhas.
- Em telas mais baixas, as janelas (como Verificação concluída) saíam da tela e os botões Cancelar/Continuar sumiam.
- Atualizar programas: o motivo de cada falha aparece em português; tenta de novo quando outra instalação está rodando; não tenta atualizar o Python que está rodando o PC Turbo.
- Botão Desativar (Serviços e Inicialização) e "Mostrar os outros" (Programas) agora têm cor.

**Por dentro**
- O código saiu de um arquivo só (7.400 linhas) para o pacote `pcturbo/`, um módulo por assunto. Mapa em `docs/ARQUITETURA.md`.
- 137 testes seguros (`PC_Turbo_v6.py --self-test`), rodados antes de gerar o .exe.

**Removido**
- Tema claro (o programa é só escuro).
- Telas "Personalizar" e "Ferramentas do Windows", que tinham saído do menu e não podiam ser abertas, e o código que só elas usavam.

## Versões anteriores

### Novidade 6.0.0 — feito para quem não entende de computador
- Tela inicial nova com uma nota de velocidade (0–100) e um único botão "Acelerar meu PC".
- O botão agora também desliga a economia de energia do USB; em PC de mesa,
  ativa energia máxima e libera os núcleos da CPU. Continua só com ajustes seguros e reversíveis.
- Resultado mostra a nota antes e depois.
- Todas as telas antigas continuam no "Modo avançado".
- Visual novo: paleta mais profunda, ícones uniformes e Painel sem blocos repetidos.

### Correções 4.8.1
- Inicialização: "Desativar" agora realmente impede o item de iniciar (StartupApproved, o mesmo
  mecanismo do Gerenciador de Tarefas). Antes só renomeava o valor em Run, que o Windows ainda executava.
  Itens "Disabled_X" criados por versões anteriores são migrados automaticamente (reversível no histórico).
- Serviços: leitura de estado independente do idioma do Windows (pt-BR mostrava tudo como parado/indefinido)
  e uma única consulta `sc query` por página em vez de uma por serviço.
- Drivers: data do driver instalado (formato do PowerShell 5.1) e "Atualizar todos" sem instalar o mesmo pacote duas vezes.
- Resultado das operações: agora mostra o motivo quando um ajuste falha.
- Limpeza: nunca apaga a pasta do próprio programa (_MEI do PyInstaller) nem usa caminhos relativos;
  "Limpeza profunda" não esvazia mais a Lixeira (era irreversível e acontecia dentro do Perfil CS2 de um clique).
- Elevação (UAC): caminho absoluto, pasta de trabalho correta, sem console e sem repassar o .exe como argumento.
- Ponto de restauração: a unidade agora é passada ao PowerShell com uma única barra invertida (antes eram duas).
- Assinatura digital: caminho com aspas simples não quebra mais o PowerShell (-LiteralPath + escape).
- Histórico: primeira execução não registra "journal corrompido"; jogo com falha parcial é desfeito.
- Rolagem com touchpad de precisão; remoção de código morto.

### Novidade 4.9.0 — tela "Personalizar" (sem mexer no código)
- Nome do programa, contato de suporte e cor de destaque; ocultar ajustes/serviços; montar o Perfil CS2;
  editar opções de inicialização e autoexec do CS2; escolher pastas de limpeza (com travas de segurança);
  exportar/importar/restaurar. Tudo validado e salvo em personalizacao.json (pasta de dados do programa).
- Botão "Reiniciar agora" para aplicar as mudanças de identidade/ajustes/serviços/pastas.

### Novidade 5.1.0 — Ferramentas do Windows
- Tarefas agendadas: listar, ativar, desativar, iniciar, parar e excluir com confirmação.
- AppX/bloatware: escanear pacotes do usuário e remover somente o pacote selecionado.
- Limpeza detalhada: temporários, miniaturas, relatórios de erro e cache de shaders, com cálculo de espaço.
- Nova interface visual "Ferramentas", sem comandos ocultos e com ações irreversíveis claramente avisadas.

### Correções 4.8.3
- Saída de comandos decodificada com detecção de UTF-16 (o sfc.exe escreve assim e o log ficava ilegível).
- Inicialização: inclui programas de 32 bits (HKLM\\...\\WOW6432Node\\...\\Run), antes invisíveis.

### Correções 4.8.2
- Erros inesperados (interface ou threads) agora vão para o log com traceback e o usuário recebe um aviso
  claro, em vez de o programa falhar em silêncio.
- Instância única: abrir o programa duas vezes não corrompe mais o histórico de alterações.
- Fechar durante uma operação pede confirmação.
- PowerShell: saída lida em UTF-8 (acentos em nomes de usuário/dispositivos) e comandos sem stdin herdado.
- "Liberar RAM" renomeado e com mensagem honesta: só reduz a memória do próprio app; a variação de RAM
  livre do Windows pode vir de outros programas.

### Melhorias 4.0
- Switch/chave removida dos cards (Aplicar já resolve); seleção removida.
- Bug das telas apagadas corrigido (fade duplo sobre a mesma grade).
- Botões grandes com largura automática (nada mais vaza do card).
- Painel mostra CPU% e RAM% ao vivo + baseline da primeira abertura.
- Drivers mostra SOMENTE os que têm atualização disponível.
- Ações do painel principal ganharam destaque, hover e animação.
- Otimizações agora atualizam o estado visual imediatamente após aplicar.
- Hibernação possui validação persistente para aparecer como aplicada.
- Toasts agora removem o próprio host quando ficam sem conteúdo — sem caixa vazia persistente.
