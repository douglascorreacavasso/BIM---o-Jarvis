# BIM V3 — R1 candidato local-first

Continuidade do BIM oficial, branch candidata existente, base c10e944 (main de referência 4f1a9ec). A interface oficial da instalação foi confirmada por SHA-256 idêntico ao arquivo `PROGRAMA/conversa_orbital/index.html` (2e5faf2d80d66d3d21e60a660bc8899553ec017969beef6fc06fb56db144cdf3), e seu launcher também coincide. O console V2 separado foi inventariado como referência histórica (1947f6f), sem misturar código, dados ou credenciais. O V3 reaproveita a folha de estilos e shader Prisma originais, com shell de interface próprio delimitado. A versão anterior permanece intocada. Captura de V2 de referência foi feita com markup/CSS/shader oficiais e scripts legados desligados; mantida apenas localmente. O mini-orbe é uma UI no navegador candidato, não overlay sempre visível do Windows.

## O que o RIP realmente desenvolveu

RIP Electron candidato anterior L7-02 R2 (acedfdfa7529831d6bf953d258e9a531e5f8e8fd) recebeu referência de esquema sanitizada via Dossiê multimídia, criou a ficha `bim-v3-r1` na lista de projetos local, e **o controlador anterior recusou** por não conhecer a família BIM. A intervenção foi um adaptador de compilação fechado, sem execução arbitrária. Nova operação New API autenticada em loopback acionou MotorRegras, Metacognição, Receitas e o compilador de esquema em contrato fixo. O RIP produziu `manifest.json` e `migration.py` a partir da receita, verificou as 11 bases SQLite, idempotência das migrações e proteção append-only; armazenou os artefatos e atualizou a mesma ficha com recibo e hash, mantida como incompleta. Repetição devolveu o mesmo job. Os três desafios antigos foram preservados. O perfil candidato está isolado, não é o perfil instalado. Runtime, interface, testes e adaptador de compilação foram escritos como suporte após identificar as limitações do RIP; não atribuímos a ele autoria autônoma generalista ou treinamento neural.

- 14/14 verificações do RIP UI, mais 3 recusas HTTP de contrato/autenticação.
- Job real: 55767e259f7c67696a37d76c; arquivo de prova em evidence/rip-job.json.
- Manifesto SHA 5956686065256db70e0bee415dd23343a1ad3f4350c7c34a0851500560c80123.
- Migração SHA 24a9b3788b4135cfb06dff627c31612f6a192e30302d23de972195764babdb0a.

## Implementação e verificação parcial

- SQLite 11 bases e ledger append-only encadeado por SHA, papéis G1–G9, debate determinístico com TTL, maxhops, dedup e quórum/conflito. Não é treinamento neural nem rede especialista completa.
- Contexto: 120 turnos sintéticos, 108 arquivados por hash, 240 IDs de chamadas/resultados e 120 IDs de artefatos preservados. O arquivo bruto permanece além da janela; compactação sem LLM, não é redução de prompt medida.
- Orçamento: RAM livre ≥6 GiB, VRAM estimada + 1,5 GiB de reserva, daily ≤6 GiB, raro ≤10 GiB com aprovação manual e demais apps fechados. Telemetria ausente/vencida recusa; preempção e checkpoint persistente demonstrados em simulação.
- Ollama local: verificação read-only do inventário real (15 modelos, gemma3:4b disponível, nenhum carregado). Broker serial, validação de residência, keep_alive=0 e proteção de sessão concorrente implementados/testados com transporte simulado. Exclusividade GPU indisponível: nenhuma inferência física nesta rodada; UI desabilita inferência. Não há download, CPU offload voluntário, 27B, ou execução de mídia. Slot mídia bloqueado (pesos não verificados); vídeo adiado.
- Catálogo local (não publicado): 170 registros GitHub visíveis + 28 aparições instaladas, 198 registros em total, não 198 programas únicos. Um nó por registro, nenhuma capacidade externa declarada como conectada. Integração do Triângulo e demais adaptadores ainda não homologada.
- Proposta sandbox fixa, aceite explícito, SHA e reversão com teste; conflitos preservam bytes externos. Não promove código real.
- 47/47 verificações core, 21/21 UI Edge headless (três resoluções), 2 tentativas de injeção externa do produto de segurança bloqueadas, zero requests externos permitidos/erros de página. Interface, esfera e modal revisados visualmente pelo responsável da homologação do candidato; não representa assistência geral homologada.
- Controle de voz, microfone, câmera, tela, TTS, início junto com Windows **OFF**. Sem monitoramento de fundo.
- Paginação ArtNero/ARCH-NEURAL: técnica histórica de grafo, não paginação de pesos LLM. R2 do grafo sob avaliação; sem alegação de recuperar o fonte histórico ou teto universal.

## Abrir e reproduzir

Windows Python 3.11+, SQLite stdlib; psutil para telemetria, Edge/Playwright para teste. A partir de `PROGRAMA/v3` e com pasta descartável ainda inexistente:

```powershell
python -B server.py --stage C:\BIM-R1-QA\session
```

O programa imprime endereço 127.0.0.1 local; abra no navegador. Nenhum serviço inicia com Windows. Enter no console encerra. Para catálogo autoral opcional, `--catalog C:\BIM-R1-QA\catalog.json`; use apenas registros autorizados `[{"id":"fixture","name":"Programa autoral de teste","source":"fixture"}]`. A interface usa CSS e shader do diretório oficial vizinho. Não rode o legado junto ao candidato.

Teste core: definir BIM_R1_PROOF como pasta de prova nova e BIM_R1_CATALOG como JSON autoral ou catálogo local autorizado. `python -B test_core.py`. Teste UI: BIM_UI_PROOF como pasta nova; `python -B test_ui.py`. O teste UI usa inventário e telemetria sintéticos, sem carregar modelos reais. Capturas reais e relatórios em evidence/; não contém catálogo privado. O inventário real no core só lê /api/tags e /api/ps.

Reproduzir o RIP: preparar workspace descartável, fonte do RIP L7-02 R2 já validado, módulos Node locais e Electron disponíveis conforme experiência anterior. Em workspace: `rip/src`, `rip/node_modules`, `rip/bim_recipe.py`, `rip/bim-ui.cjs`, `rip/run-bim.py`, `rip/apply-bim-adapter.py`, `rip/src/bim-schema-r1.cjs`, `project-fixture/recipe.json`, `proof`. Copiar arquivos de rip_dev para as posições correspondentes. Configurar RIP_BIM_WORKSPACE, BIM_NATIVE_PINS_ROOT (fontes/pins da experiência L7-03 R2) e BIM_ELECTRON (binário confiável). Executar apply-bim-adapter.py e run-bim.py fora da instalação. Um perfil de teste novo é obrigatório. Pins e hashes registrados no rip-job.json.

## Limites e próximo passo

R1 é **parcial**. Falta homologar inferência e devolução física de modelo, integração de catálogo e cada ferramenta, handoff especialista real, aprendizado/curadoria de grafos, compactação do prompt real, interface desktop flutuante, instalador, rollback de produção, áudio (bloqueado até decisão futura ORFEU) e revisões independentes. Nenhuma alteração ao cérebro do Nerael, Forja original, main BIM ou instalação existente. A promoção depende de testes reais e autorização.

R2 disponível: [contrato tensorial bloqueado](weight_pager/README.md). O alvo é peso do modelo, não grafo; piloto de grafos não representa esta solicitação.

R3: [gerência de eventos autorizados, read-only e retomável](MANAGER_EVENTS.md), opcional e sem monitoramento contínuo. R1/R2 preservados.

R4: [alocação QA 50/50, recibos reais e feedback auditável](QA_ALLOCATION.md), candidato parcial; R3 e anteriores preservados.


R5 candidate: optional finite live queue; one start, authorized public/sanitized evidence only, dynamic priority and dependency handling, durable restart, no duplicate dispatch. See [LIVE_QUEUE.md](LIVE_QUEUE.md). Not general autonomous development.


R6 candidate: opt-in local receipt-grounded discussion separate from R5 queue; structured numerical fact gate and human review, raw reply preserved and general conversation not homologated. See [DISCUSSION.md](DISCUSSION.md).


R7 candidate: deterministic relation summaries over receipt-grounded cards and explicit abstention; manual no-model preview verified. Real-model plan generation not homologated. See [RELATIONS.md](RELATIONS.md).


R8 candidate: optional deterministic mini-executable pool (.pyz, not native exe), persisted build/run checkpoints, two bounded CPU slots, actual fixed artifact production and verification. See [MINI_EXECUTORS.md](MINI_EXECUTORS.md).


R9 experimental: explicit review-derived retrieval index and two pre-registered novel paired model decisions; safe abstention improved in one pair, no grounded completeness gain, no weight training or production activation. See [EXPERIENCE_R9.md](EXPERIENCE_R9.md).


R10 candidate: opt-in four-factory cognitive sidecar connected to ManagerHub/Orb; actual synthetic bounded review and native feedback quarantine, not NERAEL import or weights. See [COGNITIVE_BRIDGE.md](COGNITIVE_BRIDGE.md).


R11 experimental sidecar: nine trainable synthetic rankers, typed DAG microflows, deterministic coordinator/bridge, preregistered A/B/C and checkpoint replay. See [MICROFLOWS_R11.md](MICROFLOWS_R11.md); no default activation or general reasoning claim.

R12 experimental: shared immutable technical N1 references and 10 independent role deltas; neural ranker failed paired holdout, R12b 40 native factory invocations with recipe abstentions; no promotion. See [VARIANTS_R12.md](VARIANTS_R12.md).

R13 experimental organizational mesas: pinned shared technical hierarchy and role-local typed routines, dependency-aware scheduling, cache and separate opt-in new need research. See [MESAS_R13.md](MESAS_R13.md). No full native hierarchy or production activation.

R14 scoped real read-only public MRCF aggregate review via New API and R13 typed mesa routines. No MRCF rerun, no model or promotion, missing metrics abstain. See [REAL_REVIEW_R14.md](REAL_REVIEW_R14.md).

R15 scoped actual live queue + typed mesa public aggregate verification, one start and midflight authorized adenda, native receipts, no replay/model or promotion. See [MESA_QUEUE_R15.md](MESA_QUEUE_R15.md).
