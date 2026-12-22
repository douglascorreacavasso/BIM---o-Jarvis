# BIM — revisão experimental de retomada
Candidato isolado, desligado por padrão. Usa o formato nativo de `Tarefa` do BIM, sem importar os módulos que ligam o executor, os modelos ou as credenciais. Não escreve em `tarefa.json`, lê só o checkpoint nomeado sob a raiz autorizada; não chama o agente, não acessa rede, não executa ferramentas propostas e não modifica grafo, fila, fontes do programa, autorizações ou instalador. O resultado é uma sugestão para revisão humana, não prova de que um artefato ainda existe nem ordem para retomá-lo.

## Uso local
Revisão sem aprendizado: `python PROGRAMA/bat/bim_retomada.py --raiz RAIZ_AGENTE --tarefa ID_NATIVO`.
Para consultar a aprendizagem, acrescente `--memoria PASTA_LOCAL/bim-retomada-v1.sqlite3 --grupo CODIGO_OPACO`. Use pasta existente e exclusiva fora da raiz das tarefas. Registrar feedback é ato separado, com `--feedback rever_evidencia --util 1` (ou `rever_checkpoint` e nota 0/1, conforme revisão efetivamente realizada).
Sem `--memoria`, volta à regra consultiva anterior sem apagar avaliações. Sem suporte ou quando a tarefa está ativa/concluída, o consultor não tenta retomar.

## Mecanismo
A telemetria nativa `status, passo, ultima_mudanca, ultimo_teste_ok, executados, janela` define a cobertura. Sem evidência válida depois da última mudança, sugere revisar o checkpoint em vez de aceitar prova anterior. O modelo só reordena duas revisões já elegíveis. Contagens locais suavizadas por projeto, por contexto de interrupção e por categoria da última etapa usam só notas confirmadas e excluem integralmente o projeto consultado. Exige 3 projetos, 2 avaliações por ação/projeto e margem >0,15 para mudar a escolha. Desempates voltam à regra. Um identificador derivado do checkpoint e da ação deduplica o mesmo feedback, inclusive com outro rótulo de grupo; o banco não salva texto, caminhos, comandos nem saídas. Os códigos de grupo devem ser opacos. Não é rede neural.

## Teste e limites
- `cd PROGRAMA/bat && python -m unittest -v test_bim_retomada`: 3/3. Inclui CLI real com SQLite temporário, registro/recarga, resistência a duplicatas, exclusão do próprio grupo, abstenção e rollback sem tocar arquivos da tarefa.
- A classe `Tarefa` original da revisão `4f1a9ec` foi isolada de seus imports e usada para criar, salvar e reabrir um checkpoint temporário. O novo CLI reconheceu a prova e não alterou os bytes da tarefa.
- Teste A/B sintético, 96 revisões rotuladas em 4 grupos de treino; 24 casos de reserva em outros 6 projetos, cruzando 2 interrupções e 2 categorias da última ferramenta. O consultor acertou a primeira revisão definida pela rubrica em 24/24, contra 12/24 do baseline fixo e 12/24 da regra contextual por última ferramenta. Invertendo a rubrica sem realimentação, caiu a 0/24 contra 12/24; não promover. Não é avaliação de recuperações reais, não garante redução de duplicatas de ações (não executa nenhuma) e não foi homologado na interface/Windows.
