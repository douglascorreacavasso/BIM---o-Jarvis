# BIM R17 — retentativa explícita após recibo negativo, integração nativa da Memory

Candidato isolado derivado da integração R16.3.1 (`5afa29a734da3acea5f9ce58648f1b25a9be33e8`). Não substitui a instalação, main, bancos privados ou pesos. A rota pública ainda é `/api/r163`, por compatibilidade contratual.

## Correção concreta

R16.3.1 distingue recibo negativo de conclusão bem-sucedida para **dependências**, mas, ao deduplicar objetivo/ação, trata qualquer conclusão verificada (incluindo `verified_failed`) como `already_completed`. Isso impede uma nova tarefa de retentativa explicitamente registrada e autorizada, de mesmo objetivo, apesar de nenhum resultado de sucesso. R17 altera somente essa condição de deduplicação para consultar o conjunto `successful_completion`, além da descrição do módulo. Mantém o seletor, orçamento, prioridade explícita, ética de autorização, registro imutável, bloqueio de dependências negativas e de duplicatas com sucesso.

Não reabre tarefa terminal, não cria retentativa por conta própria, não executa a proposta. Uma tarefa nova com ID, autorização local e evidência válidos continua necessária. Recibos negativos são preservados e podem fundamentar diagnóstico read-only explícito; não provam sucesso, autorização humana, inteligência geral ou treinamento.

## Prova nativa inédita em nuvem

Fonte **real** `Memory`, `ManagerHub`, `LiveQueue` e `Discussion` recuperada da cópia candidata autorizada R16.2 (`BIM-R16.2-TRIAGEM-TIPADA-CANDIDATA-20261224.zip`, SHA-256 `7218de4479917d013638779eb29a4a07e3b50c2dbb9b745cfdc9089c04642d44`). Somente 16 arquivos de código/manifesto/interface em uma pasta temporária nova; nenhum arquivo de bancos, backlog real ou provas privadas do ZIP extraído. R16.3.1 servidor público sobreposto sem alteração e módulo R17. A API nativa pública pinada do New API foi recuperada no [commit 37da9d3a](https://github.com/douglascorreacavasso/New-API/blob/37da9d3a19ddb030a1fd24359d58b3ae32eb786c/programa/candidato/server.py), SHA-256 `01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60`, igual ao pin do ManagerHub.

**34/34 verificações**, incluindo seis coortes sintéticas inéditas (19 itens em fila, 19 jobs nativos read-only após start explicitamente confirmado, 18 recibos concluídos e um bloqueado; nenhum job de projeto real). `Memory` real recebeu via hook 12 `verified`, 6 `verified_failed`, 1 `blocked_no_receipt`; deduplicação de sincronização sem contagem adicional. Sem inserções manuais de evidência na SQLite. A fila terminou sem provas pendentes e as contagens persistiram após reinício. O check denominado 'raw proof content not copied into Memory' no recibo verifica número de linhas da Memory, **não** é auditoria forense de apagamento de bytes.

43 tarefas tipadas registradas por HTTP real. No seletor original R16.3.1, **6/6** retentativas autorizadas ficaram indevidamente suprimidas pelo recibo negativo. R17 tornou as 6 elegíveis e, sob orçamento de no máximo três, propôs 3 retentativas versus 0 no controle. Duplicata de sucesso, dependência negativa e retentativa negada permaneceram bloqueadas; dependência positiva e diagnóstico negativo explicitamente autorizado elegíveis. Nenhuma proposta disparou job. Replay do snapshot idempotente, conflito recusado, isolamento entre clientes com Memory real e cadeia nativa válida antes/depois do reinício. Provas novas, não repetição dos 160 casos R16.3.

## Reprodução isolada

`python -B test_r17_native.py --archive <pacote R16.2 autorizado> --native-api <server.py New API pinado> --r163-server <source/PROGRAMA/v3/server.py da experiência R16.3.1> --r163-baseline <source/PROGRAMA/v3/triage_r163.py da experiência R16.3.1>`

O programa valida os quatro hashes e a cópia R17, extrai somente allowlist de código, cria perfis temporários e remove-os no fechamento, sem usar histórico privado. Servidor e APIs limitados a loopback; broker de inventário sintético, não há chamada a modelo nem serviço externo. O teste exige ambiente com escrita temporária e permissão para loopback. `proof-r17.json` registra hashes, métricas e limites. Não é teste de navegador, Windows, fila real do proprietário ou homologação visual. Próxima etapa: validar visualmente a candidata e, se o responsável autorizar, usar uma fila real de tarefas novas sob supervisão. Sem promoção ou treinamento.
