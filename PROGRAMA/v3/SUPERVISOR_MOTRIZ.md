# BIM V3 — supervisão restrita MOTRIZ e LOTE50
Candidato local do repositório BIM, baseado em candidate/bim-v3-cain24-20261228. Reusa Store/migration/ledger e UI V3 nativos. Não restaura cérebros, bancos históricos, NERAEL, providers ou outras frentes. Entrada supervisor_entry.py cria perfil dedicado, com marca/receita SHA, single-instance lock e sem modelo/inferência. O launcher BIM V2 existente não é substituído.
## Escopo autorizado
- LOTE50: observa o status JSON e PID do worker existente, a origem e zero alterações. Apenas se checkpoint resumível e processo/lock livres, recursos OK (CPU ≤55%, RAM livre ≥6,5 GiB, E ≥30 GiB), lança exatamente o worker e interpretador com SHA fixados, argumentos `-B <worker>`, sem shell. Não abre fonte nova nem duplica o worker. Saída terminal, erro ou ambiguidade não é reiniciada às cegas.
- MOTRIZ: capability nativa local schema motriz-supermotor-processor/1, candidate r1, host 127.0.0.1, PID/exe validado. Status nativo, token efêmero não persistido, opt-in BIM no próprio MOTRIZ. Start exclusivamente mode auditado, batch_size 1, source bim e audited_pending >0, resume apenas paused_recovery nesse modo. Não retoma pausa manual, não cria motores a partir de metadata, não publica automaticamente; se capability ausente/antiga, aguarda. Após boot, só executável oficial previamente observado e autorizado (SHA idêntico), estado em andamento e nenhuma instância viva. Sem fallback.
- Pausa/encerramento do supervisor não mata worker externo. Recurso insuficiente bloqueia novos starts/resumes. Avisos locais deduplicados no status.json e ledger BIM, sem mensagens externas.
## Inicialização
Usuário autorizado pode registrar Task Scheduler por usuário no logon, execução única limitada, sem administrador, apontando para supervisor_entry.py com stage/recipe/SHA específicos. Sem cadastro automático no código, sem reiniciar PC. Desabilitar tarefa e encerrar supervisor na UI; rollback mantém perfil e checkpoints. A receita local é própria da máquina, não publicar caminhos/configurações do usuário.
## QA
Testes em perfis temporários / API e processos falsos, entrada nativa HTTP e UI real, sem rede externa e sem dispositivos. O teste unitário test_supervisor_motriz.py é específico Windows E (mineração) / C (instalação) para verificar gates reais de disco. A interface confirma pausa persistente, bloqueia outras rotas, observa worker, não duplica e espera versão MOTRIZ. Nenhum treinamento neural ou motor homologado.

## Monitor local (atalho estável)
O atalho opcional do usuário chama `pythonw.exe -B supervisor_monitor.py`. O script lê o status do stage, confirma PID/executável e identidade do endpoint, descobre URL loopback dinâmica e abre apenas a página vigente. Não inicia tarefas, não usa porta fixa, não usa token. `--check` valida sem abrir janela.
- Pausar supervisão interrompe novas ações, mantém worker já iniciado.
- Encerrar supervisor fecha apenas o BIM supervisor (não mata jobs externos). O estado pausado persiste.
- Para desativar no próximo logon, desabilite a tarefa `BIM-MOTRIZ-Supervisor` no Agendador do Windows. Reativar é operação explícita. Não remova a pasta de dados para manter checkpoint/ledger.
- QA posterior: mudança de capability MOTRIZ de porta simulada 19999→21111 observada corretamente, sem ação duplicada. Monitor live validado via --check, não abriu janela.
