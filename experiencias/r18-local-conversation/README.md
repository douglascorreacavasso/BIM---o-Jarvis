# BIM V3 — candidato R18 de conversa local e revisão vinculada

Overlay sobre R17 desktop e memória nativa. A falha real do texto vinha de App iniciado com inference=False: /api/text deliberadamente recusava qualquer entrada. R18 mantém contratos antigos e adiciona /api/r18/chat, histórico SQLite persistente, seleção de tarefa e modos conversa, debate, adição e feedback. Feedback/adição registram revisão proposta imutável com recibo SHA, vinculada ao ID real; não marcam tarefa concluída, não despacham comandos, não alteram projetos externos. A resposta do modelo é rascunho, não prova de execução. Dados da tarefa exibidos separadamente. Não há voz, câmera, áudio ou API paga.

## Inferência real e segura
- Modelo instalado Gemma3:4b via Ollama loopback, contexto 2048, 2 threads, teto 112 tokens GPU. TTL 8s conserva a janela de leitura de /api/ps; só aceitar inferência GPU quando tamanho residente e size_vram coincidem, com gate RAM 6 GiB e reserva VRAM 1536 MiB. O slot deve estar exclusivo. Aguardar TTL, não descarregar sessões externas.
- Quando o GPU não comprova residência, fallback neural CPU explícito: num_gpu=0, num_thread=2, contexto 2048, teto 64 tokens, RAM inicial ≥12000 MiB e reserva ≥6144 MiB, /ps size_vram=0. Nenhuma transferência de dados externa. Se ambos falharem, resposta consultiva determinística identificada, sem alegação neural. CPU pode demorar mais.
- O modelo pode interpretar fatos incorretamente; a interface diferencia rascunho de registro verificável. Alterações externas dependem de contratos e aprovação, inexistentes para despacho neste candidato.

## Teste local efetivo
- Backup SQLite consistente de 14 bancos do R17; mantém 16 tarefas e recibos, versão anterior congelada. Uma revisão de tarefa com recibo de metadados foi registrada, sem reiniciar a aplicação externa.
- Na rodada QA isolada final, 4/4 respostas neurais reais (2 GPU, 2 CPU explícitas); saudação natural, segundo turno com nome sintético, recuperação correta do contexto no terceiro turno e feedback no quarto. 4 turnos e 1 revisão vinculada continuaram após fechar/reabrir. 16 tarefas preservadas. O teste de residência CPU observou size_vram=0 e 2.886.016.695 bytes de tamanho residente; GPU observou tamanho residente igual à VRAM de 2.879.714.754 bytes. Sem treino de pesos.
- Uma frase gerada no feedback interpretou indevidamente a resolução de uma pendência; foi reforçado no código o limite de rascunho e acrescentado estado factual da tarefa. Isso não constitui prova de exatidão semântica universal.
- Executável WinForms WebView2 compilado, uma janela R18 após encerramento gracioso do R17. Capturas nativas de 1280×850 e 1024×720 após ajuste de largura dos selects, barras escuras e input sem sobreposição. Testes de chat foram via HTTP real em cópia QA, sem contaminar as conversas particulares. O clique no UI não foi revalidado por automação de desktop; controles presentes na captura.
- Não publicamos bancos, textos privados, carteira, capturas ou pesos. Main e R15 intactos.

## Montagem
Aplicar overlay a R17 desktop completo (inclui árvore R16.2 e componentes R17). O candidato local copia bancos por SQLite backup; a referência absoluta do sidecar copiado deve ser migrada exclusivamente após verificar que o root antigo coincide, o novo contém a mesma pasta e não existem jobs em execução. Não modificar banco original. A API nativa New API permanece pinada. Iniciar `entry.py` com o launcher Windows; o frontend usa o endpoint local protegido por origem e cabeçalho X-BIM-UI.

`conversation-r18.sqlite` guarda turnos e propostas, não pesos; o histórico é local, contextual e limitado. A carteira R17 continua sendo a fonte de tarefas.
