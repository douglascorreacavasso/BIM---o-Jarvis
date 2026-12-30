# BIM companion: infográfico operacional R1
Substitui apenas a arte da bolha e seu modelo de visualização (96 px lógicos, DPI por monitor). Sem alterações em supervisor_motriz, servidor, bancos, worker LOTE50, MOTRIZ, painel WebView, permissões ou startup.

- Aro externo (E, mineração): proporção de pastas já concluídas ENTRE as pastas descobertas no status (ciano); protegidas (âmbar); pendentes (trilho escuro). Inventário descoberto pode crescer. Não representa todo o disco nem etapa de mineração concluída.
- Aro interno (M, rodada MOTRIZ): estado nativo da rodada; quando ativa, animação indeterminada, sem percentual fabricado.
- Centro: contagem abreviada de pastas completas E e CPU medida, arredondada; E/M mostram fases reais separadas. Tooltip mostra observação exata, extraídos e publicados/total do MOTRIZ (não equivale a novos motores homologados).
- Cada aro tem cor e movimento independentes: ciano ativo, âmbar espera de recurso/nativo, vermelho erro, roxo pausa, verde pulsante quando a respectiva atividade termina. Doze fases, 240ms/frame e cache máximo 18; pulse verde indica conclusão da rodada observada, não motores aprovados. Estado sem telemetria fica sem métricas ou pulsação. Estado de erro de uma tarefa não apaga a observação válida da outra.
- Ícone de bandeja separado para preservar o anterior. Clique, arraste, DPI, tray e entrada do painel permanecem.

## Testes
No ambiente com Python/Pillow/Tk do BIM, executar:
```powershell
python -B -m unittest -v test_companion_model test_companion_infografico
python -B qa_infografico_hidden.py
python -B supervisor_companion.py --help
```
QA oculto exercita a entrada nativa Companion.image com Tk retirado, cache, renderização de estados e arte PNG, sem chamadas ao supervisor. Para homologação completa, executar o QA nativo original em estágio separado, apenas quando não houver interação do usuário; esse QA abre temporariamente bolha/tray/painel de teste. A prova oculta não substitui o QA de tray/WebView nem o teste da instalação real.

## Atualização incremental
Guardar cópia da versão anterior. Copiar apenas companion_art.py, companion_metrics.py e supervisor_companion.py, mantendo os demais módulos intactos; documentação e testes não são necessários para produção. Não fechar um painel nativo aberto pelo usuário. O comando Sair da bandeja encerra a supervisão e NÃO deve ser usado para atualizar a bolha. Aguardar sessão ociosa e reinício isolado do companion; verificar o novo status `visual=infografico-r1`, tamanho DPI, janela/tray e PIDs de supervisor/worker/MOTRIZ antes/depois. Reverter apenas esses arquivos se necessário.

