# BIM V3 R3 — gerência de eventos autorizados

Integração candidata opcional no shell orbital. Não substitui a conversa normal, não inicia com Windows e não ativa microfone, câmera, tela, TTS ou monitoramento de fundo. Nenhuma inferência, comando de shell ou ação externa é necessária para este módulo. Não presume que um contexto de projeto seja homologação integral.

## Fluxo

1. Um operador anexa explicitamente dois JSONs: envelope de evento e evidência autorizada. O servidor só recebe os bytes selecionados (limite 256 KiB), SHA-256, claims e contexto; não varre discos, não lê caminhos enviados pela página e não usa rede externa.
2. Valida tipo, hash, IDs/ordem, ponteiros de campos limitados, valores esperados e relações numéricas. Para comprovantes booleanos conta os checks; para recibo anterior, verifica SHA do recibo completo de uma tarefa read-only e o importa **sem reexecutar**.
3. Para um evento novo, usa operação restrita da New API local com módulo de hash fixado; a operação só lê a cópia dos bytes autorizados em memória e produz fatos/recibo, com queued/running/completed. Nenhum modelo, código, comando, download ou arquivo arbitrário pode ser executado pelo evento.
4. O banco global existente mantém projetos/eventos/tickets, hash semântico, estado, contexto declarado e fatos selecionados; checkpoint e recibo final são transacionais, ledger BIM append-only encadeado. Não armazena o JSON bruto da evidência. O operador deve limitar claims/contexto ao necessário.
5. Exato replay do ID/hash revalida os fatos já verificados, sem novo ticket. Mesma prova do mesmo projeto e tipo com outro ID é deduplicada. Conflito de ID, hash divergente, ordem antiga ou campos desconhecidos são recusados.
6. Reinício explícito em stage candidato marcado recupera os estados/checkpoints; não reenvia tickets. Um ticket interrompido sem resultado confiável fica `awaiting_authorized_revalidation`, não despacha automaticamente, exige reconciliação manual. Nenhum monitoramento contínuo: novos eventos precisam chegar por anexo autorizado.
7. A interface separa o contexto informado pelo operador dos fatos verificados, exibe os projetos e permite expandir fatos/recibos e histórico. Não declara aprovação geral.

## Abrir candidato local

A partir de `PROGRAMA/v3`, preparar módulo New API aprovado (SHA-256 01396197a7c1b28fc6eee438e351801aa7aadb8b46b5c62ad596559dca567c60 da experiência candidata anterior), Python 3.11+ e psutil se for consultar telemetria. A opção exige o caminho explícito de arquivo pinado; não permite plugins arbitrários.

```powershell
python -B server.py --stage C:\BIM-QA\gerencia --manager-native C:\BIM-QA\native\new_api_server.py
```

Abra o endereço loopback impresso e a aba **Gerência de eventos**. Enter encerra. Para reabrir exatamente a sessão candidata:

```powershell
python -B server.py --stage C:\BIM-QA\gerencia --manager-native C:\BIM-QA\native\new_api_server.py --resume-manager
```

Sem `--manager-native` a gerência fica desabilitada. O reinício exige marcador de stage criado pelo módulo. Não usar diretórios de dados de produção.

### Envelope autoral sintético (exemplo)

```json
{
  "schema": "bim.manager.event.v2",
  "project_id": "fixture-project",
  "event_id": "fixture-event-1",
  "sequence": 1,
  "previous_event": null,
  "kind": "json_counts",
  "proof_sha256": "<sha256 dos bytes exatos do arquivo de evidência>",
  "claims": {
    "accepted": {"path": ["after", "accepted"], "expected": 2},
    "rejected": {"path": ["after", "rejected"], "expected": 1},
    "attempted": {"path": ["after", "attempted"], "expected": 3}
  },
  "relations": [{"sum": ["accepted", "rejected"], "equals": "attempted"}],
  "operator_context": "Prova sintética, sem homologação geral."
}
```

Evidência correspondente: `{"after":{"accepted":2,"rejected":1,"attempted":3}}`. Calcule SHA-256 dos bytes reais; próximo evento tem sequência 2 e previous_event do primeiro. Tipos aceitos: `json_counts`, `boolean_checks` (objeto de checks booleanos + errors e blocked inteiros, claims path ["derived","checks_total"] etc.), e `manager_receipt` (comprovante anterior com status.ticket.result/receipt_sha, completed, read_only=true/complete=false). Contexto do operador não é factual automaticamente: claims verificam valores, não certificam significado externo do documento. Toda evidência deve vir de fonte autorizada.

## Testes e limites

- Cenário real autorizado privado: 2 projetos, 5 eventos/tickets (1 recibo anterior importado, 4 novos jobs read-only), 43 checks em processos sucessivos e revalidação adicional após reinício. Nenhuma nova chamada ao modelo. Replays, hashes/ordem/contextos divergentes e campo de comando recusados. Estado recuperado após encerramento e novo processo.
- Regressão sintética final: 16/16, inclusive recovery pendente sem replay, projeção de fatos, checkpoint transacional e não persistência do conteúdo bruto.
- Regressão de interface R1/R2: 22/22. Nenhum erro de página ou rede externa permitida.
- Relatórios/dossiês e capturas reais permanecem no workspace local autorizado, não fazem parte desta publicação source-only. Sem modificar instalação, main ou projetos de prova.
- Reproduzir sintético: configurar BIM_MANAGER_TEST_STAGE como diretório novo e BIM_MANAGER_NATIVE como módulo pinado, executar `python -B test_manager_hub.py`. Para regressão orbital anterior, `python -B test_ui.py` com BIM_UI_PROOF novo.

**Limites:** não é agente geral autônomo, não prova gerenciamento de software arbitrário, monitoramento contínuo, treinamento neural, publicação, integração de todos os programas ou recuperação automática de operação desconhecida. O cenário de manager LLM anterior foi uma sessão QA limitada; este módulo não invoca LLM. R2 pager de pesos continua bloqueado; inferência normal ainda desabilitada no aplicativo candidato.
