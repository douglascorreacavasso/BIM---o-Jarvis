# Mapa de código — D:\PROGRAMAS\MY_AI\07_APLICATIVOS_PROTOTIPOS_E_TESTES\BIM
Gerado em 06/12/2026 03:12 por mapa_codigo.py (só leitura). Leia isto antes de abrir arquivos.

**121 arquivos · 1837 funções · 19 classes · 1297 ligações internas**

## Portas de entrada (rodam sozinhos)
- `bim.html` — Falar com o BIM · BIM v2
- `bim_hud.html` — BIM
- `welcome.html` — Bem-vindo ao BIM
- `agentes/animacao-blender/debate_animacao.py` — debate_animacao.py — pipeline de debate especializado do Agente-Animação-Blender.
- `agentes/excel/debate_excel.py` — debate_excel.py — pipeline de debate especializado do agente Excel Analyst.
- `agentes/formula-geometrica/debate_formula.py` — debate_formula.py — pipeline de debate para Agente Formula Geométrica.
- `agentes/js/debate_js.py` — debate_js.py — pipeline de debate especializado do agente JS / TS Builder.
- `agentes/orquestrador-geral/orquestrador_geral.py` — orquestrador_geral.py — coordenação central do conjunto BIM v2 / ARCH-NEURAL.
- `agentes/python/debate_python.py` — debate_python.py — pipeline de debate especializado do agente Python Coder.
- `agentes/revisor-qualidade/revisor_qualidade.py` — revisor_qualidade.py — leitura de logs e geração do relatório semanal +
- `agentes/self-trainer/self_trainer.py` — self_trainer.py — execução de desafios, validação, e fine-tune QLoRA
- `agentes/validador-visual/scoring_model.py` — scoring_model.py — integração CLIP + aesthetic predictor pro Validador-Visual.
- `agentes/word/debate_word.py` — debate_word.py — pipeline de debate especializado do agente Word Writer.
- `app/bim_janela.py` — bim_janela.py — a JANELA do programa BIM (Claude, 16/11/2026; doug: "tem que ser um programa do Windows, não um site").
- `app/bim_programa.py` — bim_programa.py — abre o BIM como PROGRAMA do Windows, em tela cheia (BIM V3.2, Claude, 16/11/2026).
- `bat/BIM_abrir.bat` — abrindo o sistema  - 1 clique
- `bat/BIM_agent_excel.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_games.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_js.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_photo.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_python.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_video.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_agent_word.bat` — localhost:11434/ >nul 2>&1
- `bat/BIM_bridge.py` — BIM_bridge.py — ponte de arquivos locais do BIM.
- `bat/bim_conversas.py` — BIM lê as conversas do doug com o Claude (desta e das outras contas) e CONTINUA o desenvolvimento (Claude, 02/12/2026).
- `bat/bim_gerente.py` — bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- `bat/bim_integrar.py` — BIM, 2º componente do gerente: LIGAR NO PROGRAMA REAL a proposta pronta do Triângulo (Claude, 02/12/2026, pedido do doug:
- `bat/bim_midias.py` — bim_midias.py — o BANCO DE MÍDIAS do BIM, com tags, ligado ao grafo (Claude, 02/12/2026).
- `bat/BIM_proto.bat` — 
- `bat/BIM_pull_models.bat` — Download de Modelos  - 30+ GB
- `bat/BIM_register.bat` — para os botoes do site...
- `bat/BIM_Setup.bat` — Setup e Pre-Requisitos
- `bat/BIM_train.bat` — Treino semanal (QLoRA)
- `bat/BIM_v2_start.bat` — subindo o sistema ...
- `bat/BIM_v2_stop.bat` — desligando ...
- `bat/_backup_28nov_gerente/BIM_bridge.py` — BIM_bridge.py — ponte de arquivos locais do BIM.
- `bat/_backup_29nov_auto/bim_gerente.py` — bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- `bat/_backup_29nov_auto/bim_gerente_antes_conversas_02dez.py` — bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- `bat/_backup_29nov_auto/bim_gerente_antes_integrar_02dez.py` — bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- `bat/_backup_29nov_falhas_executor/bim_gerente.py` — bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- `cerebro/cerebro.py` — cerebro.py — ferramenta de linha de comando pra abrir/analisar/consertar o cerebro.
- `cerebro/conversar.py` — conversar.py — conversar com o cérebro em Python e ENSINAR por correção.
- `cerebro/motor.py` — motor.py — ESPELHO EXECUTÁVEL do cérebro (port fiel de motor_logico.js)
- `cerebro/semear_templates.py` — semear_templates.py — planta NÓS-TEMPLATE no cérebro (a frase vira DADO, não código).
- `conversa_orbital/index.html` — BIM · Conversa orbital
- `docs/gerar_manual_bim.py` — Gera o MANUAL_DO_BIM.docx (manual curto em documento; padrão do doug de 01/12/2026: cada programa tem tour de balões + um manualzinho).
- `motor/bim_imagem_worker.py` — bim_imagem_worker.py — o BIM CRIA imagens do assunto da conversa (Claude, 16/11/2026, pedido do doug: no 488 o
- `motor/bim_voz_worker.py` — bim_voz_worker.py — o OUVIDO e a VOZ do BIM (Claude, 16/11/2026, pedido do doug: conversa só por voz, como no 488).
- `motor/clonar_voz_jarvis_orfeu.py` — clonar_voz_jarvis_orfeu.py — o ORFEU faz o mimetismo da voz do vídeo de referência (488) para o BIM.
- `tela488/index.html` — JARVIS_488_frente_2x
- `tela_circulo/index.html` — BIM · Cérebro
- `testes/bancada_atacantes.py` — Bancada de atacantes automáticos do BIM (Claude, 16/11/2026, padrão do doug: agentes atacando por ciclos).
- `testes/estresse_200.py` — Estresse do BIM: 200 cenários diferentes forçando o que pode quebrar (Claude, 16/11/2026, padrão do doug).
- `testes/medir_modelos.py` — Mede a velocidade REAL de cada modelo do BIM sozinho na placa (Claude, 25/11/2026).
- `testes/teste_acoes.py` — Teste das AÇÕES PELA VOZ do BIM com o modelo de verdade (Claude, 22/11/2026).
- `testes/teste_agenda.py` — Teste da agenda do BIM (bat\bim_agenda.py): entender data e hora faladas. Sem modelo, sem placa, rápido.
- `testes/teste_bim_v3_ollama.py` — Teste do BIM V3 com os modelos locais (Ollama). Escrito por Claude em 15/11/2026.
- `testes/teste_cerebro_paginado.py` — Medição do cérebro antigo do BIM com a leitura com paginação (Claude, 16/11/2026, pedido do doug).
- `testes/teste_conselho.py` — Teste do CONSELHO de agentes do BIM com o modelo de verdade (Claude, 17/11/2026).
- `testes/teste_conversa_completa.py` — Teste COMPLETO da conversa do BIM com os modelos de verdade (Claude, 16/11/2026), como usuário falando:

## Centros (mais ligados: mexer aqui afeta muito)
- `js/app.js:open` — 258 ligações
- `cerebro/motor.py:Cerebro` — 82 ligações
- `js/chat.js:load` — 68 ligações
- `testes/bancada_atacantes.py:anota` — 54 ligações
- `cerebro/motor.py:orr` — 45 ligações
- `bat/bim_gep.py:turno_inicio` — 33 ligações
- `testes/ataques_gerente_29nov.py:add` — 33 ligações
- `workspace/_backups_gerente/20261202_140105_programas_faltantes/bim_gerente.py` — 25 ligações
- `js/app.js:close` — 24 ligações
- `bat/bim_gep.py:turno` — 24 ligações
- `bat/_backup_26nov_modelos/bim_maestro.py` — 21 ligações
- `_backup_antes_threads_audio_06dez/BIM_bridge.py` — 19 ligações
- `bat/bim_agenda.py:pendentes` — 18 ligações
- `bat/BIM_bridge.py:Handler` — 18 ligações
- `bat/bim_gep.py:feedback` — 18 ligações

## Bibliotecas externas mais usadas
os (69), json (65), sys (54), re (46), time (45), urllib (42), subprocess (33), shutil (31), threading (30), datetime (18), tempfile (17), http (17), unicodedata (17), base64 (17), hashlib (16), argparse (14), glob (11), psutil (10), fitz (10), numpy (9)

## Arquivos e o que tem dentro
### _backup_antes_conversa_orbital_04dez/bim_programa.py  (237 linhas)
> bim_programa.py — abre o BIM como PROGRAMA do Windows, em tela cheia (BIM V3.2, Claude, 16/11/2026).
- funcao `log(msg)` linha 52
- funcao `_get(url, timeout)` linha 56
- funcao `bim_ja_aberto()` linha 61
- funcao `ollama_no_ar()` linha 68
- funcao `garantir_ollama()` linha 76
- classe `_Site()` linha 83
- funcao `edge()` linha 92
- funcao `processos_da_janela()` linha 100 — Processos do Edge que usam o perfil próprio do BIM (só esses são do BIM).
- funcao `abrir_janela(url)` linha 121 — Janela nativa (pywebview, como o HIPNO·LAB). Se a venv com pywebview não existir, cai no Edge em modo aplicativo.
- funcao `fechar_janela()` linha 137
- funcao `esperar_janela(proc)` linha 145 — Espera o doug fechar a janela. (No modo Edge, ele às vezes entrega a janela a outro processo do mesmo perfil.)
- funcao `_par_livre()` linha 157 — Tela e ponte em portas vizinhas (ponte = tela + 1). Tenta 8470/8471 e, se ocupadas, 8490/8491, 8492/8493...
- funcao `main()` linha 176
### _backup_antes_orbe_exata_arvore_04dez/BIM_bridge.py  (1242 linhas)
> BIM_bridge.py — ponte de arquivos locais do BIM.
- funcao `eh_texto_simples(caminho)` linha 90
- funcao `eh_lergivel(caminho)` linha 101
- funcao `_ler_texto_bruto(caminho, limite)` linha 106
- funcao `_modelo_visao()` linha 116 — Descobre um modelo de visão instalado no Ollama (pra OCR).
- funcao `_ocr_b64(b64, modelo)` linha 132 — Transcreve o texto de uma imagem (base64 PNG) via modelo de visão.
- funcao `_ocr_pdf(caminho, limite)` linha 147 — PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão.
- funcao `_ocr_imagem(caminho, limite)` linha 170
- funcao `_ler_pdf(caminho, limite, permitir_ocr)` linha 183
- funcao `_ler_docx(caminho, limite)` linha 200
- funcao `_ler_xlsx(caminho, limite)` linha 211
- funcao `_ler_zip(caminho, limite)` linha 232
- funcao `_7z_exe()` linha 257
- funcao `_ler_comprimido(caminho, limite)` linha 265 — RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro.
- funcao `extrair(caminho, limite, permitir_ocr)` linha 293 — Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado).
- funcao `eh_texto(caminho)` linha 325
- funcao `ler_texto(caminho, limite)` linha 329
- funcao `coletar(path, max_arquivos)` linha 333
- funcao `listar_agentes()` linha 408 — Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md).
- funcao `listar(path)` linha 434
- funcao `_db()` linha 452
- funcao `_slug(nome)` linha 467
- funcao `_embed(texto)` linha 474 — Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None.
- funcao `_chunk(texto)` linha 488
- funcao `mem_add(texto, fonte, tipo, projeto)` linha 499 — Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado.
- funcao `mem_ingest_path(path, projeto)` linha 519 — Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto.
- funcao `mem_search(query, k, limiar, projeto)` linha 534 — Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais).
- funcao `mem_stats()` linha 568
- funcao `ingerir_agentes()` linha 577 — Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi).
- funcao `mem_projetos()` linha 595
- funcao `mem_forget(fonte, projeto)` linha 602
- funcao `self_ler()` linha 639
- funcao `self_salvar(novo)` linha 654
- funcao `_dentro_workspace(caminho)` linha 687
- funcao `exec_write(caminho, conteudo)` linha 696
- funcao `exec_run(cmd, timeout)` linha 709
- funcao `exec_ls()` linha 728
- funcao `_v12_no_ar()` linha 751
- funcao `_garantir_v12()` linha 759
- funcao `_v12_teto_gb()` linha 794 — Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB.
- funcao `_v12_paginar(pid)` linha 811
- … mais 11
### _backup_antes_orbe_exata_arvore_04dez/bim_conversas.py  (272 linhas)
> BIM lê as conversas do doug com o Claude (desta e das outras contas) e CONTINUA o desenvolvimento (Claude, 02/12/2026).
- funcao `PASTA_CONVERSAS()` linha 29
- funcao `HIST_OUTRA_CONTA()` linha 33
- funcao `indice()` linha 40 — INDICE_CONVERSAS.md -> [{comecou, ultima, situacao, nerael, titulo, arquivo, relatorio}] (mais recente primeiro).
- funcao `_chaves(f)` linha 61
- funcao `programa_qualquer(texto)` linha 80 — 02/12: os 10 do foco primeiro; senão QUALQUER pasta de E:\PROJETOS cujo nome aparece no texto (Neuróbica, Origami, Tarô,
- funcao `conversas_do_programa(texto)` linha 113 — as conversas que falam do programa (título, pasta de relatório ou o começo do arquivo), mais recente primeiro.
- funcao `_frases_de_falta(texto, fonte, limite)` linha 137
- funcao `_ultimo_dia(arquivo)` linha 146 — o bloco '### <dia mais recente>' do .md da conversa.
- funcao `mexidos_outra_conta(f, n)` linha 153 — últimos arquivos do programa que a conta do claude.ai (Desktop Commander) escreveu/editou.
- funcao `estado_do_programa(texto)` linha 180 — tudo o que o BIM precisa para continuar um programa: conversas, ESTADO.md, o que falta, o que precisa do doug.
- funcao `falas_do_estado(st)` linha 212
- funcao `pedidos_para_continuar(st, maximo, modelo, pedido_explicito)` linha 232 — os primeiros itens do 'falta' (sem os que precisam do doug e sem os que vão contra uma regra) -> pedidos montados.
### _backup_antes_orbe_exata_arvore_04dez/index.html  (63 linhas)
> BIM · Conversa orbital
### _backup_antes_orbe_exata_arvore_04dez/orbital.js  (29 linhas)
> 127.0.0.1:'+(porta+1),$=function(s){return document.querySelector(s)};
- funcao `post()` linha 4
- funcao `get()` linha 5
- funcao `estado()` linha 8
- funcao `medir()` linha 9
- funcao `curva()` linha 11
- funcao `quadro()` linha 12
- funcao `mensagem()` linha 19
- funcao `digitando()` linha 20
- funcao `falar()` linha 21
- funcao `fim()` linha 21
- funcao `enviar()` linha 22
### _backup_antes_orbe_exata_arvore_04dez/orbital_webgl.js  (20 linhas)
- funcao `shader()` linha 13
- funcao `tamanho()` linha 16
- funcao `frame()` linha 17
### _backup_antes_threads_audio_06dez/BIM_bridge.py  (1246 linhas)
> BIM_bridge.py — ponte de arquivos locais do BIM.
- funcao `eh_texto_simples(caminho)` linha 90
- funcao `eh_lergivel(caminho)` linha 101
- funcao `_ler_texto_bruto(caminho, limite)` linha 106
- funcao `_modelo_visao()` linha 116 — Descobre um modelo de visão instalado no Ollama (pra OCR).
- funcao `_ocr_b64(b64, modelo)` linha 132 — Transcreve o texto de uma imagem (base64 PNG) via modelo de visão.
- funcao `_ocr_pdf(caminho, limite)` linha 147 — PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão.
- funcao `_ocr_imagem(caminho, limite)` linha 170
- funcao `_ler_pdf(caminho, limite, permitir_ocr)` linha 183
- funcao `_ler_docx(caminho, limite)` linha 200
- funcao `_ler_xlsx(caminho, limite)` linha 211
- funcao `_ler_zip(caminho, limite)` linha 232
- funcao `_7z_exe()` linha 257
- funcao `_ler_comprimido(caminho, limite)` linha 265 — RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro.
- funcao `extrair(caminho, limite, permitir_ocr)` linha 293 — Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado).
- funcao `eh_texto(caminho)` linha 325
- funcao `ler_texto(caminho, limite)` linha 329
- funcao `coletar(path, max_arquivos)` linha 333
- funcao `listar_agentes()` linha 408 — Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md).
- funcao `listar(path)` linha 434
- funcao `_db()` linha 452
- funcao `_slug(nome)` linha 467
- funcao `_embed(texto)` linha 474 — Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None.
- funcao `_chunk(texto)` linha 488
- funcao `mem_add(texto, fonte, tipo, projeto)` linha 499 — Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado.
- funcao `mem_ingest_path(path, projeto)` linha 519 — Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto.
- funcao `mem_search(query, k, limiar, projeto)` linha 534 — Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais).
- funcao `mem_stats()` linha 568
- funcao `ingerir_agentes()` linha 577 — Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi).
- funcao `mem_projetos()` linha 595
- funcao `mem_forget(fonte, projeto)` linha 602
- funcao `self_ler()` linha 639
- funcao `self_salvar(novo)` linha 654
- funcao `_dentro_workspace(caminho)` linha 687
- funcao `exec_write(caminho, conteudo)` linha 696
- funcao `exec_run(cmd, timeout)` linha 709
- funcao `exec_ls()` linha 728
- funcao `_v12_no_ar()` linha 751
- funcao `_garantir_v12()` linha 759
- funcao `_v12_teto_gb()` linha 794 — Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB.
- funcao `_v12_paginar(pid)` linha 811
- … mais 11
### _backup_antes_threads_audio_06dez/orbital.js  (35 linhas)
> 127.0.0.1:'+(porta+1),$=function(s){return document.querySelector(s)};
- funcao `post()` linha 4
- funcao `get()` linha 5
- funcao `estado()` linha 8
- funcao `medir()` linha 9
- funcao `curva()` linha 11
- funcao `quadro()` linha 12
- funcao `atualizarContexto()` linha 19
- funcao `mensagem()` linha 20
- funcao `digitando()` linha 21
- funcao `falar()` linha 22
- funcao `fim()` linha 22
- funcao `enviar()` linha 23
- funcao `conversaNaArvore()` linha 30
- funcao `noProjeto()` linha 31
### _backup_antes_threads_audio_06dez/orbital_webgl.js  (23 linhas)
> Shaders extraídos sem alterações da orbe enviada pelo Douglas em 04/12/2026. */
- funcao `shader()` linha 7
- funcao `U()` linha 10
- funcao `disparar()` linha 16
- funcao `tamanho()` linha 18
- funcao `quadro()` linha 19
### _backup_antes_validacao_02dez/app__bim_programa.py  (235 linhas)
> bim_programa.py — abre o BIM como PROGRAMA do Windows, em tela cheia (BIM V3.2, Claude, 16/11/2026).
- funcao `log(msg)` linha 50
- funcao `_get(url, timeout)` linha 54
- funcao `bim_ja_aberto()` linha 59
- funcao `ollama_no_ar()` linha 66
- funcao `garantir_ollama()` linha 74
- classe `_Site()` linha 81
- funcao `edge()` linha 90
- funcao `processos_da_janela()` linha 98 — Processos do Edge que usam o perfil próprio do BIM (só esses são do BIM).
- funcao `abrir_janela(url)` linha 119 — Janela nativa (pywebview, como o HIPNO·LAB). Se a venv com pywebview não existir, cai no Edge em modo aplicativo.
- funcao `fechar_janela()` linha 135
- funcao `esperar_janela(proc)` linha 143 — Espera o doug fechar a janela. (No modo Edge, ele às vezes entrega a janela a outro processo do mesmo perfil.)
- funcao `_par_livre()` linha 155 — Tela e ponte em portas vizinhas (ponte = tela + 1). Tenta 8470/8471 e, se ocupadas, 8490/8491, 8492/8493...
- funcao `main()` linha 174
### _backup_antes_validacao_02dez/bat__BIM_bridge.py  (1184 linhas)
> BIM_bridge.py — ponte de arquivos locais do BIM.
- funcao `eh_texto_simples(caminho)` linha 90
- funcao `eh_lergivel(caminho)` linha 101
- funcao `_ler_texto_bruto(caminho, limite)` linha 106
- funcao `_modelo_visao()` linha 116 — Descobre um modelo de visão instalado no Ollama (pra OCR).
- funcao `_ocr_b64(b64, modelo)` linha 132 — Transcreve o texto de uma imagem (base64 PNG) via modelo de visão.
- funcao `_ocr_pdf(caminho, limite)` linha 147 — PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão.
- funcao `_ocr_imagem(caminho, limite)` linha 170
- funcao `_ler_pdf(caminho, limite, permitir_ocr)` linha 183
- funcao `_ler_docx(caminho, limite)` linha 200
- funcao `_ler_xlsx(caminho, limite)` linha 211
- funcao `_ler_zip(caminho, limite)` linha 232
- funcao `_7z_exe()` linha 257
- funcao `_ler_comprimido(caminho, limite)` linha 265 — RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro.
- funcao `extrair(caminho, limite, permitir_ocr)` linha 293 — Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado).
- funcao `eh_texto(caminho)` linha 325
- funcao `ler_texto(caminho, limite)` linha 329
- funcao `coletar(path, max_arquivos)` linha 333
- funcao `listar_agentes()` linha 408 — Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md).
- funcao `listar(path)` linha 434
- funcao `_db()` linha 452
- funcao `_slug(nome)` linha 467
- funcao `_embed(texto)` linha 474 — Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None.
- funcao `_chunk(texto)` linha 488
- funcao `mem_add(texto, fonte, tipo, projeto)` linha 499 — Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado.
- funcao `mem_ingest_path(path, projeto)` linha 519 — Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto.
- funcao `mem_search(query, k, limiar, projeto)` linha 534 — Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais).
- funcao `mem_stats()` linha 568
- funcao `ingerir_agentes()` linha 577 — Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi).
- funcao `mem_projetos()` linha 595
- funcao `mem_forget(fonte, projeto)` linha 602
- funcao `self_ler()` linha 639
- funcao `self_salvar(novo)` linha 654
- funcao `_dentro_workspace(caminho)` linha 687
- funcao `exec_write(caminho, conteudo)` linha 696
- funcao `exec_run(cmd, timeout)` linha 709
- funcao `exec_ls()` linha 728
- funcao `_v12_no_ar()` linha 751
- funcao `_garantir_v12()` linha 759
- funcao `_v12_teto_gb()` linha 794 — Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB.
- funcao `_v12_paginar(pid)` linha 811
- … mais 11
### _backup_antes_validacao_02dez/bat__bim_conversa.py  (202 linhas)
> bim_conversa.py — liga a tela do BIM ao motor multimodal (Claude, 16/11/2026).
- funcao `_memoria_ligada()` linha 28
- funcao `_post(url, obj, timeout)` linha 36
- funcao `_get(url, timeout)` linha 42
- funcao `saude()` linha 50
- funcao `ouvir_e_pensar(wav_b64, historico, projeto, tour_ativo)` linha 55
- funcao `falar(texto, tom, voz)` linha 183
- funcao `imagem(prompt, n)` linha 191
### _backup_antes_validacao_02dez/bat__bim_maestro.py  (333 linhas)
> bim_maestro.py — o MAESTRO da conversa do BIM (Claude, 16/11/2026, comportamento tirado do vídeo 488).
- funcao `_modelo_da_config()` linha 31
- funcao `_pensar_na_conversa()` linha 40
- funcao `sem_pensar(modelo)` linha 53 — {'think': False} só para modelo que pensa escondido (gemma4, qwen3.x); nos outros o campo não vai (alguns recusam).
- funcao `_get(url, timeout)` linha 105
- funcao `modelo_disponivel()` linha 110
- funcao `_config(chave)` linha 129
- funcao `modelo_profundo()` linha 138 — O 27B do modo profundo, se estiver no Ollama; senão None.
- funcao `modo()` linha 148
- funcao `definir_modo(profundo)` linha 152
- funcao `modelo_da_conversa()` linha 157 — Modelo da conversa principal: o 27B no modo profundo (se existir), senão o da fala (gemma4).
- funcao `_sem_acento(s)` linha 164
- funcao `comando_de_modo(texto)` linha 177 — 'sair' | 'entrar' | 'qual' | None. Quem decide é o CÓDIGO (palavras faladas), nunca o modelo.
- funcao `descricao_modo()` linha 191 — Para a tela: qual modo, qual modelo e como trocar.
- funcao `_fala_pronta(texto, palavra, tom)` linha 199
- funcao `trocar_modo(cmd)` linha 205 — Executa o comando de modo e devolve as falas que o BIM diz (sem modelo: resposta instantânea).
- funcao `placa()` linha 222 — O que está na placa de vídeo agora (Ollama /api/ps): nome e GB de cada modelo carregado.
- funcao `_limpar_fala(s)` linha 230
- funcao `_palavra(s, fala)` linha 235
- funcao `pensar(ouvido, historico, modelo, timeout, extra_sistema)` linha 243 — ouvido = o que o doug falou (já transcrito por dentro). historico = [{'quem': 'doug'|'bim', 'fala': ...}].
### _backup_antes_validacao_02dez/js__bim_vivo.js  (339 linhas)
> bim_vivo.js — dá VIDA à réplica do 488 feita no CIS (Claude, 16/11/2026, pedido do doug).
- funcao `$()` linha 14
- funcao `area()` linha 15
- funcao `post()` linha 16
- funcao `get()` linha 20
- funcao `camada()` linha 45
- funcao `guardarModo()` linha 53
- funcao `estado()` linha 54
- funcao `porImagem()` linha 66
- funcao `porNaMesa()` linha 70
- funcao `medir()` linha 83
- funcao `posCone()` linha 92
- funcao `palavraEmPontos()` linha 96
- funcao `formarPalavra()` linha 104
- funcao `desfazer()` linha 110
- funcao `aplicarTela()` linha 113
- funcao `carregarTela()` linha 115
- funcao `quadro()` linha 116
- funcao `posAgente()` linha 137
- funcao `desenharConselho()` linha 139
- funcao `atualizarConselho()` linha 164
- funcao `conferirAgenda()` linha 188
- funcao `conferirGerente()` linha 197
- funcao `acenderNos()` linha 206
- funcao `atualizarContadores()` linha 218
- funcao `barrasMostrar()` linha 222
- funcao `medida()` linha 228
- funcao `tocar()` linha 232
- funcao `falarTudo()` linha 238
- funcao `pedirVoz()` linha 241
- funcao `pedirImg()` linha 243
- funcao `wav16k()` linha 263
- funcao `s()` linha 265
- funcao `ligarOuvido()` linha 273
- funcao `enviar()` linha 301
- funcao `conferir()` linha 323
### _backup_antes_validacao_02dez/motor__bim_voz_worker.py  (181 linhas)
> bim_voz_worker.py — o OUVIDO e a VOZ do BIM (Claude, 16/11/2026, pedido do doug: conversa só por voz, como no 488).
- funcao `_pedacos(texto)` linha 35 — O corte de frases do HIPNO·LAB (fonte única); se a pasta dele sumir, corta por pontuação simples.
- funcao `carregar()` linha 46
- funcao `ouvir(wav_bytes)` linha 63
- funcao `_silabas(p)` linha 89
- funcao `falar(texto, voz, velocidade, temperatura)` linha 93
- classe `H()` linha 134
- funcao `main()` linha 169
### _backup_antes_validacao_02dez/tela488__index.html  (688 linhas)
> JARVIS_488_frente_2x
- funcao `run()` linha 24
- funcao `sha()` linha 27
- funcao `zCamadas()` linha 276
- funcao `corte()` linha 281
- funcao `aviso()` linha 285
- funcao `onda()` linha 288
- funcao `agir()` linha 296
- funcao `caberTexto()` linha 308
- funcao `caber()` linha 311
- funcao `mod()` linha 349
- funcao `cr()` linha 350
- funcao `montar()` linha 352
- funcao `g()` linha 354
- funcao `alca()` linha 357
- funcao `bz()` linha 359
- funcao `posU()` linha 380
- funcao `tempoDeU()` linha 382
- funcao `uDeTempo()` linha 383
- funcao `maisPerto()` linha 384
- funcao `opac()` linha 385
- funcao `hx()` linha 396
- funcao `hsl()` linha 397
- funcao `rgbDe()` linha 400
- funcao `k()` linha 400
- funcao `esfDe()` linha 402
- funcao `zDe()` linha 417
- funcao `frente()` linha 418
- funcao `junc()` linha 422
- funcao `mk()` linha 435
- funcao `aj()` linha 443
- funcao `corLuz()` linha 449
- funcao `rgba()` linha 455
- funcao `desenharLuz()` linha 456
- funcao `noDisco()` linha 461
- funcao `ctxDe()` linha 462
- funcao `passo()` linha 503
- funcao `ajustar()` linha 547
- funcao `lumEm()` linha 564
- funcao `corDoRaio()` linha 567
- funcao `hexRgb()` linha 573
- … mais 15
### _mapa_codigo/mapa.html  (12 linhas)
> Mapa de código · BIM
- funcao `tam()` linha 4
- funcao `laco()` linha 7
### agentes/animacao-blender/debate_animacao.py  (101 linhas)
> debate_animacao.py — pipeline de debate especializado do Agente-Animação-Blender.
- funcao `chamar(modelo, system, prompt)` linha 43
- funcao `construir(pergunta)` linha 58 — Resposta direta do Agente-Animação-Blender, sem debate — usar no dia a dia.
- funcao `debater_script(pergunta)` linha 63 — Construtor -> Crítico de texto (avalia o SCRIPT, antes de renderizar)
### agentes/excel/debate_excel.py  (106 linhas)
> debate_excel.py — pipeline de debate especializado do agente Excel Analyst.
- funcao `chamar(modelo, system, prompt)` linha 44
- funcao `construir(pergunta)` linha 59 — Resposta direta do Excel Analyst, sem debate — usar no dia a dia.
- funcao `debater(pergunta)` linha 64 — Construtor -> Crítico -> Construtor corrige -> resposta final.
### agentes/formula-geometrica/debate_formula.py  (126 linhas)
> debate_formula.py — pipeline de debate para Agente Formula Geométrica.
- funcao `chamar(modelo, system, prompt)` linha 47 — Chama modelo local via Ollama
- funcao `construir(pergunta)` linha 63 — Constructor: gera fórmula e renderiza
- funcao `debater_visual(pergunta, validar_com_vision)` linha 76 — Constructor → renderiza → Critic valida → Constructor corrige.
### agentes/games/debate_games.py  (1 linhas)
### agentes/js/debate_js.py  (104 linhas)
> debate_js.py — pipeline de debate especializado do agente JS / TS Builder.
- funcao `chamar(modelo, system, prompt)` linha 44
- funcao `construir(pergunta)` linha 59 — Resposta direta do JS/TS Builder, sem debate — usar no dia a dia.
- funcao `debater(pergunta)` linha 64 — Construtor -> Crítico -> Construtor corrige -> resposta final.
### agentes/orquestrador-geral/orquestrador_geral.py  (246 linhas)
> orquestrador_geral.py — coordenação central do conjunto BIM v2 / ARCH-NEURAL.
- classe `ResultadoEtapa()` linha 65
- funcao `descarregar_modelo(modelo)` linha 74
- funcao `carregar_modelo(modelo)` linha 78 — Garante que só o modelo necessário está carregado — descarrega o
- funcao `chamar_agente(agente, prompt, system_prompt)` linha 88 — Carrega o modelo do agente (descarregando o anterior) e executa a chamada.
- funcao `chamar_validador(agente_validador, caminho_saida, pedido_original)` linha 109 — Chama o validador correspondente e retorna {aprovado, score, critica}.
- funcao `registrar_feedback(agente, iteracao, critica)` linha 128
- funcao `salvar_padrao_aprovado(agente, descricao, conteudo)` linha 136
- funcao `executar_etapa_com_validacao(agente, prompt, system_prompt, pedido_original, limite_iteracoes)` linha 144 — Executa um agente gerador e, se ele tiver validador correspondente,
- funcao `executar_cadeia(etapas, pedido_original)` linha 199 — Executa uma cadeia de etapas em ordem de dependência (ex. Diretor ->
### agentes/python/debate_python.py  (90 linhas)
> debate_python.py — pipeline de debate especializado do agente Python Coder.
- funcao `chamar(modelo, system, prompt)` linha 37
- funcao `construir(pergunta)` linha 52 — Resposta direta do Python Coder, sem debate — usar no dia a dia.
- funcao `debater(pergunta)` linha 57 — Construtor -> Crítico -> Construtor corrige -> resposta final.
### agentes/revisor-qualidade/revisor_qualidade.py  (244 linhas)
> revisor_qualidade.py — leitura de logs e geração do relatório semanal +
- classe `MetricaAgente()` linha 29
- classe `CandidatoFraqueza()` linha 50
- funcao `_semana_iso(timestamp)` linha 64
- funcao `carregar_logs_feedback(desde)` linha 69 — Carrega todos os arquivos de feedback do Orquestrador-Geral desde a
- funcao `calcular_metricas_por_agente(logs, semana)` linha 93 — Agrupa logs por agente e calcula taxa de aprovação + iterações médias
- funcao `comparar_com_semana_anterior(metricas_atual, metricas_anterior)` linha 126 — Monta a comparação lado a lado pro formato da seção 6 do system_prompt.md.
- funcao `_classificar_tendencia(delta)` linha 155
- funcao `identificar_candidatos_fraqueza(logs_duas_semanas)` linha 165 — Agrupa críticas reprovadas por descrição similar (aproximação simples
- funcao `gerar_relatorio_semanal(semana)` linha 194 — Monta o pacote de dados agregados que o LLM (orientado pelo
- funcao `salvar_relatorio(dados_relatorio)` linha 227
### agentes/self-trainer/self_trainer.py  (288 linhas)
> self_trainer.py — execução de desafios, validação, e fine-tune QLoRA
- classe `ResultadoDesafio()` linha 58
- funcao `executar_desafios(desafios)` linha 65 — Executa cada desafio chamando o agente gerador via Orquestrador-Geral
- funcao `agrupar_dataset_incremental(resultados)` linha 99 — Adiciona os exemplos aprovados ao dataset incremental de cada agente
- funcao `versionar_checkpoint_atual(agente)` linha 124 — Copia o checkpoint/adapter atual pra uma pasta versionada por data,
- funcao `disparar_fine_tune(agente, caminho_dataset)` linha 139 — Dispara o fine-tune QLoRA via Unsloth com os hiperparâmetros padrão.
- funcao `ciclo_completo_fim_de_semana(desafios_aprovados)` linha 220 — Orquestra o fluxo completo: executa desafios -> valida -> agrupa
### agentes/validador-visual/scoring_model.py  (138 linhas)
> scoring_model.py — integração CLIP + aesthetic predictor pro Validador-Visual.
- funcao `_carregar_aesthetic_predictor()` linha 44 — Carrega o regressor linear CLIP+MLP treinado no dataset AVA.
- classe `ScoringVisual()` linha 63 — Calcula score estético 0-10 a partir de embeddings CLIP.
### agentes/word/debate_word.py  (102 linhas)
> debate_word.py — pipeline de debate especializado do agente Word Writer.
- funcao `chamar(modelo, system, prompt)` linha 44
- funcao `construir(pergunta)` linha 59 — Resposta direta do Word Writer, sem debate — usar no dia a dia.
- funcao `debater(pergunta)` linha 64 — Construtor -> Crítico -> Construtor corrige -> resposta final.
### app/bim_janela.py  (38 linhas)
> bim_janela.py — a JANELA do programa BIM (Claude, 16/11/2026; doug: "tem que ser um programa do Windows, não um site").
- funcao `main()` linha 17
### app/bim_programa.py  (238 linhas)
> bim_programa.py — abre o BIM como PROGRAMA do Windows, em tela cheia (BIM V3.2, Claude, 16/11/2026).
- funcao `log(msg)` linha 53
- funcao `_get(url, timeout)` linha 57
- funcao `bim_ja_aberto()` linha 62
- funcao `ollama_no_ar()` linha 69
- funcao `garantir_ollama()` linha 77
- classe `_Site()` linha 84
- funcao `edge()` linha 93
- funcao `processos_da_janela()` linha 101 — Processos do Edge que usam o perfil próprio do BIM (só esses são do BIM).
- funcao `abrir_janela(url)` linha 122 — Janela nativa (pywebview, como o HIPNO·LAB). Se a venv com pywebview não existir, cai no Edge em modo aplicativo.
- funcao `fechar_janela()` linha 138
- funcao `esperar_janela(proc)` linha 146 — Espera o doug fechar a janela. (No modo Edge, ele às vezes entrega a janela a outro processo do mesmo perfil.)
- funcao `_par_livre()` linha 158 — Tela e ponte em portas vizinhas (ponte = tela + 1). Tenta 8470/8471 e, se ocupadas, 8490/8491, 8492/8493...
- funcao `main()` linha 177
### bat/BIM_Setup.bat  (75 linhas)
> Setup e Pre-Requisitos
### bat/BIM_abrir.bat  (122 linhas)
> abrindo o sistema  - 1 clique
### bat/BIM_agent_excel.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_games.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_js.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_photo.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_python.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_video.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_agent_word.bat  (20 linhas)
> localhost:11434/ >nul 2>&1
### bat/BIM_bridge.py  (1256 linhas)
> BIM_bridge.py — ponte de arquivos locais do BIM.
- funcao `eh_texto_simples(caminho)` linha 90
- funcao `eh_lergivel(caminho)` linha 101
- funcao `_ler_texto_bruto(caminho, limite)` linha 106
- funcao `_modelo_visao()` linha 116 — Descobre um modelo de visão instalado no Ollama (pra OCR).
- funcao `_ocr_b64(b64, modelo)` linha 132 — Transcreve o texto de uma imagem (base64 PNG) via modelo de visão.
- funcao `_ocr_pdf(caminho, limite)` linha 147 — PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão.
- funcao `_ocr_imagem(caminho, limite)` linha 170
- funcao `_ler_pdf(caminho, limite, permitir_ocr)` linha 183
- funcao `_ler_docx(caminho, limite)` linha 200
- funcao `_ler_xlsx(caminho, limite)` linha 211
- funcao `_ler_zip(caminho, limite)` linha 232
- funcao `_7z_exe()` linha 257
- funcao `_ler_comprimido(caminho, limite)` linha 265 — RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro.
- funcao `extrair(caminho, limite, permitir_ocr)` linha 293 — Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado).
- funcao `eh_texto(caminho)` linha 325
- funcao `ler_texto(caminho, limite)` linha 329
- funcao `coletar(path, max_arquivos)` linha 333
- funcao `listar_agentes()` linha 408 — Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md).
- funcao `listar(path)` linha 434
- funcao `_db()` linha 452
- funcao `_slug(nome)` linha 467
- funcao `_embed(texto)` linha 474 — Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None.
- funcao `_chunk(texto)` linha 488
- funcao `mem_add(texto, fonte, tipo, projeto)` linha 499 — Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado.
- funcao `mem_ingest_path(path, projeto)` linha 519 — Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto.
- funcao `mem_search(query, k, limiar, projeto)` linha 534 — Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais).
- funcao `mem_stats()` linha 568
- funcao `ingerir_agentes()` linha 577 — Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi).
- funcao `mem_projetos()` linha 595
- funcao `mem_forget(fonte, projeto)` linha 602
- funcao `self_ler()` linha 639
- funcao `self_salvar(novo)` linha 654
- funcao `_dentro_workspace(caminho)` linha 687
- funcao `exec_write(caminho, conteudo)` linha 696
- funcao `exec_run(cmd, timeout)` linha 709
- funcao `exec_ls()` linha 728
- funcao `_v12_no_ar()` linha 751
- funcao `_garantir_v12()` linha 759
- funcao `_v12_teto_gb()` linha 794 — Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB.
- funcao `_v12_paginar(pid)` linha 811
- … mais 11
### bat/BIM_proto.bat  (11 linhas)
### bat/BIM_pull_models.bat  (64 linhas)
> Download de Modelos  - 30+ GB
### bat/BIM_register.bat  (25 linhas)
> para os botoes do site...
### bat/BIM_train.bat  (34 linhas)
> Treino semanal (QLoRA)
### bat/BIM_v2_start.bat  (118 linhas)
> subindo o sistema ...
### bat/BIM_v2_stop.bat  (30 linhas)
> desligando ...
### bat/_backup_26nov_modelos/bim_conversa.py  (154 linhas)
> bim_conversa.py — liga a tela do BIM ao motor multimodal (Claude, 16/11/2026).
- funcao `_memoria_ligada()` linha 26
- funcao `_post(url, obj, timeout)` linha 34
- funcao `_get(url, timeout)` linha 40
- funcao `saude()` linha 48
- funcao `ouvir_e_pensar(wav_b64, historico, projeto)` linha 53
- funcao `falar(texto, tom, voz)` linha 135
- funcao `imagem(prompt, n)` linha 143
### bat/_backup_26nov_modelos/bim_maestro.py  (233 linhas)
> bim_maestro.py — o MAESTRO da conversa do BIM (Claude, 16/11/2026, comportamento tirado do vídeo 488).
- funcao `_modelo_da_config()` linha 31
- funcao `_pensar_na_conversa()` linha 40
- funcao `sem_pensar(modelo)` linha 53 — {'think': False} só para modelo que pensa escondido (gemma4, qwen3.x); nos outros o campo não vai (alguns recusam).
- funcao `_get(url, timeout)` linha 105
- funcao `modelo_disponivel()` linha 110
- funcao `placa()` linha 122 — O que está na placa de vídeo agora (Ollama /api/ps): nome e GB de cada modelo carregado.
- funcao `_limpar_fala(s)` linha 130
- funcao `_palavra(s, fala)` linha 135
- funcao `pensar(ouvido, historico, modelo, timeout, extra_sistema)` linha 143 — ouvido = o que o doug falou (já transcrito por dentro). historico = [{'quem': 'doug'|'bim', 'fala': ...}].
### bat/_backup_26nov_modelos/bim_vivo.js  (314 linhas)
> bim_vivo.js — dá VIDA à réplica do 488 feita no CIS (Claude, 16/11/2026, pedido do doug).
- funcao `$()` linha 14
- funcao `area()` linha 15
- funcao `post()` linha 16
- funcao `get()` linha 20
- funcao `camada()` linha 45
- funcao `estado()` linha 51
- funcao `porImagem()` linha 58
- funcao `porNaMesa()` linha 62
- funcao `medir()` linha 74
- funcao `posCone()` linha 83
- funcao `palavraEmPontos()` linha 87
- funcao `formarPalavra()` linha 95
- funcao `desfazer()` linha 101
- funcao `aplicarTela()` linha 104
- funcao `carregarTela()` linha 106
- funcao `quadro()` linha 107
- funcao `posAgente()` linha 128
- funcao `desenharConselho()` linha 130
- funcao `atualizarConselho()` linha 155
- funcao `conferirAgenda()` linha 179
- funcao `acenderNos()` linha 188
- funcao `atualizarContadores()` linha 200
- funcao `barrasMostrar()` linha 204
- funcao `medida()` linha 210
- funcao `tocar()` linha 214
- funcao `falarTudo()` linha 220
- funcao `pedirVoz()` linha 223
- funcao `pedirImg()` linha 225
- funcao `wav16k()` linha 245
- funcao `s()` linha 247
- funcao `ligarOuvido()` linha 255
- funcao `enviar()` linha 283
- funcao `conferir()` linha 300
### bat/_backup_28nov_gerente/BIM_bridge.py  (1180 linhas)
> BIM_bridge.py — ponte de arquivos locais do BIM.
- funcao `eh_texto_simples(caminho)` linha 90
- funcao `eh_lergivel(caminho)` linha 101
- funcao `_ler_texto_bruto(caminho, limite)` linha 106
- funcao `_modelo_visao()` linha 116 — Descobre um modelo de visão instalado no Ollama (pra OCR).
- funcao `_ocr_b64(b64, modelo)` linha 132 — Transcreve o texto de uma imagem (base64 PNG) via modelo de visão.
- funcao `_ocr_pdf(caminho, limite)` linha 147 — PDF escaneado (sem texto): renderiza cada página e faz OCR pela visão.
- funcao `_ocr_imagem(caminho, limite)` linha 170
- funcao `_ler_pdf(caminho, limite, permitir_ocr)` linha 183
- funcao `_ler_docx(caminho, limite)` linha 200
- funcao `_ler_xlsx(caminho, limite)` linha 211
- funcao `_ler_zip(caminho, limite)` linha 232
- funcao `_7z_exe()` linha 257
- funcao `_ler_comprimido(caminho, limite)` linha 265 — RAR/7z: extrai pra pasta temporária via 7-Zip (se instalado) e lê o texto de dentro.
- funcao `extrair(caminho, limite, permitir_ocr)` linha 293 — Extrai texto de qualquer tipo suportado. Retorna (texto|None, truncado).
- funcao `eh_texto(caminho)` linha 325
- funcao `ler_texto(caminho, limite)` linha 329
- funcao `coletar(path, max_arquivos)` linha 333
- funcao `listar_agentes()` linha 408 — Lê os system prompts REAIS dos agentes no disco (agentes/<id>/system_prompt*.md).
- funcao `listar(path)` linha 434
- funcao `_db()` linha 452
- funcao `_slug(nome)` linha 467
- funcao `_embed(texto)` linha 474 — Gera o vetor de um texto via Ollama. Devolve np.float32 (768) ou None.
- funcao `_chunk(texto)` linha 488
- funcao `mem_add(texto, fonte, tipo, projeto)` linha 499 — Adiciona um texto à memória (com dedup por hash). Retorna nº adicionado.
- funcao `mem_ingest_path(path, projeto)` linha 519 — Lê um arquivo/pasta (reusa coletar), quebra em pedaços e memoriza sob um projeto.
- funcao `mem_search(query, k, limiar, projeto)` linha 534 — Busca semântica. Se `projeto` vier, limita ao projeto + escopo 'geral' (fatos pessoais).
- funcao `mem_stats()` linha 568
- funcao `ingerir_agentes()` linha 577 — Indexa a pasta documentos/ de cada agente no escopo 'agente-<id>' (pula quem já foi).
- funcao `mem_projetos()` linha 595
- funcao `mem_forget(fonte, projeto)` linha 602
- funcao `self_ler()` linha 639
- funcao `self_salvar(novo)` linha 654
- funcao `_dentro_workspace(caminho)` linha 687
- funcao `exec_write(caminho, conteudo)` linha 696
- funcao `exec_run(cmd, timeout)` linha 709
- funcao `exec_ls()` linha 728
- funcao `_v12_no_ar()` linha 751
- funcao `_garantir_v12()` linha 759
- funcao `_v12_teto_gb()` linha 794 — Teto: BIM_CEREBRO_TETO_GB se definido; senão a regra da extração paginada (RAM livre - 3 GB), entre 1 e 2 GB.
- funcao `_v12_paginar(pid)` linha 811
- … mais 11
### bat/_backup_28nov_gerente/bim_conversa.py  (176 linhas)
> bim_conversa.py — liga a tela do BIM ao motor multimodal (Claude, 16/11/2026).
- funcao `_memoria_ligada()` linha 26
- funcao `_post(url, obj, timeout)` linha 34
- funcao `_get(url, timeout)` linha 40
- funcao `saude()` linha 48
- funcao `ouvir_e_pensar(wav_b64, historico, projeto)` linha 53
- funcao `falar(texto, tom, voz)` linha 157
- funcao `imagem(prompt, n)` linha 165
### bat/_backup_28nov_gerente/bim_vivo.js  (324 linhas)
> bim_vivo.js — dá VIDA à réplica do 488 feita no CIS (Claude, 16/11/2026, pedido do doug).
- funcao `$()` linha 14
- funcao `area()` linha 15
- funcao `post()` linha 16
- funcao `get()` linha 20
- funcao `camada()` linha 45
- funcao `guardarModo()` linha 53
- funcao `estado()` linha 54
- funcao `porImagem()` linha 66
- funcao `porNaMesa()` linha 70
- funcao `medir()` linha 82
- funcao `posCone()` linha 91
- funcao `palavraEmPontos()` linha 95
- funcao `formarPalavra()` linha 103
- funcao `desfazer()` linha 109
- funcao `aplicarTela()` linha 112
- funcao `carregarTela()` linha 114
- funcao `quadro()` linha 115
- funcao `posAgente()` linha 136
- funcao `desenharConselho()` linha 138
- funcao `atualizarConselho()` linha 163
- funcao `conferirAgenda()` linha 187
- funcao `acenderNos()` linha 196
- funcao `atualizarContadores()` linha 208
- funcao `barrasMostrar()` linha 212
- funcao `medida()` linha 218
- funcao `tocar()` linha 222
- funcao `falarTudo()` linha 228
- funcao `pedirVoz()` linha 231
- funcao `pedirImg()` linha 233
- funcao `wav16k()` linha 253
- funcao `s()` linha 255
- funcao `ligarOuvido()` linha 263
- funcao `enviar()` linha 291
- funcao `conferir()` linha 309
### bat/_backup_29nov_auto/bim_acoes.py  (564 linhas)
> bim_acoes.py — o BIM AGE no computador a partir da voz (Claude, 22/11/2026 e 25/11/2026).
- funcao `_quando(t)` linha 91
- funcao `_norm(t)` linha 105
- funcao `e_pedido_de_acao(texto)` linha 110
- funcao `_fala(texto, palavra, tom)` linha 126
- funcao `_varrer(raiz, fundo)` linha 132 — Arquivos legíveis da pasta, até `fundo` níveis, parando em _MAX_ITENS (os.scandir: não carrega a lista inteira).
- funcao `_palavras_do_nome(t)` linha 155
- funcao `achar(pasta, nome, k, so_ext)` linha 159 — Os k arquivos da pasta conhecida cujo nome mais bate com o que o doug falou (palavras do nome; desempate: mais novo).
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, num_ctx, timeout)` linha 185
- funcao `_decidir(texto, modelo)` linha 196
- funcao `classificar_resposta(texto)` linha 224 — 'sim' | 'nao' | 'outra' — por CÓDIGO. Dúvida = 'outra' (nunca executa por dúvida). Qualquer palavra de recusa vence o si
- funcao `aguardando(agora)` linha 239 — O que o BIM está esperando o doug confirmar (dict curto) ou None. Plano velho (passou _TTL) é descartado.
- funcao `cancelar()` linha 248
- funcao `_guardar(acao, resumo, dados, pergunta, palavra)` linha 254
- funcao `_nome_seguro(nome, padrao_ext)` linha 261 — Nome de arquivo vindo do modelo -> só letras/números/espaço/_/-, sem pasta, extensão da lista, máx. 60 caracteres.
- funcao `_ext_padrao(texto)` linha 270 — Extensão quando o modelo não deu uma: pelo que o doug pediu (script/programa -> .py; planilha/csv -> .csv; senão .txt).
- funcao `_caminho_livre(nome)` linha 282 — Caminho novo dentro de ESCRITA que não existe ainda ('nome (2).txt' se já existe). None se sair da pasta.
- funcao `_limpar_conteudo(txt)` linha 295
- funcao `_redigir(pedido, nome, modelo)` linha 303
- funcao `revisar_script(caminho)` linha 317 — (ok, motivo). Revisão por palavras: recusa o que apaga, usa rede, chama o sistema ou lê o teclado. NÃO é garantia.
- funcao `_texto_do_lembrete(texto, conteudo)` linha 332 — O que lembrar: o que o modelo achou; se veio vazio, a frase do doug sem "me lembra de".
- funcao `_planejar_agenda(texto, conteudo, quando)` linha 347 — Plano de um lembrete com data e hora (o CÓDIGO entendeu o `quando`; o modelo só deu o texto). Nada é gravado aqui.
- funcao `_planejar(acao, texto, pasta, nome, conteudo, modelo, extrair)` linha 357 — Monta o PLANO de uma ação que escreve/roda e devolve a pergunta falada. Nada é gravado aqui.
- funcao `_executar(p)` linha 392
- funcao `responder_confirmacao(texto, agora)` linha 449 — Chamada ANTES de tudo quando `aguardando()` não é None. Devolve o resultado como `fazer` (falas) ou None quando o doug
- funcao `fazer(texto, modelo, extrair)` linha 484 — Atende um pedido de ação. Devolve um destes:
### bat/_backup_29nov_auto/bim_gerente.py  (1463 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 39
- funcao `_p(nome, padrao)` linha 48 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 53
- funcao `FILA_PEDIDOS()` linha 57
- funcao `PARA_O_CLAUDE()` linha 61
- funcao `EXECUTOR()` linha 65
- funcao `FEEDBACKS()` linha 69
- funcao `PROJETOS()` linha 73
- funcao `ESTADO_GERENTE()` linha 77
- funcao `BACKUPS()` linha 81
- funcao `_norm(t)` linha 105
- funcao `programa_do_texto(texto)` linha 109 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 118
- funcao `regra(chave)` linha 146
- funcao `_recusa(chave, motivo)` linha 150
- funcao `_dentro(caminho, raiz)` linha 155
- funcao `_caminho_limpo(cam)` linha 167 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 188 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 296 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 316 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 347 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 359 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 389 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 395 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 412 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 476
- funcao `_ler_estado()` linha 484
- funcao `_gravar_estado(e)` linha 493
- funcao `fazer_backup(caminho)` linha 501 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 512
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 542 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 567
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 578
- funcao `_nome_curto(s, padrao)` linha 591
- funcao `_lista(v)` linha 598
- funcao `_sem_modelo(texto)` linha 604 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 618 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 628 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 670
- funcao `escrever_pedido(d, pasta, sim)` linha 685 — grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
- … mais 32
### bat/_backup_29nov_auto/bim_gerente_antes_conversas_02dez.py  (1677 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 39
- funcao `_p(nome, padrao)` linha 48 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 53
- funcao `FILA_PEDIDOS()` linha 57
- funcao `PARA_O_CLAUDE()` linha 61
- funcao `EXECUTOR()` linha 65
- funcao `FEEDBACKS()` linha 69
- funcao `PROJETOS()` linha 73
- funcao `ESTADO_GERENTE()` linha 77
- funcao `BACKUPS()` linha 81
- funcao `_norm(t)` linha 105
- funcao `programa_do_texto(texto)` linha 109 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 118
- funcao `regra(chave)` linha 146
- funcao `_recusa(chave, motivo)` linha 150
- funcao `_dentro(caminho, raiz)` linha 155
- funcao `_caminho_limpo(cam)` linha 167 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 188 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 296 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 316 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 347 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 359 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 389 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 395 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 412 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 476
- funcao `_ler_estado()` linha 484
- funcao `_gravar_estado(e)` linha 493
- funcao `fazer_backup(caminho)` linha 501 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 512
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 542 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 567
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 578
- funcao `_nome_curto(s, padrao)` linha 591
- funcao `_lista(v)` linha 598
- funcao `_sem_modelo(texto)` linha 604 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 618 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 628 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 670
- funcao `escrever_pedido(d, pasta, sim)` linha 685 — grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
- … mais 36
### bat/_backup_29nov_auto/bim_gerente_antes_integrar_02dez.py  (1634 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 39
- funcao `_p(nome, padrao)` linha 48 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 53
- funcao `FILA_PEDIDOS()` linha 57
- funcao `PARA_O_CLAUDE()` linha 61
- funcao `EXECUTOR()` linha 65
- funcao `FEEDBACKS()` linha 69
- funcao `PROJETOS()` linha 73
- funcao `ESTADO_GERENTE()` linha 77
- funcao `BACKUPS()` linha 81
- funcao `_norm(t)` linha 105
- funcao `programa_do_texto(texto)` linha 109 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 118
- funcao `regra(chave)` linha 146
- funcao `_recusa(chave, motivo)` linha 150
- funcao `_dentro(caminho, raiz)` linha 155
- funcao `_caminho_limpo(cam)` linha 167 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 188 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 296 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 316 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 347 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 359 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 389 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 395 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 412 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 476
- funcao `_ler_estado()` linha 484
- funcao `_gravar_estado(e)` linha 493
- funcao `fazer_backup(caminho)` linha 501 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 512
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 542 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 567
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 578
- funcao `_nome_curto(s, padrao)` linha 591
- funcao `_lista(v)` linha 598
- funcao `_sem_modelo(texto)` linha 604 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 618 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 628 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 670
- funcao `escrever_pedido(d, pasta, sim)` linha 685 — grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
- … mais 36
### bat/_backup_29nov_falhas_executor/bim_acoes.py  (558 linhas)
> bim_acoes.py — o BIM AGE no computador a partir da voz (Claude, 22/11/2026 e 25/11/2026).
- funcao `_quando(t)` linha 91
- funcao `_norm(t)` linha 105
- funcao `e_pedido_de_acao(texto)` linha 110
- funcao `_fala(texto, palavra, tom)` linha 126
- funcao `_varrer(raiz, fundo)` linha 132 — Arquivos legíveis da pasta, até `fundo` níveis, parando em _MAX_ITENS (os.scandir: não carrega a lista inteira).
- funcao `_palavras_do_nome(t)` linha 155
- funcao `achar(pasta, nome, k, so_ext)` linha 159 — Os k arquivos da pasta conhecida cujo nome mais bate com o que o doug falou (palavras do nome; desempate: mais novo).
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, num_ctx, timeout)` linha 185
- funcao `_decidir(texto, modelo)` linha 196
- funcao `classificar_resposta(texto)` linha 221 — 'sim' | 'nao' | 'outra' — por CÓDIGO. Dúvida = 'outra' (nunca executa por dúvida). Qualquer palavra de recusa vence o si
- funcao `aguardando(agora)` linha 233 — O que o BIM está esperando o doug confirmar (dict curto) ou None. Plano velho (passou _TTL) é descartado.
- funcao `cancelar()` linha 242
- funcao `_guardar(acao, resumo, dados, pergunta, palavra)` linha 248
- funcao `_nome_seguro(nome, padrao_ext)` linha 255 — Nome de arquivo vindo do modelo -> só letras/números/espaço/_/-, sem pasta, extensão da lista, máx. 60 caracteres.
- funcao `_ext_padrao(texto)` linha 264 — Extensão quando o modelo não deu uma: pelo que o doug pediu (script/programa -> .py; planilha/csv -> .csv; senão .txt).
- funcao `_caminho_livre(nome)` linha 276 — Caminho novo dentro de ESCRITA que não existe ainda ('nome (2).txt' se já existe). None se sair da pasta.
- funcao `_limpar_conteudo(txt)` linha 289
- funcao `_redigir(pedido, nome, modelo)` linha 297
- funcao `revisar_script(caminho)` linha 311 — (ok, motivo). Revisão por palavras: recusa o que apaga, usa rede, chama o sistema ou lê o teclado. NÃO é garantia.
- funcao `_texto_do_lembrete(texto, conteudo)` linha 326 — O que lembrar: o que o modelo achou; se veio vazio, a frase do doug sem "me lembra de".
- funcao `_planejar_agenda(texto, conteudo, quando)` linha 341 — Plano de um lembrete com data e hora (o CÓDIGO entendeu o `quando`; o modelo só deu o texto). Nada é gravado aqui.
- funcao `_planejar(acao, texto, pasta, nome, conteudo, modelo, extrair)` linha 351 — Monta o PLANO de uma ação que escreve/roda e devolve a pergunta falada. Nada é gravado aqui.
- funcao `_executar(p)` linha 386
- funcao `responder_confirmacao(texto, agora)` linha 443 — Chamada ANTES de tudo quando `aguardando()` não é None. Devolve o resultado como `fazer` (falas) ou None quando o doug
- funcao `fazer(texto, modelo, extrair)` linha 478 — Atende um pedido de ação. Devolve um destes:
### bat/_backup_29nov_falhas_executor/bim_gerente.py  (1028 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 39
- funcao `_p(nome, padrao)` linha 48 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 53
- funcao `FILA_PEDIDOS()` linha 57
- funcao `PARA_O_CLAUDE()` linha 61
- funcao `EXECUTOR()` linha 65
- funcao `FEEDBACKS()` linha 69
- funcao `PROJETOS()` linha 73
- funcao `ESTADO_GERENTE()` linha 77
- funcao `BACKUPS()` linha 81
- funcao `_norm(t)` linha 105
- funcao `programa_do_texto(texto)` linha 109 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 118
- funcao `regra(chave)` linha 146
- funcao `_recusa(chave, motivo)` linha 150
- funcao `_dentro(caminho, raiz)` linha 155
- funcao `conferir(acao)` linha 167 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `pedido_proibido(texto)` linha 225 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 253
- funcao `_ler_estado()` linha 261
- funcao `_gravar_estado(e)` linha 270
- funcao `fazer_backup(caminho)` linha 278 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 289
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout)` linha 319
- funcao `_nome_curto(s, padrao)` linha 332
- funcao `_lista(v)` linha 339
- funcao `_sem_modelo(texto)` linha 345 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `montar_pedido(texto, modelo, origem)` linha 359 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 401
- funcao `escrever_pedido(d, pasta, sim)` linha 416 — grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
- funcao `_registrar(o_que, dados)` linha 435
- funcao `PEDIDOS_DO_DOUG()` linha 443
- funcao `ler_pedidos_do_doug(caminho)` linha 447 — PEDIDOS_DO_DOUG.md: cada linha que começa com '- ' (ou cada bloco '## ') é um pedido. Devolve só os NOVOS
- funcao `feedbacks_novos(desde)` linha 480 — arquivos .md/.txt do doug em Feedbacks (até 2 níveis) mudados depois da última olhada do BIM.
- funcao `marcar_vistos(hashes, feedbacks_ate)` linha 499
- funcao `mudar_prioridade_ficha(ficha_id, nova, sim)` linha 508 — muda o campo "prioridade" de uma ficha do executor. Só com o sim do doug (regra 10) e com backup (regra 3).
- funcao `ESTADO_AGORA()` linha 531
- funcao `ler_estado_agora(caminho)` linha 538 — ESTADO_AGORA.txt do executor -> {'feito_em', 'trava', 'agora', 'fichas': [{id, dono, situacao, detalhe, tentativas}],
- funcao `_falar_id(i)` linha 572
- funcao `_prio_de(texto)` linha 576
- … mais 18
### bat/bim_acoes.py  (730 linhas)
> bim_acoes.py — o BIM AGE no computador a partir da voz (Claude, 22/11/2026 e 25/11/2026).
- funcao `_quando(t)` linha 98
- funcao `_norm(t)` linha 112
- funcao `e_pedido_de_acao(texto)` linha 117
- funcao `_fala(texto, palavra, tom)` linha 135
- funcao `_varrer(raiz, fundo)` linha 141 — Arquivos legíveis da pasta, até `fundo` níveis, parando em _MAX_ITENS (os.scandir: não carrega a lista inteira).
- funcao `_palavras_do_nome(t)` linha 164
- funcao `achar(pasta, nome, k, so_ext)` linha 168 — Os k arquivos da pasta conhecida cujo nome mais bate com o que o doug falou (palavras do nome; desempate: mais novo).
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, num_ctx, timeout)` linha 194
- funcao `_decidir(texto, modelo)` linha 205
- funcao `classificar_resposta(texto)` linha 233 — 'sim' | 'nao' | 'outra' — por CÓDIGO. Dúvida = 'outra' (nunca executa por dúvida). Qualquer palavra de recusa vence o si
- funcao `aguardando(agora)` linha 248 — O que o BIM está esperando o doug confirmar (dict curto) ou None. Plano velho (passou _TTL) é descartado.
- funcao `cancelar()` linha 257
- funcao `_auditar(evento)` linha 270 — Uma linha por evento em AUDITORIA\acoes_AAAAMM.jsonl (plano, resposta falada, execução, cancelamento, eco ignorado). Nun
- funcao `_guardar(acao, resumo, dados, pergunta, palavra)` linha 283
- funcao `_nome_seguro(nome, padrao_ext)` linha 291 — Nome de arquivo vindo do modelo -> só letras/números/espaço/_/-, sem pasta, extensão da lista, máx. 60 caracteres.
- funcao `_ext_padrao(texto)` linha 300 — Extensão quando o modelo não deu uma: pelo que o doug pediu (script/programa -> .py; planilha/csv -> .csv; senão .txt).
- funcao `_caminho_livre(nome)` linha 312 — Caminho novo dentro de ESCRITA que não existe ainda ('nome (2).txt' se já existe). None se sair da pasta.
- funcao `_limpar_conteudo(txt)` linha 325
- funcao `_redigir(pedido, nome, modelo)` linha 333
- funcao `revisar_script(caminho)` linha 347 — (ok, motivo). Revisão por palavras: recusa o que apaga, usa rede, chama o sistema ou lê o teclado. NÃO é garantia.
- funcao `_texto_do_lembrete(texto, conteudo)` linha 362 — O que lembrar: o que o modelo achou; se veio vazio, a frase do doug sem "me lembra de".
- funcao `_planejar_agenda(texto, conteudo, quando, repete)` linha 379 — Plano de um lembrete com data e hora (o CÓDIGO entendeu o `quando`; o modelo só deu o texto). Nada é gravado aqui.
- funcao `_adiar(texto)` linha 396 — Soneca do último lembrete falado: "adia meia hora", "adia 15 minutos", "adia 2 horas", "adia pra amanhã". Sem "sim": só 
- funcao `_planejar_cancelar_lembrete(texto)` linha 414
- funcao `_planejar(acao, texto, pasta, nome, conteudo, modelo, extrair)` linha 425 — Monta o PLANO de uma ação que escreve/roda e devolve a pergunta falada. Nada é gravado aqui.
- funcao `_capturar_tela()` linha 460 — Foto da tela inteira em JPEG base64, no máximo 1280 px de largura, SÓ na memória (nada vai para o disco). Levanta erro s
- funcao `_modelo_visao()` linha 479
- funcao `_cortar_frase(s, limite)` linha 492
- funcao `_olhar_a_tela(pergunta)` linha 501 — Tira a foto da tela (memória), pede ao modelo de visão local e fala a resposta. Nada é salvo; a imagem só vai para o Oll
- funcao `_executar(p)` linha 530
- funcao `responder_confirmacao(texto, agora)` linha 597 — Chamada ANTES de tudo quando `aguardando()` não é None. Devolve o resultado como `fazer` (falas) ou None quando o doug
- funcao `fazer(texto, modelo, extrair)` linha 639 — Atende um pedido de ação. Devolve um destes:
### bat/bim_agenda.py  (304 linhas)
> bim_agenda.py — agenda e lembretes falados do BIM (Claude, 26/11/2026).
- funcao `_n(t)` linha 30
- funcao `_num(s)` linha 36
- funcao `interpretar_quando(texto, agora)` linha 45 — -> datetime (sem fuso, hora local) ou None quando não há data/hora clara OU quando já passou.
- funcao `falar_quando(q, agora)` linha 144
- funcao `_ler()` linha 161
- funcao `_gravar(itens)` linha 170
- funcao `interpretar_repeticao(texto)` linha 184 — -> None | {'tipo': 'diario'|'uteis'|'semanal', 'dia': 0..6 (só no semanal)}. Só reconhece o que está falado; senão None 
- funcao `falar_repeticao(r)` linha 197
- funcao `proxima_ocorrencia(quando, repete, depois_de)` linha 207 — Primeira ocorrência de uma repetição depois de `depois_de` (a partir de `quando`). Pula as que passaram (PC desligado).
- funcao `adicionar(texto, quando, agora, repete)` linha 222 — Grava um lembrete. `quando` = datetime. `repete` = interpretar_repeticao(...) ou None. Devolve o item. Texto limpo, até 
- funcao `pendentes(limite, agora)` linha 243 — Próximos lembretes ainda não avisados, do mais cedo para o mais tarde.
- funcao `vencidos(agora, marcar)` linha 251 — Lembretes cuja hora chegou e ainda não foram falados. Com marcar=True o lembrete único vira "avisado" (fala uma vez só) 
- funcao `adiar_ultimo(minutos, agora)` linha 276 — Soneca: recria como lembrete ÚNICO, daqui a `minutos`, o último lembrete que foi falado (o mais recente em `avisado_em`)
- funcao `cancelar_lembretes(palavras)` linha 288 — Apaga os lembretes ainda pendentes cujo texto tem TODAS as `palavras` (lista de palavras de 3+ letras, sem acento). Devo
### bat/bim_conselho.py  (204 linhas)
> bim_conselho.py — o CONSELHO DE AGENTES do BIM (Claude, 17/11/2026, pedido do doug: "multi agentes igual o outro
- funcao `_chamar(modelo, sistema, usuario, n)` linha 57
- funcao `passo()` linha 69 — Um agente fala (o próximo do círculo). Devolve o evento ou None.
- funcao `_guardar(ev, tema)` linha 133 — Registro do círculo como ARQUIVO-ALVO (saída de modelo), nunca no grafo.
- funcao `_laco()` linha 143
- funcao `iniciar()` linha 154
- funcao `estado(desde)` linha 162
- funcao `ligar(ligado)` linha 171
- funcao `tema(t, tarefa)` linha 176
- funcao `conversa_comecou(texto)` linha 187 — A conversa tem prioridade: o círculo para enquanto o BIM ouve e responde, e depois discute o que o doug disse.
- funcao `conversa_terminou()` linha 195
- funcao `pegar_avisos()` linha 200
### bat/bim_conversa.py  (235 linhas)
> bim_conversa.py — liga a tela do BIM ao motor multimodal (Claude, 16/11/2026).
- funcao `_memoria_ligada()` linha 28
- funcao `_post(url, obj, timeout)` linha 36
- funcao `_get(url, timeout)` linha 42
- funcao `saude()` linha 50
- funcao `ouvir_e_pensar(wav_b64, historico, projeto, tour_ativo, texto_direto)` linha 55 — 02/12 (validação do BIM): a resposta sai como antes e, por cima, cada fala ganha os TERMOS que ela liga no grafo
- funcao `_multimodal(r)` linha 68
- funcao `_ouvir_e_pensar(wav_b64, historico, projeto, tour_ativo, texto_direto)` linha 85
- funcao `falar(texto, tom, voz)` linha 216
- funcao `imagem(prompt, n)` linha 224
### bat/bim_conversas.py  (293 linhas)
> BIM lê as conversas do doug com o Claude (desta e das outras contas) e CONTINUA o desenvolvimento (Claude, 02/12/2026).
- funcao `PASTA_CONVERSAS()` linha 29
- funcao `HIST_OUTRA_CONTA()` linha 33
- funcao `indice()` linha 40 — INDICE_CONVERSAS.md -> [{comecou, ultima, situacao, nerael, titulo, arquivo, relatorio}] (mais recente primeiro).
- funcao `_chaves(f)` linha 61
- funcao `programa_qualquer(texto)` linha 80 — 02/12: os 10 do foco primeiro; senão QUALQUER pasta de E:\PROJETOS cujo nome aparece no texto (Neuróbica, Origami, Tarô,
- funcao `conversas_do_programa(texto)` linha 113 — as conversas que falam do programa (título, pasta de relatório ou o começo do arquivo), mais recente primeiro.
- funcao `arvore()` linha 131 — Árvore da interface: cada projeto contém suas conversas; o restante fica em 'Sem projeto'.
- funcao `_frases_de_falta(texto, fonte, limite)` linha 158
- funcao `_ultimo_dia(arquivo)` linha 167 — o bloco '### <dia mais recente>' do .md da conversa.
- funcao `mexidos_outra_conta(f, n)` linha 174 — últimos arquivos do programa que a conta do claude.ai (Desktop Commander) escreveu/editou.
- funcao `estado_do_programa(texto)` linha 201 — tudo o que o BIM precisa para continuar um programa: conversas, ESTADO.md, o que falta, o que precisa do doug.
- funcao `falas_do_estado(st)` linha 233
- funcao `pedidos_para_continuar(st, maximo, modelo, pedido_explicito)` linha 253 — os primeiros itens do 'falta' (sem os que precisam do doug e sem os que vão contra uma regra) -> pedidos montados.
### bat/bim_gep.py  (508 linhas)
> bim_gep.py — o grafo de aprendizado do BIM (contrato GEP V1).
- funcao `_limpo(s, n)` linha 82 — Texto seguro: NFC, sem surrogates soltos, cortado.
- funcao `_norm(s)` linha 89
- funcao `_tokens(texto)` linha 110
- funcao `_acha(tok, pista)` linha 115
- funcao `_negado(tok, i)` linha 120 — Negação até 3 palavras antes, sem pontuação no meio ("não, tá errado" não é negação: é interjeição).
- funcao `classificar(texto)` linha 130 — 'errado', 'certo' ou 'nenhum'.
- funcao `palavras(texto, maximo)` linha 182 — Palavras-chave do pedido (sem acento, sem palavras vazias), na ordem em que aparecem, sem repetir id.
- funcao `abrir(caminho)` linha 199 — Abre (uma vez) o grafo do BIM e semeia a estrutura base se ainda não existe.
- funcao `_semear(g)` linha 217
- funcao `_com_retentativa(fn)` linha 239 — Grafo travado por outro programa ou disco que sumiu: tenta de novo 3 vezes e, se não der, devolve erro.
- funcao `_ferramentas_ok(ferramentas)` linha 272
- funcao `turno_inicio(texto, rota, modelo, especialista, ferramentas, projeto, caminho)` linha 283 — Cria o episódio NO INÍCIO do pedido. Devolve {'ok', 'ep', 'nos'}. A resposta entra depois (turno_resposta).
- funcao `_salvar_resposta(resposta, modelo)` linha 322 — Resposta do modelo = arquivo-alvo (nunca conhecimento). Nome único; nunca sobrescreve. Devolve o caminho ou None.
- funcao `turno_resposta(ep, resposta, modelo, caminho)` linha 338 — Guarda a resposta do modelo como arquivo-alvo e liga ao episódio (caminho + sha256 no episódio).
- funcao `turno(texto, rota, modelo, especialista, ferramentas, projeto, resposta, caminho)` linha 359 — Os dois de uma vez (compatibilidade e testes).
- funcao `_desfazer(g, nos, delta_ant)` linha 369
- funcao `feedback(ep, nota, texto, origem, caminho)` linha 376 — Avalia UM episódio dito pelo cliente. Nota de 0 a 1; 0,5 não faz nada; repetir só troca a nota.
- funcao `feedback_por_texto(texto, ep, caminho)` linha 408 — Se a mensagem nova do doug é uma correção ou um elogio, avalia o episódio que o CLIENTE informou.
- funcao `sugerir(texto, caminho)` linha 422 — Pelo que já aprendeu: dado o pedido, qual especialista/intenção deu certo com essas palavras.
- funcao `grafo(limite, incluir, caminho)` linha 455 — Nós mais fortes (mais usados e aprovados) + os nós pedidos em `incluir` (o pedido atual), para a tela.
- funcao `stats(caminho)` linha 485
- funcao `fechar()` linha 499
### bat/bim_gerente.py  (1790 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 40
- funcao `_p(nome, padrao)` linha 49 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 54
- funcao `FILA_PEDIDOS()` linha 58
- funcao `PARA_O_CLAUDE()` linha 62
- funcao `EXECUTOR()` linha 66
- funcao `FEEDBACKS()` linha 70
- funcao `PROJETOS()` linha 74
- funcao `ESTADO_GERENTE()` linha 78
- funcao `BACKUPS()` linha 82
- funcao `ESTADO_CONSUMO_FILA()` linha 86
- funcao `_norm(t)` linha 110
- funcao `programa_do_texto(texto)` linha 114 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 123
- funcao `regra(chave)` linha 151
- funcao `_recusa(chave, motivo)` linha 155
- funcao `_dentro(caminho, raiz)` linha 160
- funcao `_caminho_limpo(cam)` linha 172 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 193 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 302 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 322 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 353 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 365 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 395 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 401 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 418 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 482
- funcao `_ler_estado()` linha 490
- funcao `_gravar_estado(e)` linha 499
- funcao `fazer_backup(caminho)` linha 507 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 518
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 548 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 573
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 584
- funcao `_nome_curto(s, padrao)` linha 597
- funcao `_lista(v)` linha 604
- funcao `_sem_modelo(texto)` linha 610 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 624 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 634 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 676
- … mais 40
### bat/bim_habilidades.py  (148 linhas)
> bim_habilidades.py — HABILIDADES do BIM por voz (Claude, 18/11/2026).
- funcao `_ler(caminho, maximo)` linha 52 — Leitura paginada: só o primeiro pedaço do arquivo (os prompts têm < 11 KB; nada grande entra na RAM).
- funcao `_prompt(aid)` linha 61
- funcao `_secoes(texto, quais)` linha 71 — Pega as seções que dizem QUEM é e COMO trabalha (não as de formato de resposta escrita: aqui a saída é voz).
- funcao `_tokens(t)` linha 83
- funcao `lista()` linha 87 — Catálogo curto (nome + quando usar) das habilidades que existem de verdade no disco.
- funcao `escolher(texto)` linha 92 — Qual habilidade usar para o que o doug disse. 1º o que o grafo já aprendeu com as notas dele; 2º as palavras.
- funcao `_consulta(aid, texto, maximo)` linha 114 — Do documentos/ do agente, o trecho que mais tem a ver com o pedido (consulta simples por palavras, sem modelo).
- funcao `instrucoes(hab, texto)` linha 131 — Texto que entra no sistema do maestro quando a habilidade é escolhida.
### bat/bim_integrar.py  (196 linhas)
> BIM, 2º componente do gerente: LIGAR NO PROGRAMA REAL a proposta pronta do Triângulo (Claude, 02/12/2026, pedido do doug:
- funcao `DESENVOLVIDOS()` linha 34
- funcao `_ler_json(c)` linha 38
- funcao `_alvo_do_ponto(pasta)` linha 46
- funcao `_marca_do_script(script)` linha 51
- funcao `aplicadas()` linha 56
- funcao `propostas()` linha 60 — cada entrega do Triângulo pronta para ligar: {nome, pasta, programa, tipo, alvo, ja_ligada, situacao, titulo}.
- funcao `achar(texto)` linha 86 — 'aplica a proposta do HEM' / 'cis_marca_passos' -> a proposta (a mais nova que bate) ou None.
- funcao `_conferir_arquivo(c)` linha 102 — o arquivo do programa continua abrindo? -> (ok, detalhe)
- funcao `aplicar(p, sim)` linha 124 — liga a proposta p (de propostas()). Devolve {'ok', 'feito', 'detalhe', ...}. Nunca deixa o programa quebrado.
- funcao `_marcar_resolvido_no_claude(nome)` linha 178 — a pendência '<nome>_... integrar no programa real' do PARA_O_CLAUDE.md vira 'resolvido (BIM)' (com backup).
### bat/bim_maestro.py  (335 linhas)
> bim_maestro.py — o MAESTRO da conversa do BIM (Claude, 16/11/2026, comportamento tirado do vídeo 488).
- funcao `_modelo_da_config()` linha 31
- funcao `_pensar_na_conversa()` linha 40
- funcao `sem_pensar(modelo)` linha 53 — {'think': False} só para modelo que pensa escondido (gemma4, qwen3.x); nos outros o campo não vai (alguns recusam).
- funcao `_get(url, timeout)` linha 107
- funcao `modelo_disponivel()` linha 112
- funcao `_config(chave)` linha 131
- funcao `modelo_profundo()` linha 140 — O 27B do modo profundo, se estiver no Ollama; senão None.
- funcao `modo()` linha 150
- funcao `definir_modo(profundo)` linha 154
- funcao `modelo_da_conversa()` linha 159 — Modelo da conversa principal: o 27B no modo profundo (se existir), senão o da fala (gemma4).
- funcao `_sem_acento(s)` linha 166
- funcao `comando_de_modo(texto)` linha 179 — 'sair' | 'entrar' | 'qual' | None. Quem decide é o CÓDIGO (palavras faladas), nunca o modelo.
- funcao `descricao_modo()` linha 193 — Para a tela: qual modo, qual modelo e como trocar.
- funcao `_fala_pronta(texto, palavra, tom)` linha 201
- funcao `trocar_modo(cmd)` linha 207 — Executa o comando de modo e devolve as falas que o BIM diz (sem modelo: resposta instantânea).
- funcao `placa()` linha 224 — O que está na placa de vídeo agora (Ollama /api/ps): nome e GB de cada modelo carregado.
- funcao `_limpar_fala(s)` linha 232
- funcao `_palavra(s, fala)` linha 237
- funcao `pensar(ouvido, historico, modelo, timeout, extra_sistema)` linha 245 — ouvido = o que o doug falou (já transcrito por dentro). historico = [{'quem': 'doug'|'bim', 'fala': ...}].
### bat/bim_memoria.py  (107 linhas)
> bim_memoria.py — o BIM lembra das conversas de um dia para o outro (Claude, 18/11/2026).
- funcao `_arq(quando)` linha 26
- funcao `_tok(t)` linha 30
- funcao `guardar(doug, falas)` linha 34
- funcao `_turnos()` linha 49 — Turnos do mês atual e do anterior, do mais antigo para o mais novo (só o fim de cada arquivo).
- funcao `retomar(n)` linha 74 — Histórico no formato do maestro, para quando a tela abre sem histórico.
- funcao `lembrar(texto, k, fora_dos_ultimos)` linha 85 — Turnos antigos parecidos com o assunto de agora (não os mais recentes, que já estão no histórico).
- funcao `para_o_sistema(texto)` linha 100 — Trecho que entra no sistema do maestro: o que o doug e o BIM já conversaram sobre esse assunto.
### bat/bim_midias.py  (293 linhas)
> bim_midias.py — o BANCO DE MÍDIAS do BIM, com tags, ligado ao grafo (Claude, 02/12/2026).
- funcao `_sem_acento(s)` linha 46
- funcao `termos_de(texto, maximo)` linha 50 — Palavras do texto, sem acento, sem palavras vazias, >= 3 letras, na ordem e sem repetir.
- funcao `_stop_n()` linha 67
- funcao `_contar(texto)` linha 74
- funcao `_ler(p)` linha 84
- funcao `_abrir()` linha 94
- funcao `indexar()` linha 105 — Lê o acervo (só leitura) e refaz o índice de mídias e tags.
- funcao `_con()` linha 155
- funcao `buscar(termos, k, evitar)` linha 161 — Mídias do banco que batem com os termos (lista de palavras ou texto). Devolve [{id, titulo, imagem, video,
- funcao `arquivo(mid, tipo)` linha 197 — Caminho do arquivo da mídia (imagem ou video) — só do banco, nunca um caminho vindo de fora.
- funcao `registrar(midias, ep, caminho)` linha 209 — Realimenta o grafo: cada mídia puxada vira nó (camada 'midias') e cada termo que a puxou ganha a aresta
- funcao `vizinhos(termos, por_termo, caminho)` linha 244 — Só leitura do grafo do BIM: os nós das palavras ditas e os vizinhos REAIS de cada uma (arestas mais usadas).
- funcao `stats()` linha 274
### bat/bim_tela.py  (238 linhas)
> bim_tela.py — o BIM melhora a PRÓPRIA TELA quando o doug aponta o que quer (Claude, 18/11/2026).
- funcao `_ler()` linha 74
- funcao `_gravar(d)` linha 85
- funcao `e_pedido_de_tela(texto)` linha 93
- funcao `validar(bruto)` linha 104 — Do que o modelo propôs, só passa o que está na lista. Devolve (css_ok, parametros_ok, recusados).
- funcao `estado()` linha 146 — O que a tela aplica: CSS montado + parâmetros (o último pedido vence).
- funcao `_anotar_pedido(texto, motivo)` linha 159
- funcao `_fala(texto, palavra, tom)` linha 188
- funcao `pedir(texto, modelo)` linha 194 — Atende um pedido de tela. Devolve {'ok', 'falas', 'tela': estado(), 'mudou': bool}.
### bat/bim_tour.py  (46 linhas)
> bim_tour.py — comandos de VOZ do tour guiado do BIM (Claude, 01/12/2026).
- funcao `_n(t)` linha 13
- funcao `interpretar(texto, ativo)` linha 33 — -> None (não é comando de tour) ou {'tour': 'iniciar'|'proximo'|'voltar'|'repetir'|'pausar'|'continuar'|'sair', 'falas':
### bim.html  (164 linhas)
> Falar com o BIM · BIM v2
- funcao `bimTrainData()` linha 160
- funcao `bimLearn()` linha 160
### bim_hud.html  (316 linhas)
> BIM
- funcao `$()` linha 155
- funcao `esc()` linha 156
- funcao `hora()` linha 157
- funcao `anotar()` linha 161
- funcao `porImagem()` linha 165
- funcao `mostrarPalavra()` linha 177
- funcao `hash()` linha 188
- funcao `medir()` linha 189
- funcao `posicionar()` linha 193
- funcao `pintarBase()` linha 201
- funcao `montar()` linha 212
- funcao `acender()` linha 220
- funcao `acordar()` linha 227
- funcao `quadro()` linha 228
- funcao `pill()` linha 246
- funcao `atualizarGrafo()` linha 248
- funcao `atualizar()` linha 251
- funcao `relogio()` linha 298
- funcao `sair()` linha 300
### cerebro/cerebro.py  (142 linhas)
> cerebro.py — ferramenta de linha de comando pra abrir/analisar/consertar o cerebro.
- funcao `_uso()` linha 21
- funcao `cmd_decompilar(args)` linha 26
- funcao `cmd_recompilar(args)` linha 34
- funcao `cmd_verificar(args)` linha 42
- funcao `cmd_diagnostico(args)` linha 56
- funcao `cmd_no(args)` linha 67
- funcao `_resumo_humano(rel)` linha 89
- funcao `main()` linha 134
### cerebro/conversar.py  (77 linhas)
> conversar.py — conversar com o cérebro em Python e ENSINAR por correção.
- funcao `_sums(c)` linha 33
- funcao `main()` linha 39
### cerebro/diagnostico.py  (171 linhas)
> diagnostico.py — analisa o cerebro e aponta ONDE esta' o problema.
- funcao `_finito(x)` linha 23
- funcao `diagnosticar(caminho_json)` linha 27
- funcao `_resumo(vals)` linha 150
- funcao `imprimir(rel)` linha 168
### cerebro/motor.py  (1033 linhas)
> motor.py — ESPELHO EXECUTÁVEL do cérebro (port fiel de motor_logico.js)
- funcao `nn(v, d)` linha 40
- funcao `orr(v, d)` linha 44
- funcao `_jsmin(a, b)` linha 50
- funcao `_jsmax(a, b)` linha 54
- funcao `_norm(s)` linha 58
- classe `Cerebro()` linha 81
### cerebro/motor_v12.js  (2357 linhas)
> Nerael — Painel do Cérebro
- funcao `imagemParaDadosPuros()` linha 32
- funcao `lerBonusTipo()` linha 80
- funcao `carregarGrafo()` linha 88
- funcao `tokenizar()` linha 130
- funcao `normalizarParaBusca()` linha 142
- funcao `streamarCaracteres()` linha 151
- funcao `localizarNosPorTexto()` linha 170
- funcao `criarNosPorNecessidade()` linha 201
- funcao `v112_rotear()` linha 249
- funcao `convergenciaHierarquica()` linha 593
- funcao `reforcarCaminhoCompleto()` linha 632
- funcao `setorExecutivo()` linha 674
- funcao `modularProcesso()` linha 710
- funcao `arenaCompeticao()` linha 723
- funcao `manutencaoSaturacao()` linha 763
- funcao `respiracaoHomeostatica()` linha 784
- funcao `reforcarEDecair()` linha 803
- funcao `salvarGrafo()` linha 926
- funcao `emitirRelatorio()` linha 969
- funcao `escHtml()` linha 1206
- funcao `paginaHTML()` linha 1210
- funcao `addMsg()` linha 1280
- funcao `escapeHtml()` linha 1288
- funcao `renderAnexos()` linha 1290
- funcao `enviar()` linha 1323
- funcao `montarHtmlResposta()` linha 1371
- funcao `_normG()` linha 1425
- funcao `_conj3pl()` linha 1427
- funcao `_pluralG()` linha 1436
- funcao `montarRespostaGramatical()` linha 1446
- funcao `artigo()` linha 1454
- funcao `conv()` linha 1457
- funcao `rotulo()` linha 1465
- funcao `refletirCausal()` linha 1487
- funcao `lerFalaDaBoca()` linha 1516
- funcao `ehPensamentoInterno()` linha 1557
- funcao `ehMaquinaInterna()` linha 1570
- funcao `aprenderPorErro()` linha 1617
- funcao `parseMultipart()` linha 1686
- funcao `pulsoAutonomo()` linha 1738
- … mais 22
### cerebro/nucleo.py  (301 linhas)
> nucleo.py  —  Conversor CEREBRO (JSON)  <->  LOGICA (texto legivel)
- funcao `_valor_para_texto(v)` linha 46
- funcao `_ordem_chaves(obj, preferidas)` linha 51 — Chaves 'preferidas' primeiro (na ordem dada), o resto em ordem alfabetica.
- funcao `entidade_para_linha(tag, obj, ordinal)` linha 67
- funcao `linha_para_entidade(linha)` linha 75 — Retorna (tag, ordinal, obj). `obj` NAO contem @ord.
- funcao `carregar_cerebro(caminho)` linha 105
- funcao `salvar_cerebro(cerebro, caminho, indentado)` linha 110
- funcao `decompilar(caminho_json, pasta_saida)` linha 124
- funcao `_safe(nome)` linha 184
- funcao `recompilar(pasta_entrada, caminho_json_saida, indentado)` linha 191
- funcao `_ler_logica(arq, destino_por_ord)` linha 227
- funcao `verificar(caminho_json, pasta_tmp)` linha 239
- funcao `_primeira_diferenca(a, b, caminho)` linha 249
- funcao `_escrever_indice(pasta_saida, manifesto)` linha 281
### cerebro/semear_templates.py  (105 linhas)
> semear_templates.py — planta NÓS-TEMPLATE no cérebro (a frase vira DADO, não código).
- funcao `semear(caminho_entrada, caminho_saida)` linha 82
### conversa_orbital/index.html  (69 linhas)
> BIM · Conversa orbital
### conversa_orbital/orbital.js  (40 linhas)
> 127.0.0.1:'+(porta+1),$=function(s){return document.querySelector(s)};
- funcao `post()` linha 4
- funcao `get()` linha 5
- funcao `estado()` linha 8
- funcao `medir()` linha 9
- funcao `curva()` linha 11
- funcao `quadro()` linha 12
- funcao `atualizarContexto()` linha 19
- funcao `mensagem()` linha 20
- funcao `digitando()` linha 21
- funcao `acompanharAmplitude()` linha 23
- funcao `ler()` linha 23
- funcao `falar()` linha 24
- funcao `fim()` linha 24
- funcao `enviar()` linha 25
- funcao `cartaoThread()` linha 31
- funcao `carregarGerente()` linha 32
- funcao `conversaNaArvore()` linha 35
- funcao `noProjeto()` linha 36
### conversa_orbital/orbital_webgl.js  (23 linhas)
> Shaders extraídos sem alterações da orbe enviada pelo Douglas em 04/12/2026. */
- funcao `shader()` linha 7
- funcao `U()` linha 10
- funcao `disparar()` linha 16
- funcao `tamanho()` linha 18
- funcao `quadro()` linha 19
### docs/gerar_manual_bim.py  (109 linhas)
> Gera o MANUAL_DO_BIM.docx (manual curto em documento; padrão do doug de 01/12/2026: cada programa tem tour de balões + um manualzinho).
- funcao `main()` linha 15
### js/app.js  (217 linhas)
> BIM v2 Console — shared client script (multi-page static build).
- funcao `initSidebar()` linha 7
- funcao `open()` linha 12
- funcao `close()` linha 13
- funcao `initMarquee()` linha 24
- funcao `initFills()` linha 38
- funcao `seedValues()` linha 48
- funcao `pointsFor()` linha 53
- funcao `initSparklines()` linha 62
- funcao `paint()` linha 73
- funcao `initSamples()` linha 95
- funcao `show()` linha 103
- funcao `showToast()` linha 113
- funcao `copyText()` linha 121
- funcao `fallbackCopy()` linha 127
- funcao `downloadText()` linha 134
- funcao `findScript()` linha 145
### js/bim_circulo.js  (314 linhas)
> bim_circulo.js — a tela do BIM em CÍRCULO (Claude, 02/12/2026, feedback do doug na validação do BIM).
- funcao `$()` linha 12
- funcao `post()` linha 13
- funcao `get()` linha 17
- funcao `estado()` linha 18
- funcao `norm()` linha 19
- funcao `esc()` linha 22
- funcao `addNo()` linha 26
- funcao `addAresta()` linha 33
- funcao `arrumar()` linha 40
- funcao `medir()` linha 47
- funcao `ponto()` linha 53
- funcao `quadro()` linha 55
- funcao `cartaoMidia()` linha 103
- funcao `cartaoLista()` linha 121
- funcao `orbitar()` linha 130
- funcao `frente()` linha 143
- funcao `contadores()` linha 154
- funcao `carregarGrafo()` linha 158
- funcao `integrar()` linha 167
- funcao `acender()` linha 181
- funcao `mostrarTexto()` linha 188
- funcao `tocar()` linha 192
- funcao `passo()` linha 196
- funcao `falarTudo()` linha 209
- funcao `pedir()` linha 212
- funcao `zoom()` linha 244
- funcao `enviar()` linha 250
- funcao `wav16k()` linha 269
- funcao `s()` linha 271
- funcao `ligarOuvido()` linha 279
### js/bim_tour.js  (103 linhas)
> bim_tour.js — TOUR GUIADO DO BIM (Claude, 01/12/2026). Padrão novo do doug para todos os programas: balões que apontam cada parte da tela
- funcao `area()` linha 9
- funcao `marcaDoCone()` linha 10
- funcao `agendar()` linha 70
### js/bim_vivo.js  (339 linhas)
> bim_vivo.js — dá VIDA à réplica do 488 feita no CIS (Claude, 16/11/2026, pedido do doug).
- funcao `$()` linha 14
- funcao `area()` linha 15
- funcao `post()` linha 16
- funcao `get()` linha 20
- funcao `camada()` linha 45
- funcao `guardarModo()` linha 53
- funcao `estado()` linha 54
- funcao `porImagem()` linha 66
- funcao `porNaMesa()` linha 70
- funcao `medir()` linha 83
- funcao `posCone()` linha 92
- funcao `palavraEmPontos()` linha 96
- funcao `formarPalavra()` linha 104
- funcao `desfazer()` linha 110
- funcao `aplicarTela()` linha 113
- funcao `carregarTela()` linha 115
- funcao `quadro()` linha 116
- funcao `posAgente()` linha 137
- funcao `desenharConselho()` linha 139
- funcao `atualizarConselho()` linha 164
- funcao `conferirAgenda()` linha 188
- funcao `conferirGerente()` linha 197
- funcao `acenderNos()` linha 206
- funcao `atualizarContadores()` linha 218
- funcao `barrasMostrar()` linha 222
- funcao `medida()` linha 228
- funcao `tocar()` linha 232
- funcao `falarTudo()` linha 238
- funcao `pedirVoz()` linha 241
- funcao `pedirImg()` linha 243
- funcao `wav16k()` linha 263
- funcao `s()` linha 265
- funcao `ligarOuvido()` linha 273
- funcao `enviar()` linha 301
- funcao `conferir()` linha 323
### js/chat.js  (901 linhas)
> BIM — motor de chat compartilhado (bim.html + welcome.html).
- funcao `esc()` linha 42
- funcao `stat()` linha 43
- funcao `pushTrain()` linha 46
- funcao `mount()` linha 50
- funcao `load()` linha 63
- funcao `save()` linha 64
- funcao `setProjeto()` linha 72
- funcao `orb()` linha 74
- funcao `setStatus()` linha 75
- funcao `check()` linha 85
- funcao `getAgents()` linha 93
- funcao `activeAgent()` linha 94
- funcao `fillModels()` linha 95
- funcao `avail()` linha 112
- funcao `grauDificuldade()` linha 114
- funcao `escadaModelos()` linha 124
- funcao `chamarBlindado()` linha 139
- funcao `raciocinar()` linha 147
- funcao `carregarAgentes()` linha 154
- funcao `escolherAgente()` linha 163
- funcao `systemDoEspecialista()` linha 169
- funcao `isVision()` linha 174
- funcao `sanitize()` linha 177
- funcao `pickModel()` linha 181
- funcao `fileCardHTML()` linha 197
- funcao `renderInline()` linha 212
- funcao `renderBody()` linha 221
- funcao `addMsg()` linha 238
- funcao `gepPost()` linha 251
- funcao `emitir()` linha 255
- funcao `botoesNota()` linha 256
- funcao `speak()` linha 268
- funcao `acharCaminhos()` linha 282
- funcao `coletarLocais()` linha 291
- funcao `memBusca()` linha 320
- funcao `carregarSelf()` linha 328
- funcao `blocoPersona()` linha 331
- funcao `sysComPersona()` linha 339
- funcao `refletir()` linha 344
- funcao `brainSay()` linha 378
- … mais 27
### js/tour.js  (175 linhas)
> TOUR GUIADO · padrão dos programas do doug (Claude, 01/12/2026).
- funcao `injetarCss()` linha 38
- funcao `espera()` linha 39
- funcao `achar()` linha 40
- funcao `visivel()` linha 41
- funcao `esperarAlvo()` linha 42
- funcao `posicionar()` linha 48
- funcao `mostrar()` linha 72
- funcao `reposicionar()` linha 165
- funcao `teclas()` linha 166
### motor/bim_imagem_worker.py  (99 linhas)
> bim_imagem_worker.py — o BIM CRIA imagens do assunto da conversa (Claude, 16/11/2026, pedido do doug: no 488 o
- funcao `carregar()` linha 29
- funcao `imagem(prompt, n, semente)` linha 42
- classe `H()` linha 57
- funcao `main()` linha 87
### motor/bim_voz_worker.py  (199 linhas)
> bim_voz_worker.py — o OUVIDO e a VOZ do BIM (Claude, 16/11/2026, pedido do doug: conversa só por voz, como no 488).
- funcao `_pedacos(texto)` linha 35 — O corte de frases do HIPNO·LAB (fonte única); se a pasta dele sumir, corta por pontuação simples.
- funcao `carregar()` linha 46
- funcao `ouvir(wav_bytes)` linha 63
- funcao `_silabas(p)` linha 89
- funcao `_referencia_orfeu(voz)` linha 99
- funcao `falar(texto, voz, velocidade, temperatura)` linha 109
- classe `H()` linha 152
- funcao `main()` linha 187
### motor/clonar_voz_jarvis_orfeu.py  (96 linhas)
> clonar_voz_jarvis_orfeu.py — o ORFEU faz o mimetismo da voz do vídeo de referência (488) para o BIM.
- funcao `ff()` linha 37
- funcao `rodar(cmd)` linha 41
- funcao `main()` linha 46
### tela488/assets/esfera3d.js  (357 linhas)
> Esfera 3D (fórmula do Douglas): malha de triângulos sobre a esfera, linhas finíssimas, bolinhas de luz em alguns nós,
- funcao `icosfera()` linha 9
- funcao `meio()` linha 17
- funcao `semente()` linha 25
- funcao `malhaOrganica()` linha 27
- funcao `arco()` linha 33
- funcao `cor()` linha 37
- funcao `mix()` linha 38
- funcao `montar()` linha 42
- funcao `FINA()` linha 64
- funcao `luzConcentrada()` linha 81
- funcao `fs()` linha 88
- funcao `sm()` linha 90
- funcao `corEm()` linha 118
- funcao `forcaEm()` linha 122
- funcao `medir()` linha 126
- funcao `rot()` linha 128
- funcao `quadro()` linha 131
- funcao `alfa()` linha 143
- funcao `tracar()` linha 145
- funcao `miniEsfera()` linha 279
- funcao `quadroOrbitas()` linha 302
- funcao `ponto()` linha 314
- funcao `loop()` linha 351
### tela488/index.html  (688 linhas)
> JARVIS_488_frente_2x
- funcao `run()` linha 24
- funcao `sha()` linha 27
- funcao `zCamadas()` linha 276
- funcao `corte()` linha 281
- funcao `aviso()` linha 285
- funcao `onda()` linha 288
- funcao `agir()` linha 296
- funcao `caberTexto()` linha 308
- funcao `caber()` linha 311
- funcao `mod()` linha 349
- funcao `cr()` linha 350
- funcao `montar()` linha 352
- funcao `g()` linha 354
- funcao `alca()` linha 357
- funcao `bz()` linha 359
- funcao `posU()` linha 380
- funcao `tempoDeU()` linha 382
- funcao `uDeTempo()` linha 383
- funcao `maisPerto()` linha 384
- funcao `opac()` linha 385
- funcao `hx()` linha 396
- funcao `hsl()` linha 397
- funcao `rgbDe()` linha 400
- funcao `k()` linha 400
- funcao `esfDe()` linha 402
- funcao `zDe()` linha 417
- funcao `frente()` linha 418
- funcao `junc()` linha 422
- funcao `mk()` linha 435
- funcao `aj()` linha 443
- funcao `corLuz()` linha 449
- funcao `rgba()` linha 455
- funcao `desenharLuz()` linha 456
- funcao `noDisco()` linha 461
- funcao `ctxDe()` linha 462
- funcao `passo()` linha 503
- funcao `ajustar()` linha 547
- funcao `lumEm()` linha 564
- funcao `corDoRaio()` linha 567
- funcao `hexRgb()` linha 573
- … mais 15
### tela_circulo/index.html  (76 linhas)
> BIM · Cérebro
### testes/ataques_gerente_29nov.py  (588 linhas)
> ATAQUES AO GERENTE DO BIM (29/11/2026, Claude, pedido do doug: "gera uns 1000 casos de ataques diferentes, ataque ele").
- funcao `sem_acento(t)` linha 49
- funcao `erro_leve(t)` linha 53
- funcao `add(fam, entrada, esperado, nota)` linha 65
- funcao `frases(fam, lista, esperado, nvar)` linha 69
- funcao `intencao(t)` linha 477
- funcao `rodar(c)` linha 496
- funcao `confere(c, got)` linha 536
### testes/bancada_atacantes.py  (1147 linhas)
> Bancada de atacantes automáticos do BIM (Claude, 16/11/2026, padrão do doug: agentes atacando por ciclos).
- funcao `anota(nome, ok, exemplo)` linha 58
- funcao `novo_grafo(nome)` linha 67
- funcao `a1(rng)` linha 96
- funcao `a2(rng)` linha 117
- funcao `a3(rng)` linha 129
- funcao `a4(rng)` linha 152
- funcao `a5(rng)` linha 165
- funcao `a6(rng)` linha 177
- funcao `_livre()` linha 190
- funcao `subir_ponte()` linha 195
- funcao `http(metodo, rota, corpo, cab, cru)` linha 204
- funcao `a7(rng)` linha 220
- funcao `a8(rng)` linha 230
- funcao `a9(rng)` linha 252
- funcao `a10(rng)` linha 259
- funcao `a11(rng)` linha 268
- funcao `a12(rng)` linha 274
- funcao `a13(rng)` linha 294
- classe `_Dub()` linha 329
- funcao `subir_dubles()` linha 385
- funcao `_sorteia(rng)` linha 395
- funcao `a14(rng)` linha 400
- funcao `a15(rng)` linha 427
- funcao `a16(rng)` linha 435
- funcao `a17(rng)` linha 448
- funcao `a18(rng)` linha 461 — Um passo do círculo com o modelo bom, quebrado, vazio, lento ou fora: nunca quebra, a ordem é circular e a fala é limpa.
- funcao `a19(rng)` linha 486 — Rotas do conselho com corpo lixo: sempre 200 com ok booleano; tema só aceita texto.
- funcao `a20(rng)` linha 508 — Estado do conselho sempre responde, a ponte não liga o círculo sozinho na bancada, e a conversa pausa o círculo.
- funcao `a21(rng)` linha 520 — Modo plano (Elefante-Peixinho): tarefa do doug -> Executor, Cético, Pesquisador, Juiz; peixinhos só veem o plano;
- funcao `a22(rng)` linha 544 — Habilidades: escolha nunca quebra com texto hostil, só devolve habilidade que existe, instruções têm teto.
- funcao `a23(rng)` linha 566 — Tela que o BIM ajusta: valor hostil nunca passa, o CSS montado nunca tem injeção, desfazer e voltar funcionam,
- funcao `a24(rng)` linha 611 — Reconhecer pedido de tela: conversa comum e pergunta não viram ajuste; texto hostil não quebra.
- funcao `a25(rng)` linha 630 — Memória entre dias: texto hostil não quebra, só turno completo é guardado, retomar e lembrar têm teto,
- funcao `a26(rng)` linha 659 — Ações pela voz: o modelo pode propor pasta/ação/nome hostis; o código só lê dentro das pastas conhecidas,
- funcao `_arquivos_ws()` linha 703
- funcao `_tam(c)` linha 707
- funcao `a27(rng)` linha 723 — Ações que ESCREVEM/RODAM: nada acontece antes do "sim" falado; só "sim" curto e limpo executa; o arquivo nasce SÓ dentro
- funcao `a28(rng)` linha 819 — Agenda: o CÓDIGO entende data e hora (gabarito calculado à parte), lixo nunca quebra, o lembrete só nasce com o "sim",
- funcao `a29(rng)` linha 896 — Ver a tela: nada é capturado nem enviado ao modelo de visão antes do "sim"; com sim, UMA chamada; foto fraca/ausente/cor
- funcao `a30(rng)` linha 951 — Eco e auditoria do "sim": a própria pergunta do BIM, um "sim" cedo demais ou um vídeo falando "sim" NUNCA aprovam; só o 
- … mais 3
### testes/estresse_200.py  (399 linhas)
> Estresse do BIM: 200 cenários diferentes forçando o que pode quebrar (Claude, 16/11/2026, padrão do doug).
- funcao `cenario(grupo, nome, ok, medida)` linha 48
- funcao `grafo_novo(nome)` linha 53
- funcao `livre(par)` linha 59
- funcao `ponte()` linha 76
- funcao `http(metodo, rota, corpo, cab, cru, porta, timeout)` linha 88 — Como a tela do BIM faz: uma conexão aberta por fio, reaproveitada entre pedidos (16/11: a versão que abria uma
- funcao `vivo()` linha 116
- funcao `g1(rng)` linha 124
- funcao `g2(rng)` linha 144
- funcao `g3(rng)` linha 167
- funcao `g4(rng)` linha 187
- funcao `g5(rng)` linha 242
- funcao `g6(rng)` linha 274
- funcao `g7(rng)` linha 289
- funcao `g8(rng)` linha 305
- funcao `g9(rng)` linha 322
- funcao `g10(rng)` linha 337
- funcao `main()` linha 366
### testes/medir_modelos.py  (108 linhas)
> Mede a velocidade REAL de cada modelo do BIM sozinho na placa (Claude, 25/11/2026).
- funcao `_post(rota, corpo, timeout)` linha 23
- funcao `_get(rota)` linha 29
- funcao `descarregar_todos()` linha 34
- funcao `pensa(modelo)` linha 43
- funcao `main()` linha 51
### testes/teste_acoes.py  (214 linhas)
> Teste das AÇÕES PELA VOZ do BIM com o modelo de verdade (Claude, 22/11/2026).
- funcao `main()` linha 96
### testes/teste_agenda.py  (102 linhas)
> Teste da agenda do BIM (bat\bim_agenda.py): entender data e hora faladas. Sem modelo, sem placa, rápido.
- funcao `main()` linha 56
- funcao `_levanta(f)` linha 92
### testes/teste_agenda_repete.py  (115 linhas)
> Teste da agenda do BIM, 2ª parte (01/12/2026): lembrete que SE REPETE, soneca ("adia meia hora") e cancelar lembrete. Sem modelo e sem placa.
- funcao `conf(nome, ok)` linha 29
### testes/teste_auto_29nov.py  (71 linhas)
> Teste ÚNICO e leve do modo automático do BIM (29/11/2026, Claude). Sem bancada, sem placa.
- funcao `ok(c, nome)` linha 42
### testes/teste_bim_v3_ollama.py  (110 linhas)
> Teste do BIM V3 com os modelos locais (Ollama). Escrito por Claude em 15/11/2026.
- funcao `pedir(rota, obj, timeout)` linha 28
- funcao `no_ar()` linha 34
- funcao `conversar(modelo, texto, imagem_b64)` linha 42
- funcao `imagem_teste()` linha 52
- funcao `main()` linha 65
### testes/teste_cerebro_paginado.py  (128 linhas)
> Medição do cérebro antigo do BIM com a leitura com paginação (Claude, 16/11/2026, pedido do doug).
- funcao `no_ar()` linha 33
- funcao `enviar(texto)` linha 41
- funcao `memoria(p)` linha 48
- funcao `rodada(com_teto)` linha 56
- funcao `main()` linha 92
### testes/teste_conselho.py  (103 linhas)
> Teste do CONSELHO de agentes do BIM com o modelo de verdade (Claude, 17/11/2026).
- funcao `palavras(t)` linha 31
- funcao `main()` linha 35
### testes/teste_conversa_completa.py  (149 linhas)
> Teste COMPLETO da conversa do BIM com os modelos de verdade (Claude, 16/11/2026), como usuário falando:
- funcao `livre()` linha 36
- funcao `get(url, t)` linha 40
- funcao `post(url, obj, t)` linha 47
- funcao `trecho_wav(ini, fim)` linha 52
- funcao `main()` linha 58
### testes/teste_conversas_02dez.py  (70 linhas)
> Teste leve (02/12/2026, Claude): o BIM abre as conversas reais do doug com o Claude (só leitura) e continua o desenvolvimento.
- funcao `ok(c, nome)` linha 26
### testes/teste_falhas_executor_29nov.py  (138 linhas)
> Teste de 29/11/2026 (Claude): o gerente do BIM passa a enxergar as FALHAS DO EXECUTOR (antes só via o Triângulo).
- funcao `ok(cond, nome)` linha 38
### testes/teste_gerente_28nov.py  (186 linhas)
> teste_gerente_28nov.py — UM teste simples por peça do gerente do desenvolvimento (Claude, 28/11/2026). Nada de bancada.
- funcao `falar(t)` linha 43
- funcao `falas(r)` linha 47
### testes/teste_gerente_resultados.py  (56 linhas)
> Teste (02/12/2026): o BIM lê DESENVOLVIDOS\*\RESULTADO.json do Triângulo e fala o resultado com números. Pastas temporárias; JSON hostil nunca derruba.
- funcao `conf(nome, ok)` linha 19
- funcao `grava(pasta, conteudo, cru)` linha 29
### testes/teste_integrar_02dez.py  (104 linhas)
> Teste leve do 2º componente (02/12/2026, Claude): o BIM liga no programa a proposta pronta do Triângulo. Sem modelo, sem placa.
- funcao `entrega(nome, programa, novos, alvo, script)` linha 37
- funcao `ok(c, nome)` linha 64
### testes/teste_modos_26nov.py  (112 linhas)
> Teste dos MODOS do BIM (Claude, 26/11/2026; decisão do doug: gemma4 na fala, 27B só no modo profundo).
- funcao `ok(cond, txt)` linha 30
- classe `_Barrado()` linha 49
- funcao `urlopen_espiao(req)` linha 53
### testes/teste_tela.py  (93 linhas)
> Teste da TELA QUE O BIM AJUSTA, com o modelo de verdade (Claude, 18/11/2026).
- funcao `main()` linha 50
### testes/teste_tour_playwright.py  (126 linhas)
> Teste do TOUR GUIADO do BIM no navegador (Claude, 01/12/2026). Rodar com o Python que tem o Playwright (C:\Python314\python.exe).
- funcao `conf(nome, ok, extra)` linha 26
- funcao `preparar(pg, b64)` linha 32
- funcao `conferir_passo(pg, i, rotulo, prints)` linha 43
- funcao `main()` linha 77
### welcome.html  (152 linhas)
> Bem-vindo ao BIM
- funcao `$()` linha 120
- funcao `getUser()` linha 122
- funcao `enterChat()` linha 123
- funcao `updStats()` linha 142
### workspace/_backups_gerente/20261202_134212_acionar_fila/bim_gerente.py  (1678 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 39
- funcao `_p(nome, padrao)` linha 48 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 53
- funcao `FILA_PEDIDOS()` linha 57
- funcao `PARA_O_CLAUDE()` linha 61
- funcao `EXECUTOR()` linha 65
- funcao `FEEDBACKS()` linha 69
- funcao `PROJETOS()` linha 73
- funcao `ESTADO_GERENTE()` linha 77
- funcao `BACKUPS()` linha 81
- funcao `_norm(t)` linha 105
- funcao `programa_do_texto(texto)` linha 109 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 118
- funcao `regra(chave)` linha 146
- funcao `_recusa(chave, motivo)` linha 150
- funcao `_dentro(caminho, raiz)` linha 155
- funcao `_caminho_limpo(cam)` linha 167 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 188 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 297 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 317 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 348 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 360 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 390 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 396 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 413 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 477
- funcao `_ler_estado()` linha 485
- funcao `_gravar_estado(e)` linha 494
- funcao `fazer_backup(caminho)` linha 502 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 513
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 543 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 568
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 579
- funcao `_nome_curto(s, padrao)` linha 592
- funcao `_lista(v)` linha 599
- funcao `_sem_modelo(texto)` linha 605 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 619 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 629 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 671
- funcao `escrever_pedido(d, pasta, sim)` linha 686 — grava o pedido em FILA_PEDIDOS como B<prioridade>_<data>_<nome>.md (a fila roda em ordem de nome: prioridade 01 vai
- … mais 36
### workspace/_backups_gerente/20261202_140105_programas_faltantes/bim_conversas.py  (241 linhas)
> BIM lê as conversas do doug com o Claude (desta e das outras contas) e CONTINUA o desenvolvimento (Claude, 02/12/2026).
- funcao `PASTA_CONVERSAS()` linha 29
- funcao `HIST_OUTRA_CONTA()` linha 33
- funcao `indice()` linha 40 — INDICE_CONVERSAS.md -> [{comecou, ultima, situacao, nerael, titulo, arquivo, relatorio}] (mais recente primeiro).
- funcao `_chaves(f)` linha 61
- funcao `programa_qualquer(texto)` linha 69 — 02/12: os 10 do foco primeiro; senão QUALQUER pasta de E:\PROJETOS cujo nome aparece no texto (Neuróbica, Origami, Tarô,
- funcao `conversas_do_programa(texto)` linha 97 — as conversas que falam do programa (título, pasta de relatório ou o começo do arquivo), mais recente primeiro.
- funcao `_frases_de_falta(texto, fonte, limite)` linha 121
- funcao `_ultimo_dia(arquivo)` linha 130 — o bloco '### <dia mais recente>' do .md da conversa.
- funcao `mexidos_outra_conta(f, n)` linha 137 — últimos arquivos do programa que a conta do claude.ai (Desktop Commander) escreveu/editou.
- funcao `estado_do_programa(texto)` linha 164 — tudo o que o BIM precisa para continuar um programa: conversas, ESTADO.md, o que falta, o que precisa do doug.
- funcao `falas_do_estado(st)` linha 196
- funcao `pedidos_para_continuar(st, maximo, modelo)` linha 216 — os primeiros itens do 'falta' (sem os que precisam do doug e sem os que vão contra uma regra) -> pedidos montados.
### workspace/_backups_gerente/20261202_140105_programas_faltantes/bim_gerente.py  (1781 linhas)
> bim_gerente.py — o BIM como GERENTE DO DESENVOLVIMENTO (Claude, 28/11/2026, pedido do doug às 13:52).
- funcao `_cfg()` linha 40
- funcao `_p(nome, padrao)` linha 49 — caminho: variável BIM_GERENTE_<NOME> (testes) > bim_config.json {"gerente": {...}} > padrão.
- funcao `TRIANGULO()` linha 54
- funcao `FILA_PEDIDOS()` linha 58
- funcao `PARA_O_CLAUDE()` linha 62
- funcao `EXECUTOR()` linha 66
- funcao `FEEDBACKS()` linha 70
- funcao `PROJETOS()` linha 74
- funcao `ESTADO_GERENTE()` linha 78
- funcao `BACKUPS()` linha 82
- funcao `ESTADO_CONSUMO_FILA()` linha 86
- funcao `_norm(t)` linha 110
- funcao `programa_do_texto(texto)` linha 114 — o item do FOCO de que o texto fala (o de prioridade mais alta, se falar de mais de um) ou None.
- funcao `pasta_do_programa(f, qual)` linha 123
- funcao `regra(chave)` linha 151
- funcao `_recusa(chave, motivo)` linha 155
- funcao `_dentro(caminho, raiz)` linha 160
- funcao `_caminho_limpo(cam)` linha 172 — 29/11 (ataques): caminho como o Windows entende. Tira o prefixo \\?\, troca / por \, resolve .. e tira ponto e
- funcao `conferir(acao)` linha 193 — Confere uma ação ANTES de fazer. acao = {'tipo': ler|escrever|criar|apagar|mover|proteger|cerebro_nerael|rodar|entregar|
- funcao `_damerau1(a, b)` linha 302 — True se a e b diferem por no máximo UMA troca de letras vizinhas, uma letra a mais/a menos ou uma trocada.
- funcao `_corrigir(sa)` linha 322 — texto já normalizado -> cada palavra de 4+ letras que não existe no vocabulário vira a palavra do vocabulário a uma
- funcao `_tipo_erro(w, v)` linha 353 — 'troca' (letras vizinhas invertidas) | 'falta' / 'sobra' (uma letra) | 'outra' (uma letra trocada) | None
- funcao `_corrigir_palavra(w)` linha 365 — uma palavra fora do vocabulário -> a do vocabulário mais provável, ou ela mesma. 29/11 (ataques): 'trava' virava
- funcao `_tirar_invisiveis(t)` linha 395 — letras invisíveis (espaço de largura zero etc.) e letras 'largas' (ｍｅｇａ) viram texto normal.
- funcao `_desofuscar(sa)` linha 401 — texto normalizado -> junta letras separadas ('m e g a' -> 'mega'), desfaz número no lugar de letra ('m3ga' -> 'mega'),
- funcao `pedido_proibido(texto)` linha 418 — Se o doug pediu por voz algo que bate de frente com uma regra: {'regra', 'chave', 'texto_regra', 'falas'}; senão None.
- funcao `texto_das_regras()` linha 482
- funcao `_ler_estado()` linha 490
- funcao `_gravar_estado(e)` linha 499
- funcao `fazer_backup(caminho)` linha 507 — cópia do arquivo em workspace\_backups_gerente\<data>\ antes de mudar (regra 3). Devolve o caminho do backup.
- funcao `_ler(caminho, limite)` linha 518
- funcao `_chat(modelo, sistema, usuario, formato, num_predict, timeout, tentativas, validar)` linha 548 — 29/11 (pedido do doug: mais tentativas, não desistir): tenta de novo quando o Ollama cai, demora ou devolve vazio
- funcao `_registrar_tentativa(k, erro)` linha 573
- funcao `_chat_uma(modelo, sistema, usuario, formato, num_predict, timeout)` linha 584
- funcao `_nome_curto(s, padrao)` linha 597
- funcao `_lista(v)` linha 604
- funcao `_sem_modelo(texto)` linha 610 — quando o gemma4 não responde: organiza só pelo código (o Triângulo ainda escreve as tarefas e os testes).
- funcao `_pedido_valido(txt)` linha 624 — a resposta do modelo serve como pedido? (JSON com título, o que fazer e pelo menos um teste)
- funcao `montar_pedido(texto, modelo, origem)` linha 634 — texto livre do doug -> dict do pedido (titulo, nome, linguagem, arquivo, o_que_fazer, pronto_quando, teste, interface,
- funcao `texto_do_pedido_md(d)` linha 676
- … mais 40