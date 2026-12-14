# Passagem do Claude para o BIM (28/11/2026)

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
- ~~Ler as falhas do executor (como o Orfeu) e passá-las sozinho para o `PARA_O_CLAUDE.md`: hoje ele só as fala no resumo.~~ Feito em 29/11: ele acha as falhas do executor com o ponto exato e as passa com o "sim" ("separa o que travou para o Claude").
- Escolher sozinho entre dois pedidos do mesmo programa: segue a ordem em que chegaram.
- A voz do 27B (modo profundo) não foi usada pelo gerente: ele usa o gemma4.
