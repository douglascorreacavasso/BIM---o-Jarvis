# BIM — supervisão nativa MRC/MRCF e ESCRIBA (25/12/2026)
Duas rodadas reais em candidato R19/R22, adapter native_evidence_review, fila 23→25→27. Cada rodada: backup SQLite de 16 bases com quick_check, restauração testada em cópia (bytes iguais), dry-run com servidor nativo e modelo desabilitado, 2 tickets/recibos efetivos, leitura pós-execução, duplicata de registro = 0; projetos continuam pendentes, prioridades e outras tarefas preservadas, fila inativa. Sem despacho externo pelo BIM ou mudança de pesos/modelos. Os executores independentes fizeram MRC R19 (5/7 REPROVADO) e auditoria visual ESCRIBA (2/6 regiões, não homologada). O estado verified certifica a revisão do recibo, não o êxito do experimento.
Recibos R1: 95072b6b31c2950fca9f9080152d288e8a19b78af781861fce0605886be35de5, 2319e4af3a4c42048d26b144d1d6930559646d58c89d93f287fcda743944e5ca.
Recibos R2: 5d921736758899a99ddd18824692bd460e0d966be16b12a51358bdf430ecfe4b, 3f889ae3de5de68fd20bbac3a8ff7a8d051d404e14788bd21784bbbaaa13fbd1.
Lacuna: adapter atual verifica evidência e não executa programas externos. Próximo passo: contrato tipado de estado, prova e idempotência por executor para acompanhamento incremental, sem repetir cálculo e sem misturar treinamento com validação.

## Terceira rodada de supervisão
Fila candidata 27→28, somente uma revisão nova ESCRIBA. Backup incremental de 16 SQLite, quick_check e restauração byte a byte em cópia; dry-run idêntico, registro duplicado 0, tarefa pendente, prioridade e demais tarefas inalteradas, fila final inativa. Recibo nativo 0bc8db4c6abcf9e39336fd2dd5f669e5a94e8c9594e5d24ceb52e74a6f6ce3d5 certifica revisão da evidência: 20/23 regiões no segundo lote e 22/29 no agregado de duas fotos. Sem aprovação do scanner, sem tradução ou despacho de programa pelo BIM.

## Quarta rodada de supervisão
Fila 28→30; dois novos recibos nativos R20 MRC/MRCF e revisão visual ESCRIBA, 16 backups SQLite, quick_check e restauração em cópia byte a byte, dry-run idêntico, 2 revisões registradas e duplicata 0. Tarefas mantidas pendentes, fila inativa. BIM não despachou programas. Recibos 202e4c6d9e8b68eafd4cf5dc4cbaf6ef2a20c3647143b854dcc73dd9424660fe e cbcb26976d6a7a4076ce2493713e957e120acc38b687bad6622174654d63b871.

## Quinta rodada BIM
Fila candidata 30→31, um recibo nativo novo de revisão ESCRIBA: 40a07be79cd5b5960e7e884352e9ebed51a683ee62487804f12a3d69fdc6d1e5. 16 backups SQLite, quick_check e restauração byte a byte em cópia; dry-run idêntico, revisão 1, duplicata 0, tarefa pending, demais tarefas preservadas, fila inativa. Verificação de evidência, não despacho de programa nem homologação do scanner.

## Sexta rodada de supervisão BIM
Fila 31→32, um recibo nativo R21 negativo: 7777805c042d9dbb34ce3d54a69dba1e3714d3bfe45bb21c6af633f7ab9ec7a4. 16 backups SQLite, quick_check e restauração byte a byte, dry-run, uma revisão e duplicata 0. Tarefa pending, demais tarefas intactas, fila inativa. Verificação de evidência, não execução de programa nem promoção.

## Sétima rodada BIM
Fila 32→33; um recibo R22 negativo: e467bd393ccd0f86f6e5834dce88a8e84a096bd9ef540a675ef9aefce64bfb36. 16 backups SQLite, quick_check, restauração bytes iguais em cópia, dry-run, uma revisão, duplicata 0, tarefa pending, demais preservadas, fila inativa. BIM verifica evidência, não executa scanner nem promove versão.

## Oitava rodada BIM
Fila 33→34, recibo de R23: ee42a0dcf3d253580455ddae8caf546296ad35e3daf968d10b7b833367e74dc0. 16 backups SQLite, quick_check e restauração bytes iguais, dry-run, revisão 1 e duplicata 0, tarefa pending, demais preservadas, fila inativa. BIM certifica revisão de evidência, não execução/treinamento do scanner.

## Nona rodada BIM
Fila 34→35; recibo R24: 53b5b631f6b67f85395327fba4910a5223e93c702943b490f7c81eb225bbf0ef. 16 SQLite backups, quick_check, restauração bytes iguais, dry-run, 1 revisão, duplicata 0, tarefa pending e outras tarefas preservadas, fila inativa. BIM valida recibo, não executa scanner nem promove aprendizado.

## BIM R25 — propositor candidato, não executor
Auditoria: native R16 planner relações tipadas, R163 triagem, manager evidence queue, four-factory cognitive sidecar habilitado com vocabulário artificial/sintético, não interface de evidência real; visão não homologada. Clone de 16 SQLite, restauração exata, seis recibos reais consultados via ManagerHub/discussion.references. Gerador determinístico combinatório: 6 fórmulas AST past-only e 8 receitas geométricas, 14 propostas, duas selecionadas por domínio, quatro tarefas de revisão registradas em R163 nativo no clone, duplicata zero, cinco AST inválidas recusadas, restart idempotente. 11/11 critérios de contrato. Não é autonomia geral. New API local operação fechada proposal-only, tickets MRC e ESCRIBA com queued/running/completed, 2 propostas cada, 3 inputs inválidos e conflito de request recusados, repeat/restart zero geração. Quatro fábricas nativas chamadas 8 vezes em 2 fixtures estritamente sintéticas separadas: Fórmula/Meta candidatas nas duas; Receitas abstenção nas duas; Regras candidate/abstain. Não prova ligação a evidência real ou visão. Código candidato publicado no repositório BIM. Dois testes MRC externos negativos e revisão ESCRIBA sem verdade positiva; outcomes imutáveis 3, geração pós-feedback de quatro AST inéditas no ledger e uma proposta de anotação, total 19 proposals, 3 outcomes, restart zero duplicata, todas sem execução nova. Novidade por hash/AST local, não universal. Pausa por necessidade de nova hipótese causal ou rótulos independentes; nenhum estável alterado.
Décima rodada de supervisão: fila 35→37, backup 16 SQLite, quick_check/restauro byte a byte, dry-run, 2 revisões, duplicata 0, tarefas pending, demais intactas, fila inativa. Recibos 2357f42c19a3a1f1a3b779b09a45d7221d1995c14680402ff6512eab559199a5 e 84b496f80e9ab8f13d9b3633333c5b0011ec8ac731ac81c5bd4c7dff891b1bb3. BIM live não executou os programas e R25 não foi instalado.
