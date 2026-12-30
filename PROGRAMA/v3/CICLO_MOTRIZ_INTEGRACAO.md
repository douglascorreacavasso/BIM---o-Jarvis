# BIM — ciclo íntegro de motores (candidato R1)

## O que esta mudança faz, e o que não faz

O objetivo do gerente é um ciclo duradouro, não uma campanha limitada de triagem. O supervisor atual verifica os processos locais já aprovados e nunca deveria interpretar o recibo `completed` de um lote como conclusão da absorção de conhecimento.

O módulo `motriz_cycle.py` é a projeção **observacional** entregue com o companion R2: mantém a fase nativa e projeta a fase do objetivo em separado. Valida toda a contabilidade conhecida da fila; aponta pendências de qualificação, validação, registro e publicação, sem inventar porcentagem. Não emite comandos. Enquanto não houver recibo integral ligando a última entrada minerada, o catálogo e os destinos, a atividade do ciclo não aparece concluída.

`motriz_workflow.py` é o candidato de **transição por recibos verificados** do gerente. Não instala nem ativa motores; não abre banco, dispositivo ou rede; não lê o acervo; não executa ações arbitrárias. Integrações reais ainda são necessárias. Os testes fornecem apenas verificadores/recibos sintéticos e não provam absorção de material real.

## Fluxo e condições

1. **Entrada:** verificar o recibo do extrator, autorização, origem preservada; ID SHA-256 da unidade de evidência, projeto isolado. Não transportar dados brutos, cliente ou caminhos para GitHub.
2. **Qualificação:** direitos/proveniência verificados, classificação de motor novo/upgrade/reutilização/não pertinente. Metadado sem contrato/prova fica em aguardo; não vira motor. Não converter hold não resolvido em verde.
3. **Deduplicação:** assinatura semântica, catálogo nativo identificado e prova de comparação com capacidade existente. Upgrade conserva ID; reutilização não registra clone. Receita supermotor só quando o catálogo e a prova demonstrarem composição útil distinta, preservando os pais e os contratos por estágio.
4. **Contrato e prova:** export seguro saneado, contrato tipado; prova da fábrica MOTRIZ real, oráculo independente, execução/stress de recursos controlados e ausência de regressão. Não confundir aprovação sintética com garantia geral.
5. **Registro candidato:** recibo da fábrica nativa de registro, sem ativação automática. Repetição/replay rejeitados; promover/ativar exige trilha própria.
6. **Publicação:** somente código/provas saneados aprovados, vínculo ao registro anterior, aprovação específica, commit remoto e readback SHA do payload. Não persistir credenciais. Em caso ambíguo, aguardar revisão.
7. **Destinos:** Fábrica de Regras, Fórmulas, Receitas e Metacognição entregam recibos isolados de absorção verificada ou inaplicabilidade revisada. Não compartilhar/fundir bases e não marcar nenhuma concluída por presença de arquivo.
8. **Fechamento do objetivo:** reconciliação de todas as unidades de evidência elegíveis com a última passagem terminal da mineração, sem novos pendentes; holds resolvidos e cobertura verificável, recibos nativos e publicação remota reconciliados. Até esse gate, o ciclo permanece aberto.

## Coordenação lógica (D29, ainda não homologada)

- BIM Gerente: mantém estado de objetivos, política, orçamento, checkpoint e solicita evidência. `proposal(work)` é apenas pedido tipado; a autoridade não vem desse objeto.
- ÍMPETO: inicia/continua uma missão **previamente provisionada e autorizada** por meio do `GerenteHost` (BIM PR #3, D26). A confirmação de revisão do gerente é específica da sessão, uma única vez. Para o objetivo novo, o catálogo de missões deve ser explicitamente construído e provado; não ampliar uma missão de leitura em D26 para escrita/publicação.
- CAIN: propõe alternativas consultivas nos impasses de qualificação, dedup ou dependência. O planejamento criativo atual (BIM PR #1–2) usa evidência verificada do mesmo projeto e conserva R19/baseline e guardas; não delega. A tríade D28 tem cliente CAIN próprio, testado em laboratório com servidor real e Ollama simulado. Não fundir os dois módulos nem os bancos. Um adaptador de proposta tipada deve manter origem e recibo, sem alterar autorização/execução; nada de fallback para comando gerado por modelo.
- EXEGESE: traduz só contratos tipados compatíveis com o escopo e as capacidades previamente homologadas. Guardas para aprovação, projeto, sistema operacional e dedup persistente.
- Executor Universal: executa somente capacidade homologada com evidência durável; D28 comprovou busca NTFS **somente leitura** em Windows, não autorização para escrever arbitrariamente, enviar GitHub, controlar outros apps ou acessar fontes protegidas. Recibo volta ao ÍMPETO, e BIM verifica/atualiza objetivo. Novas capacidades de escrita/publicação exigem D29+ com orçamento e confirmação específica ou autorização delimitada, lote, prazo, cancelamento e rollback.
- MOTRIZ estágios: o processador R1/R2 já tem auditado (pacotes íntegros), triagem (hold de metadata) e séries R24 (pais fixos); o supervisor em execução só aceita campanha delimitada 3 lotes/30 min/lote unitário. Não mudar esse guard nesta PR. Não repetir a triagem sem qualificar evidência e não publicar automaticamente. 
- **Implementação pendente:** adaptadores confiáveis de ingestão de recibos de mineração; comparação semântica e prova nativa por capacidade; cliente de recebimento realmente suportado pelas quatro fábricas; leitura de publicação remota saneada; provisionamento do host de missões D29 com modelos/recursos autorizados. O reducer só deve receber receipts dessas APIs/host, não texto ou objetos fabricados.

## Testes do candidato

```powershell
python -B -m unittest -v test_motriz_workflow test_motriz_cycle
```

Contraprovas: replay/cross-project, sem verificador, hold sem direitos, metadado não vira motor, prova falha, upgrade duplicado, publicação sem confirmação/readback, fábricas incompletas. Integração de UI, runtime e Supervisor candidatos deve ser testada em stage novo e **não** parar mineração, catálogo, MOTRIZ ou BIM ativos. O supervisor atual mantido sem modificação. Nenhuma leitura de fontes privadas enviada ao repositório.

## Entrada nativa LOTE50 → fila

O extrator LOTE50 atual persiste resultados JSONL com campos `source, bytes, sha256, state, category, features, approved_for_delete`; o checkpoint SQLite registra estados/sha/result; o status agrega `by_category`. Seus descritores são AST estática, nomes e contagens de funções, formas JSON, padrões textuais/CSS e descritores de imagem. Nada disso comprova uma ideia de motor. Não é um produtor de contratos nem um ensaio de comportamento.

O candidato `motriz_intake.py` transforma somente uma declaração de ideia explícita previamente verificada em `motriz-experience-inbox/1`. Exige estado extraído, categoria elegível, digest da extração, recibo/autorização local e assinatura vinculados ao mesmo source SHA. O host precisa fornecer verificadores reais, nunca flags recebidas do arquivo. Não lê caminhos, exclui categoria protegida e nomes proibidos, não abre conteúdo arbitrário, não reingere referência duplicada. O rótulo é gerado de um digest, sem caminho, nomes ou texto fonte. A identidade de fila é SHA derivado da origem+assinatura; isso não é dedup semântico, que continua sendo tarefa posterior do catálogo. Limite 100 unidades/8 ideias por unidade. Mesmo contrato explícito entra como **metadata**, sem inventar prova ou promover.

`motriz_contract_reader.py` é um extrator inicial **somente de declarações nativas motor.json explicitamente allowlisted** da categoria código/motores. O host entrega bytes já autorizados por proveniência, a função confere o hash e tamanho extraído, valida schema declarativo reconhecido, rejeita chave duplicada, campos desconhecidos, origem insegura e contrato sem recibo do verificador confiável. A assinatura estrutural declarada exclui nome/versão e exemplos, mas não é prova de equivalência semântica. Saem apenas hashes vinculados ao recibo. Não faz descoberta, não abre fonte, não executa código ou exemplos, não pode inventar motores. Para fontes gerais, ainda construir produtor de ideias explícitas a partir de conhecimento aprovado, com revisão de direitos/proveniência e sem heurísticas que contem funções como motores.

A interface MOTRIZ R2 já suporta `Fila.ingest_local()`, que confere todos os `inbox*.json` e deduplica por identidade. Seu endpoint `POST /api/supermotor/importar-fila` exige Origin/CSRF e corpo `{"confirmed":true}`. Este candidato NÃO escreve inbox real nem chama endpoint; o próximo gate deve provisionar autorização delimitada para arquivo/lote preparado, avaliar o risco de importar outros inbox preexistentes, receber resposta, verificar o ledger e não repetir em incerteza. Nenhum novo contrato deve ser inferido de metadata. 
   
A projeção `Supervisor.public()` agora oferece `motriz_cycle`, sem alterar os campos nativos, e `mining.intake` contém somente contagem de metadata elegível, sem declarar ideias. O painel distingue as etapas. O `mining_tick` calcula essa observação a partir do status já lido e não abre fonte adicional. Política de campanha, hashes pinados, lease, prazo, guardas CPU/RAM/disco e ausência de publicação automática permanecem intactos. 

QA no Python instalado do BIM: 38 testes cumulativos (9 ciclo, 11 reducer, 10 intake, 6 leitor, 2 integração do Supervisor). O teste `test_native_fila_ingest_local_and_replay` usou o código público da Fila R2 em arquivo fixture isolado `fixture_native_fila.py`, blob Git `1cbc199e0bce5c5afff8d53fed55fb4f07d881d7` ([fonte](https://github.com/douglascorreacavasso/MOTRIZ-Fabrica-de-Motores/blob/research/campanha-bim-limitada-r2/motriz/fila_experiencias.py)). Reproduzir colocando a fonte byte-verificada em cópia temporária de teste, **não** importar a instalação real nem duplicar o código nesta PR. Sem fixture esse teste é formalmente pulado, não considerado aprovado. Dry-run live somente da contagem `by_category` do status: há arquivos extraídos e referências duplicadas, nenhum insight explícito comprovado, nenhuma entrada criada ou ação executada. Sem publicar contagens/caminhos privados.
