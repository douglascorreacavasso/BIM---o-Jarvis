# Reconciliação de caminhos R1 — candidata, não instalar

O supervisor pode parar novos disparos, porém não para um worker existente. O worker observado tem checkpoint natural e lock exclusivo; não existe pausa cooperativa instantânea. Não executar este candidato em base viva.

## Contrato
- O host nativo autorizado fornece manifestos completos **relativos à mesma raiz autorizada**, obtidos por coleta legítima de metadados e SHA-256 previamente comprovados. O planejador não abre o conteúdo de arquivos. Não aceitar hash do renderer, usuário ou fonte externa como prova. SHA ausente é HOLD para mudança de endereço; nunca inferir igualdade por nome, tamanho ou mtime.
- Comparação exata por SHA + tamanho + mtime. As identidades duplicadas ou colisões ficam em revisão; cadeia de raízes/reparse e políticas do worker devem ser checadas pelo host antes de produzir os manifestos. A exclusão conservadora adicional omite materiais protegidos. Caminhos com separadores/escapes inválidos são recusados.
- Mantém pendência no mesmo caminho e metadados iguais, sem declarar identidade verificada. Novos caminhos não pareados ficam em fila de revisão, não executados.
- O plano é determinístico e somente leitura. A aplicação em transação exige que o chamador **nativo e confiável** detenha o lock real do worker durante toda a operação e confirme independência/ausência do processo, checkpoint, identidade de DB, verificação dos manifestos e autorização explícita do plano. A função não abre processos nem substitui o protocolo nativo. O callback das fixtures é somente sintético; não é autoridade real.
- Transação conserva conteúdo/resultado nativos e registra alias e preimagem antigos, sem reescrever JSONL de produtos, sem apagar arquivo/linha. Moved pending without hash vira HOLD, não é assumido igual. CAS das linhas e autoridade antes/depois, rollback SQLite em falha.
- **HOLD produção**: integração do host para caminhos absolutos existentes, vínculo de alias com leitor de produtos, lock + status verificados e reconciliação de categoria, captura autorizada dos hashes, reindexação incremental explícita de diretórios e novos itens, teste com versão real do worker. Não iniciar nova varredura por cima da reorganização. Este módulo não executa nada em produção e não torna novas pastas automaticamente consumíveis.

## QA
`cd candidate/path_reconcile && python -B -m unittest -v test_path_reconcile`
15 testes sintéticos incluindo mudança/renome, colisões, duplicatas, proteção, metadados, pausa/lock, CAS, rollback e escopo. Sem caminhos reais, base de mineração, dados privados ou arquivos de usuário.
