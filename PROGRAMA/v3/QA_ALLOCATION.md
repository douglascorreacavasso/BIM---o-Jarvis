# BIM V3 R4 — alocação de QA 50/50, tarefas reais e revisão auditável

Integração candidata opcional, sobre R3. O piloto divide **quatro tarefas QA elegíveis**, duas para BIM e duas para responsável humano/root. Não é 50% de toda a produção, tempo igual ou nove agentes autônomos. Os nove papéis existentes aparecem somente como `role_hint` (roteamento/futuro estudo). Nenhuma inferência, treinamento neural, atualização de pesos ou comando arbitrário é introduzido.

## Operação

- Plano explícito JSON, quatro tarefas distintas; duas owner `bim`, capacidade `new-api.technical-qa`, e duas owner `root`, capacidade `independent-qa`. A fila BIM tem máximo de duas em execução; não aloca novo lote enquanto houver tarefa BIM alocada/em execução. A confirmação não conta como trabalho realizado.
- O responsável inicia tarefa BIM, anexa evento e bundle técnico autorizado; worker New API real e pinado verifica independentemente os bytes/hash de documentos JSON/texto público, SHA do blob Git, listas, contagens booleanas, valores, trechos divulgados e fórmulas aritméticas finitas (Decimal). Não interpreta instruções do documento, não usa código externo, shell, caminho arbitrário, arquivo salvo automaticamente, rede externa ou modelo.
- Um resultado técnico reprovado permanece `verified_failed`, com checks que falharam e recibo real. Não promove projeto. Um job técnico bem-sucedido é vinculado a uma única tarefa; recibo importado anterior, meras asserções ou cadastro não valem como execução BIM dessa tarefa. Duplicata não reenvia o mesmo ticket.
- Root registra um recibo explícito com checks efetivamente feitos, hashes da evidência, escopo/limites e tempo informado. É `execution_owner=root_reported`, não tarefa executada pelo BIM, nem tempo wall do gerenciador. Resultado bloqueado não é contabilizado como execução com evidência.
- Revisão posterior independente do root e aceite explícito. Feedback append-only por tarefa, registrados também nós de lição em SQLite, com indicação **registro de experiência, sem mudança de pesos**. Repetição idempotente; falha de QA não vira aprovação. Checkpoints/recibos persistem após reinício, sem reexecutar tarefa.
- Eventos posteriores de status ou contraprova separados do lote QA fechado não aumentam artificialmente o número de tarefas 50/50.

## Contrato de bundle técnico

Envelope de evento R3, `kind: "technical_qa"`, `proof_sha256` dos bytes exatos de um JSON com schema `bim.technical-qa.bundle.v1`, lista limitada `documents` e `checks`. Cada documento: `id`, `kind` (`json` ou `git_text`), `sha256`, `git_blob` (SHA-1 do Git para texto público, null para JSON), `bytes_b64`. Só operadores fixos: json_eq, list_count, text_contains, json_text_contains, text_occurrences, bool_count, multiply_divide. O último aceita literais numéricos finitos, multiplicação/divisão e arredondamento definido, nunca eval ou expressão de código. Claims extraem fatos de `derived`, inclusive checks_total/checks_passed. O resultado tem linhas verificadas e hashes, não bytes brutos. Para falhas, conservar o recibo e não registrar aprovação. A estrutura valida consistência e integridade, não garante a verdade externa de um documento.

### Revisão e interface

Em `PROGRAMA/v3`, iniciar o mesmo candidato com `--manager-native` (módulo API SHA-pinada) como descrito em MANAGER_EVENTS.md. Aba Gerência: anexe plano explícito, confirme, inicie tarefa BIM e anexe prova do evento técnico. O recibo é ligado à tarefa ativa. A API local `/api/manager/qa` recebe contratos fechados (allocate, start, finish, root-result, feedback) com mesma origem e confirmação. Sem rota de execução de comandos. Campo root-result é relatório do próprio responsável, jamais evidência independente do BIM; a auditoria do humano permanece verificável pelo hash informado. O painel mostra alocado/com prova/revisado separadamente; cartões de projetos e recibos ficam disponíveis após reinício.

## Resultados verificados

- Cenário real autorizado privado: quatro tarefas distintas, duas BIM com jobs New API reais e duas verificadas independentemente pelo root. 17 e 22 checks técnicos (fórmulas/reconciliação, não testes físicos/inferências), 2/2 + 2/2 recibos e quatro feedbacks de escopo. Nenhuma chamada LLM, nenhum agente fictício. 19 checks do fluxo R4 e 12 checks de restart/revisão. O tempo de ponte e tempo do responsável foram registrados como medidas de escopos diferentes, não falsa equivalência.
- Testes sintéticos: 20/20 inclusive plano incorreto, duplicata, resultado técnico reprovado de verdade via API, revalidação sem replay, hash/recibo root, feedback append-only/idempotente, contagem alocado vs executado, reinício, sem persistência de fonte bruta.
- Os resultados reais, provas, hashes e capturas privadas ficam no workspace local autorizado e não são publicados neste pacote source-only.
- Reproduzir sintético com BIM_R4_TEST_STAGE apontando para pasta nova descartável e BIM_MANAGER_NATIVE para módulo aprovado, `python -B test_technical_allocation.py`.

**Limites:** root ainda revisa as tarefas; roteamento de todos os programas, agentes especialistas reais, treinamento de pesos, processamento autônomo contínuo e promoção automática não foram demonstrados. R2 tensor paging continua bloqueado. Voz/tela/mic/TTS/inferência normal permanecem desligadas. Main, instalações e projetos originais não são alterados.
