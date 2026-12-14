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

| O quê | Onde |
| --- | --- |
| BIM (programa) | `D:\PROGRAMAS\MY_AI\07_APLICATIVOS_PROTOTIPOS_E_TESTES\BIM` (abre com `bat\BIM_abrir.bat`) |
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
- Ler as falhas do executor (como o Orfeu) e passá-las sozinho para o `PARA_O_CLAUDE.md`: hoje ele só as fala no resumo.
- Escolher sozinho entre dois pedidos do mesmo programa: segue a ordem em que chegaram.
- A voz do 27B (modo profundo) não foi usada pelo gerente: ele usa o gemma4.
