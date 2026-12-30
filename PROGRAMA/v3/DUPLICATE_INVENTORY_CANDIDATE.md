# Duplicatas de imagens E: candidato de inventário somente leitura
Não instalado, não executado em E. A fonte anterior não foi localizada; a integração do companion R2 registra D como consultivo e aguardando validação. A conclusão de inventário nunca equivale à remoção de arquivos.

O candidato exige revisão humana prévia da lista EXATA de diretórios de imagens pessoais autorizados em E. Não aceita a raiz E inteira, sobreposição, caminhos relativos, projetos, arquivos de referência, bibliotecas protegidas, NERAEL, reparse points ou arquivos com múltiplos hardlinks. Candidato não decodifica imagens, não escreve no original, não renomeia, não move, não remove. SHA-256 somente em colisões de tamanho, com identidade de arquivo/volume, tamanho, mtime e nlink verificados antes/depois. Cotas explícitas de diretórios, imagens e bytes; monitoramento de CPU (<55%), RAM (>=6,5 GiB), E (>=30 GiB), saída (>=5 GiB), pausa com cooldown. Checkpoint SQLite e lock por instância em estágio separado. Relatórios locais contêm caminhos, não publicar.

## Contrato de observação /1
status.json de um futuro worker revisado:
- schema=bim-duplicate-inventory-observation/1, mode=read_only_inventory, scope=confirmed-personal-images-E
- run_id, pid, updated, updated_utc, recipe_sha256; recepção futura deve conferir receita aprovada, código/script/interpretador e PID/identidade atuais, tempo de observação e origem do arquivo.
- phase=inventory_running, sha_running, waiting_resources, held ou review_ready. review_ready significa candidaturas para revisão, NÃO tarefa de remover completa.
- directory_counts, image_counts, candidate_groups, candidate_excess, hashed_bytes, resources.
- source_changes=0, removal_authorized=false, removed=null, requires_review=true.
Sem evidência verificada, o anel D deve continuar aguardando fonte/validação. O companion não consome este formato automaticamente; apenas um adaptador revisado e autorizado poderá fazê-lo. A etapa posterior de exclusão exigirá nova verificação exata de SHA + identidade, keeper, escopo e recibo; não está contemplada aqui.

QA: somente os testes de contrato sintético test_duplicate_inventory_contract.py, sem invocar run() ou consultar arquivos reais. Não promover até teste isolado com fixture de arquivos, validação de segurança e autorização do processo/scope.
