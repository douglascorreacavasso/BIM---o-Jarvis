# Conversar com BIM — R2

Interface nativa Windows, vinculada à bolha do BIM por menu da bandeja e clique direito. Usa CCS internamente para intenções básicas em português, sem depender de modelo. O runtime de supervisão restrito continua intocado; sua rota antiga de conversa não é desbloqueada. Entrada nativa separada lê o status existente e registra apenas memória própria de intenções e eventos, não corpus, comandos, segredos ou histórico bruto de outros hosts.

- Intenções de conversa natural, contexto de atividade, pronomes de acompanhamento e memória de pedidos estruturada.
- Consulta de mineração E, MOTRIZ, duplicatas e telemetria recente; catálogo consultivo de ferramentas (New API/XA sem disponibilidade operacional comprovada).
- Propostas com confirmação específica só registram pedido para revisão; não simulam início de trabalho, não concedem nova capacidade nem executam comandos livres.
- Fallback modelar somente via endpoint local já ativo e modelo leve já carregado; guardas de recursos e lock compartilhado. Sem download/start automático. Fallback pode abster-se.
- Feed de atividades usa os journals já existentes: baseline inicial, dedup persistente, reconciliação na abertura, consulta periódica quando a janela está aberta. Emite transições comprovadas e avisos de etapas, nunca confunde conclusão nativa com objetivo inteiro. Sem novo scheduler, sem abrir imagens/arquivos minerados, sem publicar/excluir.

## Empacotamento

A pasta local `ccs-chat-r2` inclui os fontes desta revisão, o adaptador CCS anterior, guard compartilhado existente e pacote lexical local opcional (privado, não incluído neste PR). `companion_chat.py` verifica pins dos arquivos que lança. Ao empacotar uma revisão para outra máquina, conferir conteúdo e recalcular os pins correspondentes aos arquivos exatos, sem trocar motor CCS indiscriminadamente. A atualização do companion é separada do supervisor.

O patch `patches/bim-native-chat-companion.patch` é mínimo e aditivo, sobre a versão instalada que já contém companion R2 e projeções de proatividade M/D. Aplicá-lo somente após estas bases estarem reunidas (PRs separados), não sobrepor as alterações de proatividade. Nenhum arquivo compartilhado dos outros PRs é substituído nesta branch. O clique direito e item de menu têm rótulo oficial “Conversar com BIM”. O backend de supervisão segue com restrições anteriores.

## Validação

43 testes de unidade/regressão Windows (29 base, 9 host, 5 feed) e nove turnos na janela nativa pelo mesmo entrypoint do launcher, com fixture e status real somente leitura. Prova do mesmo fluxo instalado usando Python do BIM; modelos não usados na prova. Feed reconcilia as evidências já disponíveis e não inventa o que não existe no journal/status; nenhuma prova de execução arbitrária. Instalação incremental testada reiniciando apenas o componente visual, não supervisor ou seus workers. Evidências e dados privados de operação não são incluídos nesta publicação.
