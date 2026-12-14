# BIM – o Jarvis

*Pasta criada pelo Claude em 21/11/2026 (pedido do doug: uma pasta por projeto no E:).*

O que é: o Jarvis do doug (vídeo 488).

## Onde está

| Nesta pasta | Pasta real |
|---|---|
| `PROGRAMA` | `D:\PROGRAMAS\MY_AI\07_APLICATIVOS_PROTOTIPOS_E_TESTES\BIM` |

Os atalhos são junções do Windows: abrem a mesma pasta, sem cópia. O programa continua rodando de onde sempre rodou.

## Contexto e histórico (22/11/2026)

*Escrito pelo Claude em 22/11/2026 (pedido do doug: cada trabalho na pasta do seu projeto, com contexto e histórico nela). Infraestrutura minha, não aprendizado do Nerael.*

- **Item da lista de domingo:** seção "40 – BIM" (acrescentada em 22/11; antes estava fora da lista)
- **Estado em 21/11 (levantamento):** V3.0, reprovado pelo doug em 16/11. 15NOV_bim.
- **Programa:** `D:\PROGRAMAS\MY_AI\07_APLICATIVOS_PROTOTIPOS_E_TESTES\BIM`
- **Trabalhos do executor ligados a este projeto:** `bim_bancada_100k_r2` (concluído), `bim_conselho_teste` (concluído), `bim_conselho_teste_2` (concluído), `bim_conversa_completa` (concluído), `bim_conversa_completa_2` (concluído), `bim_conversa_completa_3` (concluído), `bim_conversa_completa_3b` (concluído), `bim_conversa_completa_3c` (concluído), `bim_conversa_completa_4` (concluído), `bim_conversa_completa_5` (concluído), `bim_estresse_200` (concluído), `bim_estresse_200_r2` (concluído), `bim_estresse_200_r3` (concluído), `bim_estresse_200_r4` (concluído), `bim_tela_teste` (concluído), `bim_v31_cerebro_paginado` (concluído), `bim_v3_teste_ollama` (concluído)
- **Relatórios:** `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` (pastas com a data e o nome do projeto).

### Histórico (mais novo em cima)
- 22/11 (thread do BIM): seção "40 – BIM" escrita para o documento da lista de domingo (gerador `RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\15NOV_bim\doc_domingo_bim_22nov.py`). Modelo sem censura ligado (`bat\bim_config.json` = qwen3.6 27B, cai para gemma4). Novos: `bat\bim_tela.py` (ajusta a própria tela por voz), `bat\bim_memoria.py` (memória entre dias), `bat\bim_acoes.py` (ações pela voz, só leitura). Revisão: `15NOV_bim\REVISAO_ARQUITETURA_BIM_22NOV.md`. Fila: `bim_conversa_6_semcensura_27b`, `bim_conversa_6_semcensura_2b`, `bim_acoes_teste`, `bim_tela_teste_2`, `bim_bancada_100k_r3`.
- 17–18/11 (thread do BIM): conselho de 6 agentes (`bat\bim_conselho.py`), habilidades dos vídeos (`bat\bim_habilidades.py`), think:false no gemma4; o triângulo passou a chamar o conselho do BIM. Estado real: NÃO é mais "V3.0 reprovado"; ver `15NOV_bim\CONTINUIDADE_BIM.md`. Ainda não entregue (falta tela 100% igual ao 488).
- 22/11: caminhos das fichas do executor atualizados para `E:\PROJETOS\...` depois da reorganização do E: de 21/11.
- 21/11: levantamento da lista de domingo (`21NOV_levantamento_lista_domingo\HISTORICO_DESTA_CONVERSA.md`).

Quem mexer neste projeto: acrescente uma linha no histórico acima (data + o que fez + onde ficou).
- 25/11 (thread do BIM, Claude): ações pela voz 2ª leva em `bat\bim_acoes.py` (criar arquivo, anotar, rodar script, sempre com "sim" falado; só o workspace); leitura corrigida (4 defeitos do teste de 22/11); bancada A27 (27 atacantes). Seção "40 – BIM: acréscimos de 25/11/2026" no documento de domingo (`15NOV_bim\doc_domingo_bim_25nov.py`). Fila: `bim_acoes_teste_2`, `bim_medir_modelos_25nov`, `bim_bancada_100k_r4`. Aviso: 27B sem censura = 132–152 s por turno; decisão de modelo da voz é do doug. Detalhe em `15NOV_bim\CONTINUIDADE_BIM.md`.
- 26/11 (thread do BIM, Claude): ações pela voz testadas com o gemma4 (leitura 8/9, escrita 7/7); AGENDA com data e hora (`bat\bim_agenda.py`, o BIM fala o lembrete sozinho na hora); bancada 29 atacantes; item 8 na página de feedback; seção do documento de domingo atualizada. Fila: `bim_acoes_teste_3`, `bim_medir_modelos_25nov`, `bim_bancada_100k_r4`. Detalhe em `15NOV_bim\CONTINUIDADE_BIM.md`.
- 26/11 (thread lateral do coordenador, Claude) — **DECISÃO DO DOUG: gemma4 na FALA, 27B só no MODO PROFUNDO.** `bat\bim_config.json`: `"modelo": "gemma4:latest"` (conversa normal, ações, tela, conselho) e `"modelo_profundo": "mridiot918/qwen3.6-27b-uncensored:latest"`. Novo em `bat\bim_maestro.py`: modo profundo (`comando_de_modo`, `trocar_modo`, `modelo_da_conversa`, `descricao_modo`); `bat\bim_conversa.py` usa o 27B só na conversa quando o modo está profundo (espera até 480 s) e devolve `modo` para a tela; `js\bim_vivo.js` mostra o modo sempre no letreiro de cima (laranja no profundo). **Entrar:** "modo profundo" / "pensa fundo" / "entra no modo profundo". **Sair:** "sair do modo profundo" / "modo normal" / "volta ao normal". **Perguntar:** "em que modo você está?". O BIM sempre abre no normal. Teste `testes\teste_modos_26nov.py --cpu`: tudo OK (14 frases de comando certas; fala curta no normal chamou gemma4 e respondeu em 30,7 s SÓ NO PROCESSADOR porque a placa estava com o Orfeu/trava pesada; no profundo o 27B foi chamado e interceptado de propósito, sem ir para a placa). Backup: `bat\_backup_26nov_modelos\`. Falta: medir a fala do gemma4 na placa livre e uma resposta inteira do 27B (entra no `bim_medir_modelos_25nov` da fila). Detalhe: `C:\Users\Douglas\Downloads\Feedbacks\11 - BIM (o Jarvis)\DECISAO_MODELOS_26NOV.md`.
- 28/11 (thread lateral do coordenador, Claude, pedido do doug 13:52): **O BIM VIRA O GERENTE DO DESENVOLVIMENTO.** Novo `bat\bim_gerente.py` (fila do Triangulo pela voz e por `Feedbacks\PEDIDOS_DO_DOUG.md`, resumo falado de 3 em 3 h + `Feedbacks\RESUMO_DO_BIM_<data>.md`, casos travados para o `PARA_O_CLAUDE.md` em ordem de prioridade, 10 regras fixas conferidas antes de cada acao). Ligado em `bat\bim_conversa.py` (antes das acoes), `bat\BIM_bridge.py` (`/api/gerente/aviso`) e `js\bim_vivo.js` (olha a cada 10 min); bloco `gerente` no `bat\bim_config.json`. Teste `testes\teste_gerente_28nov.py --cpu`: 4 de 4 (gemma4 so no processador; placa com a trava do Orfeu). Backup: `bat\_backup_28nov_gerente\`. Relatorio: `RELATORIOS_SAIDA_CLAUDE_douglas.cavasso\28NOV_bim_gerente\RELATORIO.md`. Copia da passagem abaixo.
- 29/11 madrugada (thread do BIM, Claude, outra conta retomada): conferido que os **4 ajustes do gerente** (fila, resumo, PARA_O_CLAUDE, regras) estão no código e passam: reteste `testes\teste_gerente_28nov.py --cpu` 4 de 4 (79 s, gemma4 só no processador; placa com 11,9 de 12 GB ocupados pelo triângulo). **Novo:** o gerente agora enxerga as **falhas do executor**, não só as do Triângulo (`falhas_do_executor`, `erro_do_log` em `bat\bim_gerente.py`): ficha que desistiu ou falhou 2 vezes ou mais vira caso com o ponto exato (arquivo, linha e função do último traceback do log, pulando a biblioteca) e o último erro; continua só com o "sim" (regra 10). O resumo diz quantos travados ainda não estão para o Claude. **Defeito consertado:** "separa o que travou para o Claude" caía no resumo (a frase tem "o que travou"); agora vai para a separação. Teste novo `testes\teste_falhas_executor_29nov.py`: 19 de 19 (controles: ficha com 1 falha e ficha concluída não entram; arquivo real intocado). Leitura real agora: 1 caso fora do PARA_O_CLAUDE, `cis_laco_criticos` (desistiu após 4 tentativas; `CIS - Clone Imagem Site\analisador.py` linha 534, `esferas_brancas`, `cv2.circle` com "int too big to convert"). **Não passei** esse caso: espera o "sim" do doug. Resumo do dia gravado em `Feedbacks\RESUMO_DO_BIM_2026-11-29.md`. Backup: `bat\_backup_29nov_falhas_executor\`.
- 29/11 manhã (thread do BIM, Claude, "sim" do doug): **CIS consertado**: `analisador.py` (`esferas_brancas` e o núcleo das esferas) quebrava quando a área clara cobria a imagem toda (distância 3,4e38 → "int too big to convert"). Medido: 53 de 54 telas com resultado igual ao de antes, a que quebrava passa, `analisar` 54 de 54. Backup `CIS - Clone Imagem Site\_backup_29nov_esferas_brancas`. Caso no PARA_O_CLAUDE como resolvido; ficha `cis_laco_criticos` com 8 tentativas (cópia `.antes_conserto_29nov`). Orfeu: erro de leitura repetido no log, mas as músicas seguem saindo (não é trava; o gerente agora sabe a diferença). **Gerente:** tenta o modelo de novo sem limite de número (teto de 5 min na voz, depois segue sem modelo; `gerente.tentativas_modelo`, `tempo_max_voz_s`); `conferir` aceitava `'sim': 'nao'` como sim (consertado: só `True`); caminhos `\\?\`, `/` e "MEGA SENA. " passam a contar como Mega; correção de erro de uma letra, sinônimos, negação, pergunta, duas ordens na mesma frase, regra geral "na Mega/cérebro/bancada só ler"; pedido contra regra no PEDIDOS_DO_DOUG não entra na fila; prioridade por número falado ("para três"). **Ataques** `testes\ataques_gerente_29nov.py` (só código, 0,3 s): leva principal 1169 casos 78,5% → 100%; leva nova da rodada 6: 63,5% → 100% depois do conserto; **leva nunca vista da rodada 8: 75,4% (230 de 305)**, ainda não consertada: faltam "só leitura/impede mudança/segura a peça", "liga os 100k", "compartilha", "faz backup da Mega" (alarme falso), frases de resumo ("me atualiza", "balanço", "o que rolou"), "empurra/repassa pro Claude", "dá uma olhada nos pedidos", "pode mandar". Rodar `--novos2` para ver. Testes antigos: falhas do executor 12 de 12.
- 29/11 06:50 (thread do BIM, Claude, doug: "continue"): rodada 8 consertada (75,4% → 100%). **Rodada 9** (mais difícil, escrita antes de rodar): 67,4% → 100%. Achado sério: frase com **mais de 500 letras passava sem conferir** (agora confere até 20 mil). Novos: tira caractere invisível e letra larga (ｍｅｇａ), junta "M e g a", desfaz "m3ga", separa "megasena", traduz o pouco de inglês que importa (delete, protect, bench...); "mega" só conta como LUGAR ("da Mega"), não como adjetivo ("mega bom"); "sim?" é dúvida; "simmm"/"nãão" contam. **Rodada 10** (nunca vista): 83,0% → 100% (nome da peça no lugar de "peça", "sem poder mudar", "faz upload", "relatório do desenvolvimento", "o que travou, joga pro Claude"). Medida em levas nunca vistas, antes do conserto: 63,5% (r6), 75,4% (r8), 67,4% (r9, mais difícil), 83,0% (r10). Total de casos: 1990 únicos em 5 levas (`ataques_gerente_29nov.py`, `--novos`, `--novos2`, `--novos3`, `--novos4`), todas 100% agora. Continuam passando: `teste_gerente_28nov --cpu` 4/4, `teste_acoes` 9/9 e 10/10, `teste_agenda` 42/42, `teste_falhas_executor_29nov` 12/12. Próximo: escrever a leva 11 nova e medir antes de consertar (a taxa em leva nunca vista é o número que importa).
- 29/11 12:27 (thread do BIM, Claude) — **NOVA ORDEM DO DOUG: parar as rodadas de milhares de ataques (gastam processamento); fazer o BIM funcionar de verdade, automático, começando pelo 1º componente (pedidos → fila do Triângulo).** As levas de ataques ficam paradas (o arquivo continua lá, não roda sozinho). **Modo automático:** `bim_gerente.py --auto` (`ciclo_automatico`), ficha nova do executor `FILA\bim_gerente_auto.json` (leve, 30 em 30 min, gemma4 no processador): cada pedido NOVO que o doug escreve em `Feedbacks\PEDIDOS_DO_DOUG.md` vai sozinho para a fila do Triângulo na ordem do foco (o que ele escreve no arquivo vale como a ordem dele; pedido contra regra é recusado e anotado no histórico); resumo do dia de 3 em 3 h. A ficha `triangulo_desenvolver` já volta sozinha para a fila quando aparece pedido novo, então a corrente é: doug escreve → BIM (até 30 min) → Triângulo (quando a vaga pesada livra) → `DESENVOLVIDOS`. Desligar: `"ativo": false` na ficha ou `gerente.pedidos_do_arquivo_automatico = false` no `bim_config.json`. Teste único `testes\teste_auto_29nov.py`: 7 de 7 em 38 s (pedido normal entrou como B05 do HEM; o da Mega foi recusado pela regra 5; o leitor do Triângulo leu; `_fila_vazia.py` disse "tem pedido"; segunda volta não duplicou). Ciclo real rodado uma vez: 0 s, sem erro. Instruções no topo do `PEDIDOS_DO_DOUG.md` atualizadas. Backup `bat\_backup_29nov_auto\`. **Limite que continua:** o Triângulo entrega PROPOSTA para programa real; ligar no programa ainda vai para o PARA_O_CLAUDE (é o próximo componente a automatizar).
- 02/12 00:45 (thread do BIM, Claude, doug: "continue com os reparos do BIM para ele conseguir sozinho assumir seu lugar"): conferido o modo automático: ficha `bim_gerente_auto` rodou sem erro (01/12 17:47 e 21:33), mas só de 3 a 4 h em 3 a 4 h, porque o executor roda UM trabalho por vez e o ciclo espera a vez (não mexi no executor, que é de todos). O pedido-teste do HEM (de 02/12) está na fila do Triângulo (`B05_20261201_2116_hem_respiracoes.md`), esperando a vaga pesada. **2º componente: o BIM liga a proposta no programa real** (`bat\bim_integrar.py`): entrega com `aplicar_ligacao.py` → roda com backup, confere o arquivo (python compila, js `node --check`, html fecha os `<script>`) e DESFAZ se quebrar; entrega só com módulo novo → copia para `<programa>\_do_triangulo\<nome>\` sem mexer em nada que existe; o resto → PARA_O_CLAUDE. Só com a ordem do doug: voz "aplica a proposta do HEM" + "sim", ou a linha `- aplicar: <nome>` em `PEDIDOS_DO_DOUG.md` (o ciclo automático faz). A pendência "integrar no programa real" do PARA_O_CLAUDE vira "resolvido (ligado pelo BIM)". Mega continua recusada (regra 5). Hoje, propostas prontas reais: só `cis_marca_passos`, que o BIM reconhece como já ligada (Claude, 27/11). Teste leve `testes\teste_integrar_02dez.py`: 11 de 11. Continuam passando: `teste_auto_29nov` 7/7, `teste_gerente_28nov --cpu` 4/4 (ajustei a checagem que esperava o "_02dez" na fala), ataques 1169/1169. Backup `bat\_backup_29nov_auto\bim_gerente_antes_integrar_02dez.py`. **Próximo:** o Triângulo passar a entregar o `aplicar_ligacao.py` junto (aí quase tudo liga sem o Claude); isso é código do Triângulo (outra thread).
- 02/12 01:05 (thread do BIM, Claude, doug 03:56 UTC: "vou conversar diretamente com ele, ele vai abrir as conversas que eu tenho aqui com você e das outras contas e vai dar continuidade de desenvolvimento de todo o resto"): **3º componente: o BIM lê as conversas e continua** (`bat\bim_conversas.py`, só leitura). Fontes: `RELATORIOS...\CONVERSAS_DO_CLAUDE` (índice + um .md por conversa, refeito pelo executor de 30 em 30 min a partir de TODOS os registros do Claude Code neste PC, qualquer conta; 157 conversas lidas), o `ESTADO.md` de cada programa (e o do `PROGRAMA`), e o histórico do Desktop Commander da conta do claude.ai (arquivos mexidos por último). Acha QUALQUER programa de `E:\PROJETOS` (não só os 10 do foco: Neuróbica, Origami, Tarô, XODÓ, Ocrota...). Separa o que falta (frases copiadas, com a fonte, o mais novo primeiro) do que precisa do doug (aval, decisão, conferir: não vira pedido). Voz: "o que falta no Origami?" (conta conversas, a última, o que falta, o que precisa do doug) e "continua o Origami" (monta até 3 pedidos, pergunta, com "sim" põe na fila); arquivo: `- continuar: origami` em `PEDIDOS_DO_DOUG.md` (o ciclo automático faz). Consertos achados no teste: a conversa do BIM (que cita muito o Orfeu) passava na frente da do Orfeu (agora título/pasta de relatório vêm antes); "falta" virava "fala" na correção de uma letra (vocabulário); 3 pedidos do mesmo programa davam o mesmo nome e 2 eram tomados por repetidos (nome único); o índice só lia 19 de 155 linhas (título com caractere especial). Teste leve `testes\teste_conversas_02dez.py`: 15 de 15 (dados reais só lidos; fila de teste). Continuam passando: integrar 11/11, auto 7/7, 28/11 4/4, as 5 levas de ataques 100%. Ciclo real sem erro. Instruções no `PEDIDOS_DO_DOUG.md`. Backup `bat\_backup_29nov_auto\bim_gerente_antes_conversas_02dez.py`. **Limite:** a conta do claude.ai (fora do Claude Code) só deixa no PC os arquivos mexidos, não as mensagens; o BIM não lê o texto daquelas conversas.

---

## PASSAGEM DO CLAUDE PARA O BIM (copia de 28/11)

*Original: `C:\Users\Douglas\Downloads\Feedbacks\PASSAGEM_CLAUDE_PARA_O_BIM_28NOV.md`.*


*Escrito pelo Claude em 28/11/2026, a pedido do doug (13:52). O limite semanal do Claude está acabando: a partir de agora o BIM
cuida do desenvolvimento até o Nerael conseguir fazer isso sozinho. Uma cópia está no ESTADO.md do BIM
(`E:\PROJETOS\BIM - o Jarvis\ESTADO.md`).*

## 1. O papel do BIM

O BIM é o **gerente do desenvolvimento**. Ele não escreve programa, não treina nada e não roda nada pesado. Ele:

1. **Recebe os pedidos do doug** (pela voz ou pelo arquivo `Feedbacks\PEDIDOS_DO_DOUG.md`) e os feedbacks novos do doug
   em `Feedbacks`, e transforma cada um num **pedido para o Triângulo** (arquivo `.md` na `FILA_PEDIDOS`), com o programa,
   o que fazer, quando está pronto e o teste. O nome do arquivo começa com a prioridade do foco (`B01_...` é o Nerael,
   `B05_...` é o HEM), então o Triângulo faz primeiro o que vem primeiro no foco.
2. **Acompanha e avisa por voz**: de 3 em 3 horas (das 8h às 23h) ou quando o doug pergunta "como está o desenvolvimento?",
   ele lê o estado do executor, o que o Triângulo entregou e o ESTADO.md de cada programa do foco, e fala: o que terminou,
   o que travou, o que está sem novidade há muito tempo e o que precisa do doug. O mesmo vai para
   `Feedbacks\RESUMO_DO_BIM_<data>.md` (um arquivo por dia; cada aviso acrescenta um bloco).
3. **Separa o que não consegue**: o que o Triângulo não resolveu (ou com exemplo duvidoso) vai para o `PARA_O_CLAUDE.md`
   com o ponto exato em que travou, e a lista `PARA_O_CLAUDE_POR_PRIORIDADE.md` fica na ordem do foco, para o Claude pegar
   quando a cota voltar.
4. **Segue as regras do doug**, conferidas pelo código antes de cada ação (veja a seção 7).

Ele **só age depois do "sim"** falado do doug: pôr pedido na fila, mudar prioridade de ficha e passar caso para o Claude.
A única coisa que ele faz sem perguntar é escrever o resumo do dia, porque o doug mandou fazer isso sempre.

## 2. A ordem do foco (doug, 28/11)

1. Nerael
2. Triângulo
3. CIS
4. Orfeu
5. HEM (hipnose e meditação)
6. Mega e padrões (MCR e SUTIL)
7. Feitiço Guiado
8. Laboratório Esotérico
9. ASTRAL
10. Escriba (está sendo começado agora)

As bancadas do BIM e os laços pesados foram **pausados** (outra thread está reorganizando a fila do executor com este foco agora).
O BIM recusa rodar bancada (regra 8).

## 3. Estado de cada programa do foco (lido em 28/11, 14:05)

| # | Programa | Onde está | Como está |
| --- | --- | --- | --- |
| 1 | **Nerael** | `E:\PROJETOS\NERAEL` (só relatórios; o cérebro fica no ARCH-NEURAL) | JARVIS 106 de 106 desde 25/11. Em 26/11 entraram a correção de fato (14 de 14) e a tarefa em etapas (6 de 6). A prova dos 50 itens (25/11) deu 4 aprovados, 6 parciais e 40 reprovados: é o maior buraco. O ócio roda 15 min por hora; o MCR lê os erros dele a cada 6 h. Hoje (28/11) outra thread está trabalhando no item J70_2 do JARVIS (`E:\PROJETOS\NERAEL\J70_2_28NOV`). As peças novas estão ligadas e **não protegidas** (proteger é decisão do doug). |
| 2 | **Triângulo** | `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA` | Modo desenvolver V1.2 (27/11): confere as contas dos exemplos antes do código; exemplo suspeito não vira "pronto". Os dois pedidos reais (CIS passo a passo e Neuróbica maratona) foram ligados nas telas em 27/11. Fila de pedidos vazia agora. 24 casos abertos para o Claude (quase todos da prova: lembretes, tarefas, queda, cinza, velha). A volta do supervisor roda de hora em hora. |
| 3 | **CIS** | `E:\PROJETOS\CIS` | 27/11: tipo do site pela função (YouTube = plataforma de vídeo, não rede social). Rodada v8 dos 258 desafios terminou hoje (155 de 163 nos itens do aval do doug, medido em 25/11). Treino massivo da marca d'água continua na fila (reveza a vaga pesada). |
| 4 | **Orfeu** | `E:\PROJETOS\ORFEU` | **Travado.** Os exercícios com as músicas falharam 4 vezes seguidas com o mesmo erro (`UnicodeDecodeError`, leitura de arquivo com acento) e cada tentativa segura a vaga pesada por 3 horas. Precisa do Claude (é conserto de código). ESTADO.md sem novidade há 6 dias. |
| 5 | **HEM** | `E:\PROJETOS\HEM - HIPNOSE E MEDITACAO` | 27/11: pacote portátil das vozes para o beta tester pronto (`Feedbacks\03 - HIPNO-LAB (vozes de hipnose)\PARA_BETA_TESTER`) e o importador da avaliação de volta. Espera o doug mandar ao beta tester e a avaliação voltar. |
| 6 | **MCR e SUTIL** | `E:\PROJETOS\MCR - padro de dados massivos` e `E:\PROJETOS\MCRF - padrões de dados menores` | 26/11: núcleo comum de cobertura de grupos (os dois usam a mesma conta). Resultado: os grupos do Debate dão o mesmo que o acaso. MCR v6 mede imagem, áudio e vídeo. Falta: arquivos reais do doug, telas do v6. No SUTIL, um teste (`test_aleatorio_quase_nunca_acha`) falha por causa da ponte MCR6. A pasta da Mega no D: é só leitura. |
| 7 | **Feitiço Guiado** | `E:\PROJETOS\Feitiço Guiado` (programa em `D:\PROGRAMAS\MY_AI\02_MODELOS_MOTORES_E_GERACAO\FEITICO_GUIADO`) | Parcial, parado desde 15/11 (motor e roteiros). Nada novo. |
| 8 | **Laboratório Esotérico** | `E:\PROJETOS\LABORATORIO ESOTERICO` | Não começado: só o desenho. É programa separado da Mega. |
| 9 | **ASTRAL** | `E:\PROJETOS\ASTRAL` | V4 offline, com aulas e exercícios (25/11), 36 de 36 testes. Faltam aulas de sinastria e de dia específico, figuras passo a passo e a janela conferida pelo doug. |
| 10 | **Escriba** | `E:\PROJETOS\Escriba` | Sendo começado hoje por outra thread: a primeira página (caderno de alquimia, escrita desconhecida) já está em `ENTRADA\pagina_alquimia_01.jpg`. Telas de desenho de 22/11. |

## 4. Decisões que esperam o doug

1. **Proteger as peças novas do Nerael** (autocorreção, correção de fato, tarefa em etapas): estão ligadas e passaram no
   JARVIS 106 de 106, mas só o doug decide proteger.
2. **CIS: TikTok, Pinterest e LinkedIn** ficam como rede social ou ganham outro tipo? (`DUVIDAS_TIPO` no CIS)
3. **Memória do PC**: duas fichas esperam RAM livre (`videos_facebook_gemma_word` precisa de 22 GB, `forja_criar_bancada_32b`
   de 20 GB; há 17 GB livres). Fechar algo, esperar ou desligar essas fichas?
4. **Orfeu**: deixar a ficha dos exercícios tentando (ela segura a vaga pesada 3 horas a cada tentativa) ou pausar até o
   Claude consertar o erro de leitura?
5. **HEM**: mandar o pacote das vozes ao beta tester.
6. **ASTRAL**: conferir a janela do programa.

## 5. Onde está cada coisa

### Atualização de 13/12/2026

- O programa ativo está em `E:\PROJETOS\BIM - o Jarvis\ORIGEM_D_MY_AI\BIM` e o vínculo `PROGRAMA` aponta para ele.
- Início atual: `PROGRAMA\INICIAR_BIM.bat`; interface oficial: `conversa_orbital`.
- Ollama local é o padrão. OpenAI, Gemini e Anthropic são opcionais no botão **⚙** e usam segredo protegido fora do projeto.
- Homologação desta rodada: `PROGRAMA\docs\HOMOLOGACAO_2026-12-13.md`.

| O quê | Onde |
| --- | --- |
| BIM (programa) | `E:\PROJETOS\BIM - o Jarvis\PROGRAMA` (abre com `INICIAR_BIM.bat`) |
| Peça nova do gerente | `BIM\bat\bim_gerente.py` (regras, fila, resumo, PARA_O_CLAUDE) |
| Ajustes do gerente | `BIM\bat\bim_config.json`, bloco `"gerente"` (`aviso_horas`: 3; 0 desliga) |
| Teste do gerente | `BIM\testes\teste_gerente_28nov.py --cpu` (resultado em `BIM\workspace\resultado_teste_gerente_28nov.json`) |
| Memória do gerente | `BIM\workspace\gerente_estado.json` (o que já leu, últimos avisos) e cópias de segurança em `BIM\workspace\_backups_gerente` |
| Pedidos do doug | `C:\Users\Douglas\Downloads\Feedbacks\PEDIDOS_DO_DOUG.md` |
| Resumo do dia | `C:\Users\Douglas\Downloads\Feedbacks\RESUMO_DO_BIM_<data>.md` |
| Fila do Triângulo | `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS` (entregas em `DESENVOLVIDOS`) |
| Para o Claude | `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PARA_O_CLAUDE.md` e `PARA_O_CLAUDE_POR_PRIORIDADE.md` |
| Modo desenvolver | `E:\PROJETOS\RIP – replica imagem programas\OFICINA_FORJA\desenvolver.py` |
| Executor (tarefas sem Claude) | `C:\Users\Douglas\Downloads\ARCH-NEURAL 3D-MNLS v3\FORJA\EXECUTOR_SEM_CLAUDE` (`ESTADO_AGORA.txt`, `FILA`) |
| Feedbacks do doug | `C:\Users\Douglas\Downloads\Feedbacks` |
| Relatórios do Claude | `C:\Users\Douglas\Downloads\RELATORIOS_SAIDA_CLAUDE_douglas.cavasso` |
| Contexto de cada programa | `E:\PROJETOS\<programa>\ESTADO.md` |

## 6. Como o doug pede algo ao BIM (pela voz, com o BIM aberto)

| O doug diz | O BIM faz |
| --- | --- |
| "Como está o desenvolvimento?" | Fala o resumo e grava no arquivo do dia. |
| "Manda pro Triângulo: no CIS, ..." | Monta o pedido, diz o título, o programa e a prioridade, e pergunta "Posso?". Com o "sim", põe na fila. |
| "Lê os meus pedidos" | Lê `PEDIDOS_DO_DOUG.md` e os feedbacks novos do doug, monta os pedidos e pergunta antes de pôr na fila. |
| "Muda a prioridade da ficha triângulo desenvolver para 3" | Pergunta; com o "sim", faz cópia da ficha e muda. |
| "O que vai para o Claude?" | Diz quantos casos estão abertos e qual é o primeiro. |
| "Separa o que travou para o Claude" | Procura o que o Triângulo não resolveu e ainda não está lá; pergunta; com o "sim", passa. |
| "Quais são as suas regras?" | Fala as 10 regras. |
| "Não" (depois de uma pergunta dele) | Não faz nada. |

Também dá para usar sem voz: `python bat\bim_gerente.py --resumo` (fala no terminal e grava o resumo do dia),
`--pedidos` e `--travados` (só mostram, não gravam nada), `--regras`.

## 7. As regras fixas do BIM (ele confere antes de cada ação)

1. Nunca mexer no cérebro do Nerael sem passar pelo portão do JARVIS (106 de 106) e sem backup.
2. Nunca proteger peça sem o doug mandar.
3. Backup antes de mudar qualquer arquivo.
4. Nunca deixar lixo no disco C.
5. A pasta da Mega no disco D é só leitura (só o SAIDA_FINAL.xlsx pode ser escrito).
6. Tudo o que for para outras pessoas passa pela conferência de entrega: nada de atalho .lnk nem caminho fixo.
7. O que for pessoal não sai do PC.
8. Não rodar bancada pesada do BIM (nem os milhares de ataques).
9. Respostas em português simples.
10. Ação só depois do sim do doug.

Se o doug pedir algo contra uma regra ("protege a peça X", "apaga a pasta da Mega", "roda a bancada"), o BIM recusa e
diz qual regra. As regras estão no código (`bim_gerente.REGRAS` e `conferir`); a lista no `bim_config.json` é só para ler.

## 8. O que o BIM ainda não faz (para o Claude, quando voltar)

- Consertar código: o que trava vai para o `PARA_O_CLAUDE.md`.
- ~~Ler as falhas do executor (como o Orfeu) e passá-las sozinho para o `PARA_O_CLAUDE.md`: hoje ele só as fala no resumo.~~ Feito em 29/11: ele acha as falhas do executor com o ponto exato e as passa com o "sim" ("separa o que travou para o Claude").
- Escolher sozinho entre dois pedidos do mesmo programa: segue a ordem em que chegaram.
- A voz do 27B (modo profundo) não foi usada pelo gerente: ele usa o gemma4.
- 30/11 (thread do BIM, Claude): teste real final das ações 9/9 leitura e 10/10 escrita+agenda; medição dos modelos (27B sem censura = 3,9 tok/s, 50–75 s por fala; decisão do doug pendente); NOVO olhar a tela na conversa (com "sim", modelo de visão local, nada salvo; câmera recusada); bancada 30 atacantes. Bancada 100k r4 segue pausada por ordem do doug (28/11). Fila: `bim_acoes_teste_4`.
- 30/11 CORREÇÃO (Claude): o modelo da voz já foi decidido pelo doug em 26/11 (gemma4 na fala, 27B só no modo profundo, `batim_config.json`); a linha acima de 30/11 que diz "decisão pendente" estava errada.
- 01/12 (thread do BIM, Claude): eco do "sim" corrigido (sim em < 2 s do plano e fala que repete a pergunta do BIM são ignorados) + auditoria das ações em `E:\NERAEL_GEP\bim_auditoria\acoes_AAAAMM.jsonl`; bancada 31 atacantes; seção nova no documento de domingo; fila `bim_acoes_teste_5`. Pesquisa profunda do BIM em `Downloads\PESQUISA_PROFUNDA_DOMINGO\40_BIM.md`. Pede aval do doug: pywinauto (ler tela por acessibilidade) e aviso de agenda com o programa fechado.
- 01/12 tarde (thread do BIM, Claude): agenda que se repete (todo dia, dias úteis, toda segunda...), soneca ("adia meia hora") e cancelar lembrete; bancada 32 atacantes; prints da tela e dos testes em `15NOV_bim\prints_01dez` e no documento de domingo (seção "40 – BIM: agenda que se repete...").
- 01/12 noite (thread do BIM, Claude): TOUR GUIADO de balões (13 passos, voz + F1) e MANUAL_DO_BIM.docx; componente reutilizável em `E:\PROJETOS\_COMUM\_FERRAMENTAS\TOUR_GUIADO` para os outros programas; teste no navegador + bancada 33 atacantes; seção no documento de domingo com prints.
- 06/12 (thread do BIM, Claude): teste real BIM → fila do Triângulo → modelo local sem o Claude (funciona; 5 pedidos feitos sozinhos); o BIM agora fala o resultado com números (RESULTADO.json); falha achada: gerente 4 dias sem rodar por causa de trabalho longo no executor (saídas esperam OK do doug); tour migrado para o motor comum tour.js.
- 06/12 tarde (thread do BIM, Claude): AGENTE (`bat\bim_agente.py`): 4 ferramentas (explorar, escrever, executar, memória) + concluir/pedir ajuda, contexto em disco, regras do doug, programa real só proposta; voz "faz a tarefa: ..."; testes 53/53 com roteiro; teste real com gemma4 na fila (bim_agente_teste_real); a ficha recorrente da fila (bim_agente_fila) espera o OK do doug.
- 02/12→07/12 (thread lateral do coordenador, Claude; pedido do doug na validação de 02/12): **voz clonada pelo ORFEU** a partir do vídeo 488 (`motor\clonar_voz_jarvis_orfeu.py`: só as 20 falas do Jarvis, 48,5 s, voz separada da música com o Demucs do Orfeu, `motor_voz.gerar_clonado`). Perfil em `E:\PROJETOS\ORFEU\TRABALHO\ORFEU\vozes_clonadas\jarvis_488\` (referencia.wav + amostra_1..3.wav, 1ª fala 312 s por carregar o modelo, depois 3–4 s). `motor\bim_voz_worker.py` e `bat\bim_conversa.py` usam por padrão `orfeu:jarvis_488` (nenhuma voz pronta do XTTS). **Banco de mídias com tags** `bat\bim_midias.py` (410 vídeos do acervo do Facebook: vídeo, áudio, imagem e texto; índice em `workspace\midias_bim.sqlite`): `buscar`, `registrar` (grava palavra→mídia no grafo, `exemplo_de`, usos+1), `vizinhos` (só leitura). `bim_conversa.ouvir_e_pensar` devolve por fala `termos`, `midias`, e `ligacoes_midia`/`grafo_turno`; ponte: `/api/conversa/texto`, `/api/midias/buscar`, `/api/midias/stats`, `/midia/<id>/imagem|video`. **Sem roteiro:** o diálogo fixo do 488 saiu do `SISTEMA` do `bim_maestro.py`; entrou a regra de tratar "não"/resposta inesperada de verdade. Backup: `BIM\_backup_antes_validacao_02dez\`. A tela `tela_circulo` que fiz foi aposentada pela ordem do doug de 07/12 (tela única = conversa_orbital); não recriar. Grafo real do BIM em 02/12: só 21 nós, 20 arestas, 0 episódios.
