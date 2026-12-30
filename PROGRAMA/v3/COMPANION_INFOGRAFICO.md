# BIM companion: três objetivos observados (R2)
Candidato cumulativo sobre infográfico R1. Atualização visual incremental a 104px lógicos, DPI por monitor. Nenhuma alteração no supervisor ativo, servidor, banco, startup, worker LOTE50 ou MOTRIZ.
- E / mineração: aro externo, andamento baseado somente nas pastas descobertas, completas/pendentes/protegidas. Contagem não é porcentagem do disco inteiro.
- M / objetivo MOTRIZ: aro intermediário, usa project_cycle de motriz_cycle.py. Rodada nativa concluída não significa ciclo concluído. Itens descobertos, selecionados, melhorados, testados, aprovados, registrados e hold continuam pendentes; fila inconsistente ou sem recibo integral não autoriza conclusão.
- D / duplicatas de imagens E: aro interno, registrado em job_registry com mode=consultive_only e waiting_validation. Não há fonte atual verificada usada pela interface. Não inventa progresso, recibo, exclusão ou worker. Não executa comandos, não acessa imagens, não modifica autocontrole do BIM. O futuro adaptador deve verificar a origem e identidade do worker, escopo pessoal previamente autorizado, metadados contemporâneos e recibos antes de projetar atividade. A inclusão do aro não autoriza deduplicação.
- Verde pulsante significa conclusão comprovada da respectiva atividade. A projeção MOTRIZ /1 não declara conclusão integral sem recibo completo de mineração, aquisição, validação, consolidação, registro e publicação. Ciano indica ativo; âmbar espera/revisão; vermelho erro; cinza ausência de telemetria; magenta pausa.
- Qualidade do recorte: antialias interno 3x, alfa de saída binário compatível com chroma key Tk, máscara circular final sem saliências e círculos completos desenhados por elipse sem emenda. Marcador branco de 32° dentro do aro ativo, gira em 12 fases; em espera fica parado. Nenhum marcador falso de atividade.
- Registro genérico JobVisual permite novos objetivos quando suas fontes forem validadas; somente os três objetivos definidos aparecem. Contagens e CPU no centro; tooltip detalha o estado dos três.
- Cache de 18 frames, atualização 240ms apenas se atividade observada ativa/concluída; ausência de telemetria não pulsa.

## Verificação
```powershell
python -B -m unittest -v test_companion_model test_companion_infografico test_motriz_cycle
python -B qa_infografico_hidden.py
python -B supervisor_companion.py --help
```
QA oculto usa a entrada real Companion.image/Tk, transparência nativa no canto e centro, cache e arte, sem chamar supervisor. QA nativo completo de tray/painel somente em janela livre, sem interromper sessão do usuário.

## Aplicação e reversão
Somente quatro arquivos da instalação: companion_art.py, companion_metrics.py, supervisor_companion.py, motriz_cycle.py. Preservar backup, hash e recibo, sem alterar o recipe.json do supervisor. Fechar painel interativamente pelo usuário; reiniciar somente tarefa agendada BIM-MOTRIZ-Companion, jamais o comando Sair que pára supervisão. Confirmar visual=infografico-r2, tray/visível/DPI, job_registry de três objetivos, e mesmo PID/StartTime do supervisor, mineração e MOTRIZ. Para rollback, restaurar apenas os quatro módulos e reiniciar exclusivamente companion quando painel estiver fechado.
