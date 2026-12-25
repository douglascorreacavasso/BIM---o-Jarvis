# BIM R18 — auditoria supervisionada de recibos reais publicados (25/12)

Candidato isolado sobre BIM R17 (59aaf9f97e8173dc439eec6ea7217b11044e900b). Nenhuma alteração de runtime, motor neural, instalação, main ou banco produtivo. Usa a fonte autorizada R16.2, a API local New API pinada, Memory, ManagerHub, LiveQueue e seletor R17 exatos; o novo experimento testa **evidências reais de versões candidatas**, não execução dos seus projetos de origem.

## Resultados

- 12 arquivos Git lidos por commit exato e verificados por SHA Git e SHA-256; oito eventos de origem a partir de nove documentos (PRISMA tem recibo JSON e README). Os restantes três arquivos são código nativo pinado.
- 41 comparações independentes sobre os documentos: 40 aderentes ao escopo e uma negativa intencionalmente testada contra o requisito de gate positivo do CAIN Studio R9. A reprovação do CAIN permanece **verified_failed**, não promoção: 3 suportes qualificados, 1 seleção por braço em 24 mundos, gate=false, zero avaliação funcional. Não somar estes números aos testes originais.
- As demais sete evidências ficaram verified **apenas no escopo da leitura**. PLAYER ARM R7/R8 são APK autoral/ISA Linux, R9 planejamento sem boot; QA46 é contrato sintético sem Unity; PRISMA R9 Linux; CCS Node-RED R4 HTTP/DOM fixture/runtime local; MOTRIZ contrato e ECO, não matriz completa.
- Backlog operador: sete tarefas, cinco revisões read-only e duas físicas bloqueadas. Prioridade zero sem fingir preferência humana. BIM propôs três revisões (CAIN, CCS, MOTRIZ) com orçamento explícito. O operador autorizou a comparação local e ela executou de fato pela fila nativa: 12/12 novos checks. As revisões foram concluídas e o segundo plano escolheu as duas restantes (PLAYER ARM e PRISMA), sem executá-las; tarefas Unity/boot ficaram bloqueadas.
- Memory recebeu **11 registros** (10 verified de leitura e 1 verified_failed), sem duplicação no sync, sem inserções diretas em SQLite. A cadeia passou, replay foi idempotente e reinício preservou a Memory sem redispatch. 23/23 verificações de orquestração; zero chamadas de modelo, alterações de pesos, comandos de projeto ou ações externas. Não demonstra inteligência geral ou aprendizado neural, nem comprova os testes originais de forma independente.
- Primeira tentativa de bancada usou 4096 MB de telemetria no harness e a fila pausou pelo piso nativo de 6144 MB: timeout sem novos jobs. Corrigida a medição para MemAvailable real de /proc/meminfo, sem mudar o piso ou o runtime. A execução bem-sucedida foi a segunda tentativa, a primeira que comparou os recibos.

## Reprodução

Requer o ZIP autorizado BIM-R16.2-TRIAGEM-TIPADA-CANDIDATA-20261224.zip (SHA-256 7218de4479917d013638779eb29a4a07e3b50c2dbb9b745cfdc9089c04642d44) e cópias locais autorizadas dos repositórios com os commits disponíveis. `prepare_pins.py` apenas lê Git show dos repositórios, confere SHA e produz JSON de entrada. O manifesto imutável de cada arquivo está dentro de `proof-r18.json`.

```sh
python -B prepare_pins.py --root /pasta/dos/repositorios --proof proof-r18.json > pins.json
python -B test_r18_real.py --archive /caminho/arquivo.zip --pins pins.json
```

O teste usa apenas arquivos de código/manifesto do ZIP, perfis temporários e HTTP loopback; não inclui DB original ou mídias. Exige Linux, RAM disponível acima do piso nativo e permissão de loopback. IDs, hashes dos tickets e tempos podem variar; o conteúdo fonte e as verificações ficam fixos. GUI, Windows, aprovação de promoção e o aprendizado do motor neural não foram testados. A próxima ação real do PLAYER depende de PC/host compatível, sem BlueStacks instalado.
