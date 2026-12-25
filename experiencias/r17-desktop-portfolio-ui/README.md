# BIM V3 — candidato desktop R17 e carteira consultiva

Overlay experimental sobre R16.2 (fonte orbital, Memory, ManagerHub, LiveQueue, Discussion, MiniPool) + endpoints R16.3.1 e seletor R17 preexistentes nesta branch. Não altera main, a instalação estável ou o congelado R15. O pacote contém somente código; não inclui bancos de dados, tarefas particulares, recibos, capturas da carteira ou pesos.

## Montagem
Aplicar os arquivos de `source/PROGRAMA/v3` à árvore candidata R16.2 completa, mantendo os módulos orbitais e auxiliares existentes. Sobrepor também o seletor R17 e `v3.js` já publicados nesta linha de experimentação. A API New API é pinada pelo ManagerHub; não substituir o hash exigido. `entry.py` admite BIM_NATIVE_API para a fonte pinada e o lançador BIM_PYTHON para o Python local. O perfil e a memória R16 são diretórios do candidato; usar backup SQLite consistente, não copiar um banco aberto diretamente. Preparar catálogo e carteira explícitos localmente; `--prepare` registra metadados tipados e propostas, sem despachar. Não compartilhar o arquivo de carteira. O executável Windows é compilado por csc com WebView2 Core, WinForms e ícone autorizado do próprio projeto. Sem instalador/promover para estável neste teste.

## Validação realmente observada no desktop
- Compilação nativa WinForms/WebView2 concluída.
- Processamento de metadados via fila nativa: 16/16 recibos verificados, 16 tarefas consultivas registradas, 13 pendentes, 3 bloqueadas. Repetição da mesma inscrição: 0 novas tarefas. Otimizador: 3 propostas, nenhum despacho, comando ou treino.
- WebView2 CapturePreview do candidato em 1280×850 e 1024×720: 16 linhas, 3 controles de janela presentes, largura da rolagem horizontal igual à do viewport, orbe compacto presente. Inventário Windows mostrou uma janela BIM V3 do executável candidato; versão antiga não aberta.
- Pendências de QA visual: contraste das barras de rolagem e aperto do campo de texto na menor largura; controles min/max/close e orbe compacto precisam de teste funcional manual, não apenas presença DOM. A captura de interface demonstra a carteira, não execução autônoma de projetos.
- Não há comprovação de treinamento neural, modelo de voz, agentes externos, realização das tarefas particulares ou liberação do pager tensorial. Quatro fábricas auxiliares e grafos/especialistas permanecem limitados às interfaces e contratos R16; não alegar aprendizado neural por metadados. Os recibos de atribuição provam apenas integridade dos metadados, não resultados de trabalho.
- O teste R17 nativo sintético público anterior está na branch; nesta sessão local a validação efetiva foi o fluxo de carteira e as capturas acima. Não alegamos revalidação de toda a suíte.
