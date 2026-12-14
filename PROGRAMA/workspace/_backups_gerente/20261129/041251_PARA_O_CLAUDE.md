# PARA O CLAUDE: onde o modo desenvolver da Forja travou

Cada item tem o ponto exato. Quando resolver uma TAREFA, grave a função num arquivo e rode
`python "E:\PROJETOS\RIP – replica imagem programas\OFICINA_FORJA\desenvolver.py" --molde-do-claude <ID> <arquivo>`:
ela é conferida nos exemplos da tarefa, entra no programa e vira MOLDE para o Triângulo usar nas próximas.

## velha_26nov_213604_vencedor
- **Pedido:** Jogo da velha em HTML (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p02_velha.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\velha`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa vencedor (vencedor(tab)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** vencedor(["X", "O", "X", "O", "X", "O", "X", "O", "X"])  == "empate", mas: esperado "empate", saiu "X"
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\velha_26nov_213604_vencedor.js`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\velha\testes\casos_especificacao.json` (função `vencedor`)
- **Situação:** aberto

## lembretes_26nov_215639_criar_lembrete
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa criar_lembrete (criar_lembrete(dados)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** criar_lembrete({'texto': '', 'quando': '2023-10-01 10:00'})  == [400, {'erro': 'Texto vazio ou formato de data inválido'}], mas: deu erro ValueError: O campo 'texto' não pode ser vazio.
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_26nov_215639_criar_lembrete.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `criar_lembrete`)
- **Situação:** aberto

## lembretes_26nov_215958_listar_lembretes
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa listar_lembretes (listar_lembretes()) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** listar_lembretes()  == [200, []], mas: esperado [200, []], saiu (200, [{'id': 1, 'texto': 'T1', 'quando': '2023-10-01 10:00', 'feito': False}, {'id': 2, 'texto': 'T2', 'quando': '2023-10-02 10:00', 'feito': False}])
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_26nov_215958_listar_lembretes.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `listar_lembretes`)
- **Situação:** aberto

## lembretes_26nov_221930_rotear
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa rotear (rotear(metodo, rota, dados)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** rotear('POST', '/lembretes', {'texto': 'Teste', 'quando': '2023-10-01 10:00'})  == [201, {'id': 1, 'texto': 'Teste', 'quando': '2023-10-01 10:00', 'feito': False}], mas: deu erro ValueError: invalid literal for int() with base 10: 'Teste'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_26nov_221930_rotear.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `rotear`)
- **Situação:** aberto

## contar_26nov_230234_main
- **Pedido:** Contador de palavras na linha de comando (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p06_contar_palavras.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\contar`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa main (main(argv)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "dados.txt" contendo ["ola mundo ola"]: main('dados.txt')  == 0 e escreve no console: 'ola: 2\nmundo: 1\n', mas: esperado 0, saiu 2
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\contar_26nov_230234_main.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\contar\testes\casos_especificacao.json` (função `main`)
- **Situação:** aberto

## tarefas_26nov_231309_concluir
- **Pedido:** Lista de tarefas em SQLite (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p07_tarefas_sqlite.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa concluir (concluir(banco, id)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** concluir('test.db', 1)  == True, mas: deu erro OperationalError: no such table: tarefas
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\tarefas_26nov_231309_concluir.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas\testes\casos_especificacao.json` (função `concluir`)
- **Situação:** aberto

## tarefas_26nov_232038_pendentes
- **Pedido:** Lista de tarefas em SQLite (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p07_tarefas_sqlite.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa pendentes (pendentes(banco)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** pendentes('test.db')  == [[3, 'Título com \'aspas\' e "aspas duplas"'], [4, 'Café']], mas: esperado [[3, 'Título com \'aspas\' e "aspas duplas"'], [4, 'Café']], saiu []
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\tarefas_26nov_232038_pendentes.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas\testes\casos_especificacao.json` (função `pendentes`)
- **Situação:** aberto

## tarefas_26nov_232819_contar
- **Pedido:** Lista de tarefas em SQLite (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p07_tarefas_sqlite.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa contar (contar(banco)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** contar('test.db')  == {'pendentes': 2, 'concluidas': 2}, mas: esperado {'pendentes': 2, 'concluidas': 2}, saiu {'pendentes': 0, 'concluidas': 0}
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\tarefas_26nov_232819_contar.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas\testes\casos_especificacao.json` (função `contar`)
- **Situação:** aberto

## queda_26nov_235855_posicao
- **Pedido:** Simulação de queda livre (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p08_queda.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa posicao (posicao(h0, v0, t, g=9.81)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** posicao(10, 0, 1, 9.81)  == 5.19, mas: esperado 5.19, saiu 5.09
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\queda_26nov_235855_posicao.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda\testes\casos_especificacao.json` (função `posicao`)
- **Situação:** aberto

## queda_27nov_001936_tempo_ate_o_chao
- **Pedido:** Simulação de queda livre (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p08_queda.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa tempo_ate_o_chao (tempo_ate_o_chao(h0, v0=0, g=9.81)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** tempo_ate_o_chao(5, 10, 9.81)  == 2.019542896736785, mas: esperado 2.019542896736785, saiu 2.454108070968546
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\queda_27nov_001936_tempo_ate_o_chao.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda\testes\casos_especificacao.json` (função `tempo_ate_o_chao`)
- **Situação:** aberto

## queda_27nov_003556_simular
- **Pedido:** Simulação de queda livre (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p08_queda.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa simular (simular(h0, v0=0, dt=0.01, g=9.81)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** simular(10, 0, 0.1, 9.81)  == [[0.0, 10.0], [0.1, 9.95095], [0.2, 9.8038], [0.3, 9.55855], [0.4, 9.2152], [0.5, 8.77375], [0.6, 8.2342], [0.7, 7.59655], [0.8, 6.8608], [0.9, 6.02695], [1.0, 5.095], [1.1, 4.06495], [1.2, 2.9368], [1.3, 1.71055], [1.4, 0.3862], [1.4278431229270643, 0.0]], mas: esperado [[0.0, 10.0], [0.1, 9.95095], [0.2, 9.8038], [0.3, 9.55855], [0.4, 9.2152], [0.5, 8.77375], [0.6, 8.2342], [0.7, 7.59655], [0.8, 6.8608], [0.9, 6.02695], [1.0, 5.095], [1.1, 4.06495], [1.2, 2.9368], [1.3, 1.71055], [1.4, 0.3862], [1.4278431229270643, 0.0]], saiu [[0.0, 10.0], [0.1, 9.95095]
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\queda_27nov_003556_simular.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda\testes\casos_especificacao.json` (função `simular`)
- **Situação:** aberto

## renomear_27nov_005957_aplicar
- **Pedido:** Renomear fotos em ordem (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p09_renomear.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\renomear`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa aplicar (aplicar(pasta, prefixo, simular=True)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "./test_dir/a.jpg" contendo "conteudo_a"; o arquivo "./test_dir/b.jpg" contendo "conteudo_b": aplicar('./test_dir', 'img', True)  == [['a.jpg', 'img_001.jpg'], ['b.jpg', 'img_002.jpg']] e cria "./test_dir/a.jpg" com "conteudo_a"; "./test_dir/b.jpg" com "conteudo_b", mas: o teste quebrou: UnidentifiedImageError: cannot identify image file './test_dir/a.jpg'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\renomear_27nov_005957_aplicar.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\renomear\testes\casos_especificacao.json` (função `aplicar`)
- **Situação:** aberto

## cinza_27nov_011947_para_cinza
- **Pedido:** Foto em preto e branco e brilho (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p10_cinza.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa para_cinza (para_cinza(entrada, saida)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "testes/azul.png" contendo "PNG_2x2_Azul": para_cinza('testes/azul.png', 'saida/azul_cinza.png')  == [2, 2] e cria "saida/azul_cinza.png" com "PNG_Cinza_28", mas: deu erro UnidentifiedImageError: cannot identify image file 'testes/azul.png'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\cinza_27nov_011947_para_cinza.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza\testes\casos_especificacao.json` (função `para_cinza`)
- **Situação:** aberto

## cinza_27nov_012555_brilho_medio
- **Pedido:** Foto em preto e branco e brilho (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p10_cinza.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa brilho_medio (brilho_medio(caminho)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "testes/branco.png" contendo "PNG_1x1_Branco": brilho_medio('testes/branco.png')  == 255.0, mas: esperado 255.0, saiu 0.0
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\cinza_27nov_012555_brilho_medio.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza\testes\casos_especificacao.json` (função `brilho_medio`)
- **Situação:** aberto

## cinza_27nov_013638_histograma
- **Pedido:** Foto em preto e branco e brilho (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p10_cinza.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa histograma (histograma(caminho, faixas=4)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "testes/branco.png" contendo "PNG_1x1_Branco": histograma('testes/branco.png', 4)  == [0, 0, 0, 1], mas: deu erro UnidentifiedImageError: cannot identify image file 'testes/branco.png'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\cinza_27nov_013638_histograma.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\cinza\testes\casos_especificacao.json` (função `histograma`)
- **Situação:** aberto

## neurobica_maratona_27nov_015239_intervalo_conta
- **Pedido:** NEUROBICA: modo maratona com contador de tempo e contas que aceleram (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\01_neurobica_maratona.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0136_neurobica_maratona`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa intervalo_conta (intervalo_conta(i, total, inicio_ms, fim_ms)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** intervalo_conta(5, 10, 10000, 2000)  == 5333, mas: esperado 5333, saiu 5556
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\neurobica_maratona_27nov_015239_intervalo_conta.js`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0136_neurobica_maratona\testes\casos_especificacao.json` (função `intervalo_conta`)
- **Situação:** aberto

## neurobica_maratona_27nov_021005_relogio_restante
- **Pedido:** NEUROBICA: modo maratona com contador de tempo e contas que aceleram (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\01_neurobica_maratona.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0136_neurobica_maratona`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa relogio_restante (relogio_restante(r, agora_ms)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** relogio_restante({"duracao_ms": 60000, "gasto_ms": 5000, "inicio": 1000, "pausado": false}, 6000)  == 50, mas: esperado 50, saiu 55
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\neurobica_maratona_27nov_021005_relogio_restante.js`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0136_neurobica_maratona\testes\casos_especificacao.json` (função `relogio_restante`)
- **Situação:** aberto

## neurobica_maratona_27nov_021009_7 integrar no programa real
- **Pedido:** NEUROBICA: modo maratona com contador de tempo e contas que aceleram (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\01_neurobica_maratona.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0136_neurobica_maratona`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `C:\Users\Douglas\Downloads\BAGUNÇA\NeuroNation\NEUROBICA_APP\app\web\index.html` (272 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## cis_marca_passos_27nov_023406_7 integrar no programa real
- **Pedido:** CIS: remoção de marca d'água passo a passo, com marcação acumulativa e treino somado (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\02_cis_marca_passo_a_passo.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261127_0210_cis_marca_passos`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\web\marca.js` (67 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## lembretes_27nov_031559_criar_lembrete
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa criar_lembrete (criar_lembrete(dados)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** criar_lembrete({'texto': ' ', 'quando': '2026-12-01 10:00'})  == [400, {'erro': 'texto vazio ou data fora do formato'}], mas: deu erro ValueError: O campo 'texto' não pode ser vazio.
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_27nov_031559_criar_lembrete.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `criar_lembrete`)
- **Situação:** aberto

## lembretes_27nov_032352_listar_lembretes
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa listar_lembretes (listar_lembretes()) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** depois de criar_lembrete({'texto': 'T1', 'quando': '2026-12-02 09:00'}); criar_lembrete({'texto': 'T2', 'quando': '2026-12-01 18:30'}): listar_lembretes()  == [200, [{'id': 2, 'texto': 'T2', 'quando': '2026-12-01 18:30', 'feito': False}, {'id': 1, 'texto': 'T1', 'quando': '2026-12-02 09:00', 'feito': False}]], mas: o "antes" quebrou: AttributeError: module 'datetime' has no attribute 'strptime'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_27nov_032352_listar_lembretes.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `listar_lembretes`)
- **Situação:** aberto

## lembretes_27nov_040211_rotear
- **Pedido:** API de lembretes (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p03_lembretes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa rotear (rotear(metodo, rota, dados)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** rotear('POST', '/lembretes', {'texto': 'T1', 'quando': '2026-12-02 09:00'})  == [201, {'id': 1, 'texto': 'T1', 'quando': '2026-12-02 09:00', 'feito': False}], mas: esperado [201, {'id': 1, 'texto': 'T1', 'quando': '2026-12-02 09:00', 'feito': False}], saiu [400, {'erro': '2026-12-02 09:00'}]
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\lembretes_27nov_040211_rotear.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\lembretes\testes\casos_especificacao.json` (função `rotear`)
- **Situação:** aberto

## tarefas_27nov_040829_concluir
- **Pedido:** Lista de tarefas em SQLite (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p07_tarefas_sqlite.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa concluir (concluir(banco, id)) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** depois de adicionar('t.db', 'a'): concluir('t.db', 1)  == True, mas: deu erro OperationalError: no such column: concluida
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\tarefas_27nov_040829_concluir.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\tarefas\testes\casos_especificacao.json` (função `concluir`)
- **Situação:** aberto

## queda_27nov_043804_8 VIGIA
- **Pedido:** Simulação de queda livre (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\PEDIDOS\p08_queda.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PROVA_DESENVOLVER\SAIDAS\queda`
- **Etapa:** 8 VIGIA
- **Onde travou:** todas as tarefas passaram nos exemplos, mas o VIGIA ainda quebra o programa
- **Último erro:** [{"funcao": "simular", "args": [1, 0, 1e-09, 1e-09], "motivo": "deu erro: Travou: passou de 300000 passos (laço sem fim?)"}, {"funcao": "simular", "args": [0, 147788, 0.5504374950281274, 9.81], "motivo": "deu erro: Travou: passou de 300000 passos (laço sem fim?)"}, {"funcao": "simular", "args": [1, 0, 1, 1e-09], "motivo": "deu erro: Travou: passou de 300000 passos (laço sem fim?)"}]
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\queda_27nov_043804_8 VIGIA.py`
- **Situação:** aberto

- **neurobica_maratona_27nov_015239_intervalo_conta: RESOLVIDO pelo Claude em 2026-11-27 09:22:58**; virou molde `intervalo_conta_289b1f25.json`.

- **neurobica_maratona_27nov_021005_relogio_restante: RESOLVIDO pelo Claude em 2026-11-27 09:22:59**; virou molde `relogio_restante_5612a7e0.json`.

- **neurobica_maratona_27nov_021005_relogio_restante: RESOLVIDO pelo Claude em 2026-11-27 09:23:25**; virou molde `relogio_restante_5612a7e0.json`.

- **neurobica_maratona_27nov_021005_relogio_restante: RESOLVIDO pelo Claude em 2026-11-27 09:23:36**; virou molde `relogio_restante_83958472.json`.
