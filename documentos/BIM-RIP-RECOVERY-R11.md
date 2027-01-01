# BIM/RIP R11 — recuperação de observação (candidato sintético)

O R11 acrescenta um agendador de observações com backoff limitado, checkpoint
encadeado, diário durável, lock entre processos e recuperação após interrupção.
Os cinco objetivos continuam sujeitos ao contrato R10. Mudanças, perda ou
adulteração de evidência são reavaliadas sem promover prova parcial a conclusão
global, sem criar autoridade e sem despachar ações.

Este pacote é exclusivamente um candidato de desenvolvimento testável com
fixtures sintéticas. Não integra, ativa nem modifica o perfil real do
supervisor, não instala serviços e não executa hardware. Não representa
comprovação de execução dos cinco objetivos.

A rotina `run_tick` exige um diretório dedicado `r11-ledger-*` e uma função
observadora fornecida por host revisado. Recursos indisponíveis, pausa e a
presença de `stop.flag` preservam o bloqueio. Nenhum acionamento de agente ou
comando externo é executado pelo agendador.

## QA

```sh
python -B -m unittest discover -s PROGRAMA/testes -p test_bim_rip_supervisor_r10.py -v
python -B -m unittest discover -s PROGRAMA/testes -p test_bim_rip_recovery_r11.py -v
```

Os 28 casos R11 exercitam, entre outros, recuperação real de processo após
registro durável, contenção de lock, backoff, invalidação de prova, pausa,
perda de recursos e proteção contra replay. Os seis casos R10 existentes
também são executados. A matriz CI executa os mesmos testes Windows e Ubuntu.

A implementação R11 provém do candidato sintético validado, SHA-256
`9a5c64af6056b26439b3bb8feb11a14172854968fae7f62f5f6365c71d882221`.
O módulo R10 e a fixture sintética compartilhada são reutilizados sem
duplicação nem alterações. O teste foi adaptado unicamente aos diretórios
do repositório, incluindo ambiente explícito para subprocessos sintéticos.

Nenhum adaptador de produção, credencial, autorização, dado privado, fila
real, log de execução ou recibo real acompanha este PR.
