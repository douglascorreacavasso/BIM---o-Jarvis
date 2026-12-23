# L4-29 / L7-03: experimento de recibo verificável (não produção)

Candidato separado, usando API **real** `run_flow(prompt, model, emit, request)` de `server.py` na raiz do repo BIM---o-Jarvis, commit `4f1a9ecf01880a7489296923299df8bf523bdda8`, blob `de1d8b9598b09563231bf3aa37d7e5ce283bd416`. O contrato existente é fluxo pedido/plano/execução/resposta para uma consulta ao modelo, não um sistema de checkpoint. A própria árvore atual também possui a edição desktop em PROGRAMA; ela não participa deste teste. STATUS.md já registra a indefinição do proprietário de fila, retry, cancelamento BIM versus Arquiteto Infinity. Não instalar, não alterar API padrão, fila desktop ou ledger produtivo.

```sh
python -B experiencias/receipt-ab/test_receipt.py
```

A prova só aceita tarefas artificiais prefixadas fixture-, e modelo fixture-model, com request determinístico injetado em run_flow. Não chama Ollama, não usa rede, não abre GUI, não executa ferramenta, não controla arquivos reais. Ledger em memória, snapshot + SHA256 canônico e validação de correspondência de tarefa, recibo, dependências. Replay de conclusão retorna o mesmo recibo sem consultar modelo. Se estado iniciado/incerto/falhou, abstém. Exige digest externo confiável no restore; SHA256 sozinho não autentica conteúdo, não substitui assinatura ou persistência transacional.

## Resultado A/B pré-fixado

64 tarefas novas e 5 tentativas por tarefa: A executa API run_flow sem ledger; B usa mesma API e fixture com idempotência interna. 320/320 eventos finais A, 320 consultas; B 64 novas conclusões, 64 consultas, 256 devoluções de recibo verificadas e nenhuma consulta repetida. -80% consultas **neste cenário de replays artificiais**, sem alegar redução em produção. 21/21 verificações de contraprova/concorrência, incluindo 17 chamadas concorrentes da mesma tarefa e somente uma consulta; 4/4 regressões puras nativas (model_names/generation_metrics). O teste HTTP original não foi executado (sem sockets); fonte padrão preservada.

Falhas antes/depois, perda simulada de commit e checkpoint restaurado são recusadas, não inventadas como sucesso. Os estados iniciados e falhos não são reexecutados automaticamente. A aplicação real exigiria proprietário único da fila, storage transacional durável, política de revisão manual/recuperação e testes de processo fechado. Não prova retomada do processo, exatamente uma execução distribuída, persistência real, segurança/autorização, autonomia, interação com terceiros ou integração produtiva L7-03. Nenhuma alteração nos arquivos pessoais. 
