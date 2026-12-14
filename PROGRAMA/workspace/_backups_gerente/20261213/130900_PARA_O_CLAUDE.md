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

## executor_cis_laco_criticos
- **Pedido:** ficha `cis_laco_criticos` do executor (`FILA\cis_laco_criticos.json`)
- **Pasta:** `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site`
- **Etapa:** desistiu por enquanto; 4 tentativa(s); 4 falha(s) no ESTADO_AGORA
- **Onde travou:** `C:\Users\Douglas\Downloads\CIS - Clone Imagem Site\analisador.py`, linha 534, função `esferas_brancas` (último traceback do log do executor)
- **Último erro:** cv2.error: OpenCV(5.0.0) :-1: error: (-5:Bad argument) in function 'circle' (Overload resolution failed:; - int too big to convert)
- **Prioridade do foco:** 3 (CIS)
- **Separado por:** BIM (gerente do desenvolvimento), 29/11/2026 04:12
- **Situação:** resolvido
- **Resolvido:** 29/11 pelo Claude (com o sim do doug): `analisador.py` põe borda de fundo antes da distância quando a área clara não tem fundo (3,4e38). 53 de 54 telas iguais a antes, a que quebrava passa, analisar 54 de 54. Backup `CIS - Clone Imagem Site\_backup_29nov_esferas_brancas`.

## nerael_publicar_no_github_preparar_e_06dec_024114_gerar_readme_github
- **Pedido:** publicar no GitHub: preparar e subir o ÓRBITA como ferramenta auxiliar de racioc (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B01_20261202_1402_nerael_publicar_no_github_preparar_e.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0117_nerael_publicar_no_github_preparar_e`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa gerar_readme_github (gerar_readme_github(titulo: str, subtitulo: str, conteudo_principal: str, autores: list[str], contexto_art_neural: str, repositorio_destino: str) -> str) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** gerar_readme_github('ÓRBITA - Ferramenta de Raciocínio', 'Versão 1.0 - Ponto de Vista Alternado', 'Este módulo implementa a lógica de raciocínio avançado, seguindo o ponto de vista alternado de Douglas.', ['Douglas'], 'Sistema Art Neural (Não atribuir ao NERAEL)', 'LAB Arch-Neural v15')  == '# ÓRBITA - Ferramenta de Raciocínio\n\n**Versão 1.0 - Ponto de Vista Alternado**\n\n**Descrição:** Este módulo implementa a lógica de raciocínio avançado, seguindo o ponto de vista alternado de Douglas.\n\n**Autoria:** Douglas\n\n**Contexto:** Ligado ao Sistema Art Neural (Não atribuir ao NERAEL) e ao repo
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\nerael_publicar_no_github_preparar_e_06dec_024114_gerar_readme_github.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0117_nerael_publicar_no_github_preparar_e\testes\casos_especificacao.json` (função `gerar_readme_github`)
- **Situação:** aberto

## nerael_publicar_no_github_preparar_e_06dec_024724_7 integrar no programa real
- **Pedido:** publicar no GitHub: preparar e subir o ÓRBITA como ferramenta auxiliar de racioc (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B01_20261202_1402_nerael_publicar_no_github_preparar_e.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0117_nerael_publicar_no_github_preparar_e`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\NERAEL` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## triangulo_desenvolver_programa_de_market_06dec_025939_7 integrar no programa real
- **Pedido:** desenvolver: PROGRAMA DE MARKETING — criar o novo programa pedido pelo doug para (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B02_20261202_1402_triangulo_desenvolver_programa_de_market.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0247_triangulo_desenvolver_programa_de_market`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## cis_no_cis_continuar_o_desenvolv_9b8e1e_06dec_031616_7 integrar no programa real
- **Pedido:** No CIS, continuar o desenvolvimento: Rodada v9 dos sites: ainda não tinha rodado (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B03_20261202_1402_cis_no_cis_continuar_o_desenvolv_9b8e1e.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0259_cis_no_cis_continuar_o_desenvolv_9b8e1e`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\CIS\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## cis_no_cis_continuar_o_desenvolv_ab6a52_06dec_033527_7 integrar no programa real
- **Pedido:** No CIS, continuar o desenvolvimento: Ainda não há notas suas da rodada 8. (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B03_20261202_1402_cis_no_cis_continuar_o_desenvolv_ab6a52.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0316_cis_no_cis_continuar_o_desenvolv_ab6a52`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\CIS\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## cis_no_cis_continuar_o_desenvolv_f64e02_06dec_095428_7 integrar no programa real
- **Pedido:** No CIS, continuar o desenvolvimento conforme ordem escrita do doug: reaplicar to (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B03_20261202_1402_cis_no_cis_continuar_o_desenvolv_f64e02.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0927_cis_no_cis_continuar_o_desenvolv_f64e02`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\CIS\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## orfeu_no_orfeu_continuar_o_desen_a91494_06dec_101846_montar_variacao
- **Pedido:** No Orfeu, continuar o desenvolvimento conforme ordem escrita do doug: preparar a (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B04_20261202_1402_orfeu_no_orfeu_continuar_o_desen_a91494.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0954_orfeu_no_orfeu_continuar_o_desen_a91494`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa montar_variacao (montar_variacao(texto, idioma, genero, duracao)) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** montar_variacao('Olá mundo', 'pt-BR', 'pop', 10.0)  == {'voz': {'texto': 'Olá mundo', 'idioma': 'pt-BR', 'tom': 0, 'velocidade': 1.0}, 'instrumentos': ['bateria', 'baixo', 'sintetizador'], 'legenda': [{'texto': 'Olá mundo', 'inicio': 0.0, 'fim': 10.0}]}, mas: esperado {'voz': {'texto': 'Olá mundo', 'idioma': 'pt-BR', 'tom': 0, 'velocidade': 1.0}, 'instrumentos': ['bateria', 'baixo', 'sintetizador'], 'legenda': [{'texto': 'Olá mundo', 'inicio': 0.0, 'fim': 10.0}]}, saiu {'voz': {'texto': 'Olá mundo', 'idioma': 'pt-BR', 'tom': 0, 'velocidade': 1.0}, 'instr
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\orfeu_no_orfeu_continuar_o_desen_a91494_06dec_101846_montar_variacao.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0954_orfeu_no_orfeu_continuar_o_desen_a91494\testes\casos_especificacao.json` (função `montar_variacao`)
- **Situação:** aberto

## orfeu_no_orfeu_continuar_o_desen_a91494_06dec_103009_7 integrar no programa real
- **Pedido:** No Orfeu, continuar o desenvolvimento conforme ordem escrita do doug: preparar a (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B04_20261202_1402_orfeu_no_orfeu_continuar_o_desen_a91494.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_0954_orfeu_no_orfeu_continuar_o_desen_a91494`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\ORFEU\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## hem_respiracoes_06dec_110604_7 integrar no programa real
- **Pedido:** HEM: Contagem de Respirações (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B05_20261201_2116_hem_respiracoes.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1030_hem_respiracoes`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\HEM - HIPNOSE E MEDITACAO\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## mcr_laboratorio_esoterico_mcr_a87100_06dec_111256_7 integrar no programa real
- **Pedido:** Incorporar colunas MCR (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B06_20261202_1201_mcr_laboratorio_esoterico_mcr_a87100.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1106_mcr_laboratorio_esoterico_mcr_a87100`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\MCR - padro de dados massivos\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## feitico_feitiaco_guiado_audio_238ea0_06dec_114405_ler_audio
- **Pedido:** Feitiço Guiado: Ajuste de Volume e Tratamento de Falhas (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_feitiaco_guiado_audio_238ea0.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa ler_audio (ler_audio(caminho: str) -> list[float]) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "audio_ok.wav" contendo "RIFF....WAVE....fmt ...data ...\\x00\\x00\\x00\\x00": ler_audio('audio_ok.wav')  == [0.5, -0.5, 0.0], mas: deu erro ValueError: Erro ao ler o arquivo WAV (corrompido?): fmt chunk and/or data chunk missing
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\feitico_feitiaco_guiado_audio_238ea0_06dec_114405_ler_audio.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0\testes\casos_especificacao.json` (função `ler_audio`)
- **Situação:** aberto

## feitico_feitiaco_guiado_audio_238ea0_06dec_115306_salvar_audio
- **Pedido:** Feitiço Guiado: Ajuste de Volume e Tratamento de Falhas (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_feitiaco_guiado_audio_238ea0.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa salvar_audio (salvar_audio(amplitude: list[float], caminho_saida: str) -> str) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** salvar_audio([0.5, -0.5], 'saida.wav')  == 'saida.wav' e cria "saida.wav" com "RIFF....WAVE....fmt ...data ...", mas: o teste quebrou: UnicodeDecodeError: 'utf-8' codec can't decode byte 0x80 in position 24: invalid start byte
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\feitico_feitiaco_guiado_audio_238ea0_06dec_115306_salvar_audio.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0\testes\casos_especificacao.json` (função `salvar_audio`)
- **Situação:** aberto

## feitico_feitiaco_guiado_audio_238ea0_06dec_121433_processar_audio
- **Pedido:** Feitiço Guiado: Ajuste de Volume e Tratamento de Falhas (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_feitiaco_guiado_audio_238ea0.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa processar_audio (processar_audio(audio_path: str) -> tuple[list[float], float]) depois de 5 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** depois de ler_audio('audio_ok.wav'): com o arquivo "audio_ok.wav" contendo "RIFF....WAVE....fmt ...data ...\\x00\\x00\\x00\\x00": processar_audio('audio_ok.wav')  == [[0.1, 0.25, 0.2], -12.04], mas: esperado [[0.1, 0.25, 0.2], -12.04], saiu ([0.1, 0.25, 0.2], -14.259687322722812)
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\feitico_feitiaco_guiado_audio_238ea0_06dec_121433_processar_audio.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0\testes\casos_especificacao.json` (função `processar_audio`)
- **Situação:** aberto

## feitico_feitiaco_guiado_audio_238ea0_06dec_121433_7 integrar no programa real
- **Pedido:** Feitiço Guiado: Ajuste de Volume e Tratamento de Falhas (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_feitiaco_guiado_audio_238ea0.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1112_feitico_feitiaco_guiado_audio_238ea0`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\Feitiço Guiado\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## feitico_guiado_pistas_95dcfd_06dec_123330_7 integrar no programa real
- **Pedido:** Estrutura de Dados para Pistas de Áudio (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_guiado_pistas_95dcfd.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1214_feitico_guiado_pistas_95dcfd`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\Feitiço Guiado\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## feitico_guiado_revisao_fc1e0f_06dec_133939_backup_dados
- **Pedido:** Feitiço Guiado: Backup e Revisão (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_guiado_revisao_fc1e0f.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1233_feitico_guiado_revisao_fc1e0f`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa backup_dados (backup_dados(dados: dict) -> str) depois de 7 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** backup_dados({'id': 1, 'nome': 'Teste'})  == 'backups/backup_*.json' e cria "backups/backup_*.json" com "{\"id\": 1, \"nome\": \"Teste\"}", mas: esperado 'backups/backup_*.json', saiu 'E:\\PROJETOS\\TRIANGULO - SUPERVISOR VIGIA FORJA\\_TMP\\tmpogbaqi64\\_caso_1\\backups\\backup_20261206_133939.json'
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\feitico_guiado_revisao_fc1e0f_06dec_133939_backup_dados.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1233_feitico_guiado_revisao_fc1e0f\testes\casos_especificacao.json` (função `backup_dados`)
- **Situação:** aberto

## feitico_guiado_revisao_fc1e0f_06dec_133948_7 integrar no programa real
- **Pedido:** Feitiço Guiado: Backup e Revisão (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_guiado_revisao_fc1e0f.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1233_feitico_guiado_revisao_fc1e0f`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\Feitiço Guiado\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## feitico_guiado_revisao_fc1e0f_06dec_133948_3 conferência dos exemplos
- **Pedido:** Feitiço Guiado: Backup e Revisão (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B07_20261202_1157_feitico_guiado_revisao_fc1e0f.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1233_feitico_guiado_revisao_fc1e0f`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 5 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["revisar_dados", [{"id": 1, "valor": 50}]], ["revisar_dados", [{"id": 1, "tipo": "A", "valor": 150}]], ["revisar_dados", [{"id": 1, "tipo": "A", "valor": -5}]], ["revisar_dados", [{"id": 1, "tipo": "A", "valor": 0}]], ["revisar_dados", [{"id": 1, "tipo": "A", "valor": 100}]]]
- **Situação:** aberto

## laboratorio_esoterico_contador_c_b65652_06dec_134237_7 integrar no programa real
- **Pedido:** Contador de Ciclos (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B08_20261202_1201_laboratorio_esoterico_contador_c_b65652.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1339_laboratorio_esoterico_contador_c_b65652`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\LABORATORIO ESOTERICO` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## laboratorio_esoterico_laboratori_3fa51c_06dec_144002_7 integrar no programa real
- **Pedido:** Testes Finais de Laboratório Esotérico (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B08_20261202_1201_laboratorio_esoterico_laboratori_3fa51c.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1342_laboratorio_esoterico_laboratori_3fa51c`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\LABORATORIO ESOTERICO` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## laboratorio_esoterico_laboratori_3fa51c_06dec_144002_3 conferência dos exemplos
- **Pedido:** Testes Finais de Laboratório Esotérico (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B08_20261202_1201_laboratorio_esoterico_laboratori_3fa51c.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1342_laboratorio_esoterico_laboratori_3fa51c`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 5 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["rodada_final", [{"valor_base": 10}]], ["rodada_final", [{"valor_base": 0}]], ["rodada_final", [{"valor_base": -5}]], ["rodada_final", [{"valor_base": 100.5}]], ["rodada_final", [{"valor_base": "dez"}]]]
- **Situação:** aberto

## astral_datas_concursos_767df6_06dec_145137_7 integrar no programa real
- **Pedido:** ASTRAL: Datas de Concursos (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B09_20261202_1156_astral_datas_concursos_767df6.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1440_astral_datas_concursos_767df6`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\ASTRAL` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## astral_executor_3ca98f_06dec_145512_7 integrar no programa real
- **Pedido:** ASTRAL: Executor de Rodadas (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B09_20261202_1156_astral_executor_3ca98f.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1451_astral_executor_3ca98f`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\ASTRAL` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## astral_update_dc975d_06dec_151530_7 integrar no programa real
- **Pedido:** ASTRAL: Atualização do Modo Simples (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B09_20261202_1156_astral_update_dc975d.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1455_astral_update_dc975d`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\ASTRAL` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## astral_update_dc975d_06dec_151530_3 conferência dos exemplos
- **Pedido:** ASTRAL: Atualização do Modo Simples (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B09_20261202_1156_astral_update_dc975d.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1455_astral_update_dc975d`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 2 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["atualizar_modo_simples", [{"força": "Coragem", "lado_desafiador": "Medo", "céu_de_hoje": "Nublado", "próximo_passo": "Ação"}, "Um dia específico", true]], ["atualizar_modo_simples", [{"força": "Amor", "lado_desafiador": "Raiva", "céu_de_hoje": "Ensolarado", "próximo_passo": "Conversar"}, "Nós dois", true]]]
- **Situação:** aberto

## tarot_pendencias_549324_06dec_152014_7 integrar no programa real
- **Pedido:** Tarefas Pendentes do TAROT (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1159_tarot_pendencias_549324.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1515_tarot_pendencias_549324`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\TAROT` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## tarot_pendentes_cdbe35_06dec_174201_7 integrar no programa real
- **Pedido:** Tarefas Pendentes do TAROT (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1159_tarot_pendentes_cdbe35.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1709_tarot_pendentes_cdbe35`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\TAROT` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## tarot_pendentes_cdbe35_06dec_174201_3 conferência dos exemplos
- **Pedido:** Tarefas Pendentes do TAROT (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1159_tarot_pendentes_cdbe35.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1709_tarot_pendentes_cdbe35`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 2 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["obter_pergunta", [1264]], ["obter_pergunta", [632]]]
- **Situação:** aberto

## tarot_resumo_7c770b_06dec_180736_7 integrar no programa real
- **Pedido:** Funções de Resumo da Tiragem TAROT (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1159_tarot_resumo_7c770b.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1742_tarot_resumo_7c770b`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\TAROT` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## super_trunfo_cartas_32888f_06dec_181415_7 integrar no programa real
- **Pedido:** Gerenciamento de Cartas de Personagens (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1202_super_trunfo_cartas_32888f.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1807_super_trunfo_cartas_32888f`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\SUPER TRUNFO\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## continuar_o_desenvolvimento_si_06dec_191019_3 conferência dos exemplos
- **Pedido:** Continuar o desenvolvimento: SITE DA LÂMPADA — corrigir o fio elástico e os elem (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_continuar_o_desenvolvimento_si.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1814_continuar_o_desenvolvimento_si`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 3 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["atualizar_posicao_fio", [5.0, 5.0, 2.0, 2.0, 2.0, 1.0]], ["atualizar_posicao_fio", [0.0, 0.0, -5.0, 5.0, 1.0, 0.5]], ["validar_parametros_fisicos", [0.0, 10.0, 5.0]]]
- **Situação:** aberto

## no_artezao_continuar_o_desenvo_b8c5ac_06dec_195545_8 VIGIA
- **Pedido:** No Artezao, continuar o desenvolvimento conforme ordem escrita do doug: implemen (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_artezao_continuar_o_desenvo_b8c5ac.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1910_no_artezao_continuar_o_desenvo_b8c5ac`
- **Etapa:** 8 VIGIA
- **Onde travou:** todas as tarefas passaram nos exemplos, mas o VIGIA ainda quebra o programa
- **Último erro:** [{"funcao": "gerar_passos_simulacao", "args": [{"tipo": "o", "lado": -10}, 490440833], "motivo": "deu erro: Travou: passou de 300000 passos (laço sem fim?)"}, {"funcao": "gerar_passos_simulacao", "args": [{"lado": 0}, 36160], "motivo": "deu erro: Travou: passou de 300000 passos (laço sem fim?)"}]
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\no_artezao_continuar_o_desenvo_b8c5ac_06dec_195545_8 VIGIA.py`
- **Situação:** aberto

## no_artezao_continuar_o_desenvo_b8c5ac_06dec_195548_7 integrar no programa real
- **Pedido:** No Artezao, continuar o desenvolvimento conforme ordem escrita do doug: implemen (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_artezao_continuar_o_desenvo_b8c5ac.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1910_no_artezao_continuar_o_desenvo_b8c5ac`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\Artezao` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## no_artezao_continuar_o_desenvo_b8c5ac_06dec_195548_3 conferência dos exemplos
- **Pedido:** No Artezao, continuar o desenvolvimento conforme ordem escrita do doug: implemen (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_artezao_continuar_o_desenvo_b8c5ac.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1910_no_artezao_continuar_o_desenvo_b8c5ac`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 3 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["gerar_passos_simulacao", [{"tipo": "triangulo", "lado": 10}, 3]], ["gerar_passos_simulacao", [{"tipo": "quadrado", "lado": 5}, 1]], ["gerar_passos_simulacao", [{"tipo": "triangulo", "lado": 0}, 2]]]
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202333_validar_email
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa validar_email (validar_email(email)) depois de 4 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** None
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8\testes\casos_especificacao.json` (função `validar_email`)
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202349_validar_telefone
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa validar_telefone (validar_telefone(telefone)) depois de 4 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** None
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8\testes\casos_especificacao.json` (função `validar_telefone`)
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202357_cadastrar_cliente
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa cadastrar_cliente (cadastrar_cliente(nome, email, telefone)) depois de 4 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** None
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8\testes\casos_especificacao.json` (função `cadastrar_cliente`)
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202405_adicionar_historico
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa adicionar_historico (adicionar_historico(historico, mensagem, resposta)) depois de 4 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** None
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8\testes\casos_especificacao.json` (função `adicionar_historico`)
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202413_gerar_manual
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa gerar_manual (gerar_manual(comandos)) depois de 4 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** None
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8\testes\casos_especificacao.json` (função `gerar_manual`)
- **Situação:** aberto

## no_cria_chat_boot_especialiado_5869a8_06dec_202414_7 integrar no programa real
- **Pedido:** No CRIA CHAT BOOT ESPECIALIADO, continuar o desenvolvimento conforme ordem escri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_cria_chat_boot_especialiado_5869a8.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_1955_no_cria_chat_boot_especialiado_5869a8`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\CRIA CHAT BOOT ESPECIALIADO` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## no_emotion_sistema_de_reproduc_2152a4_06dec_223734_7 integrar no programa real
- **Pedido:** No EMOTION - sistema de reprodução de emoções, continuar o desenvolvimento confo (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_emotion_sistema_de_reproduc_2152a4.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2217_no_emotion_sistema_de_reproduc_2152a4`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\EMOTION - sistema de reprodução de emoções` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## no_roboficina_continuar_o_dese_216464_06dec_233623_validar_stl_bimo
- **Pedido:** No ROBOFICINA, continuar o desenvolvimento conforme ordem escrita do doug: corri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_roboficina_continuar_o_dese_216464.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2237_no_roboficina_continuar_o_dese_216464`
- **Etapa:** 5-6 implementação
- **Onde travou:** tarefa validar_stl_bimo (validar_stl_bimo(caminho_arquivo_stl)) depois de 6 tentativas (gemma4, qwen3.6-27b-uncensored)
- **Último erro:** com o arquivo "bimo_aberto.stl" contendo "solid bimo\nfacet normal 0 0 1\nouter loop\nvertex 0 0 0\nvertex 1 0 0\nvertex 0 1 0\nendloop\nendfacet\nendsolid": validar_stl_bimo('bimo_aberto.stl')  == False, mas: esperado False, saiu True
- **Último código:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\PENDENCIAS\no_roboficina_continuar_o_dese_216464_06dec_233623_validar_stl_bimo.py`
- **Exemplos da tarefa:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2237_no_roboficina_continuar_o_dese_216464\testes\casos_especificacao.json` (função `validar_stl_bimo`)
- **Situação:** aberto

## no_roboficina_continuar_o_dese_216464_06dec_233700_7 integrar no programa real
- **Pedido:** No ROBOFICINA, continuar o desenvolvimento conforme ordem escrita do doug: corri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_roboficina_continuar_o_dese_216464.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2237_no_roboficina_continuar_o_dese_216464`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\ROBOFICINA\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## no_roboficina_continuar_o_dese_216464_06dec_233700_3 conferência dos exemplos
- **Pedido:** No ROBOFICINA, continuar o desenvolvimento conforme ordem escrita do doug: corri (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_roboficina_continuar_o_dese_216464.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2237_no_roboficina_continuar_o_dese_216464`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 2 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["ajustar_vistas_robos", [[{"id": 2, "x": -5, "y": 5, "z": 0}]]], ["ajustar_vistas_robos", [[{"id": 3, "x": 100, "y": 100, "z": 100}, {"id": 4, "x": 50, "y": 50, "z": 50}]]]]
- **Situação:** aberto

## no_xodo_continuar_o_desenvolvi_d94c29_06dec_235833_7 integrar no programa real
- **Pedido:** No XODO, continuar o desenvolvimento conforme ordem escrita do doug: absorver to (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_no_xodo_continuar_o_desenvolvi_d94c29.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2337_no_xodo_continuar_o_desenvolvi_d94c29`
- **Etapa:** 7 integrar no programa real
- **Onde travou:** ligar o módulo à tela/fluxo de `E:\PROJETOS\XODO\PROGRAMA` (0 KB: não cabe no contexto de 8 mil tokens do modelo local; e programa real só recebe PROPOSTA)
- **Último erro:** ver PONTO_DE_LIGACAO.md
- **Situação:** aberto

## organizar_feedbacks_retirar_da_07dec_001654_3 conferência dos exemplos
- **Pedido:** organizar feedbacks: retirar da fila somente os programas e versões que o doug d (`E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\FILA_PEDIDOS\B99_20261202_1402_organizar_feedbacks_retirar_da.md`)
- **Pasta:** `E:\PROJETOS\TRIANGULO - SUPERVISOR VIGIA FORJA\DESENVOLVIDOS\20261206_2358_organizar_feedbacks_retirar_da`
- **Etapa:** 3 conferência dos exemplos
- **Onde travou:** 1 exemplo(s) ficaram SUSPEITOS (a conta não fechou e os dois modelos discordaram)
- **Último erro:** [["filtrar_fila", [[{"id": 1, "status": "aprovado"}, {"id": 2, "status": "pendente"}]]]]
- **Situação:** aberto
