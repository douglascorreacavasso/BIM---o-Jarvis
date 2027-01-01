# BIM R6 integrado — candidato isolado de revisão

R6 conversa/registro de projetos + admissão nativa R1 do RIP + watchdog de progresso R1. **Não é uma atualização aplicada, não é release, não é instalador.** Todo conteúdo nesta pasta está isolado de `PROGRAMA` e da instalação. Não sobrescreve o host divergente da outra conta.

## Integração efetiva do lançador
- A instalação atual tem o ponto de entrada nativo já existente em `PROGRAMA/ccs-chat-r4/bim_ccs_chat_native.py`, com a mesma pasta de stage BIM e o mesmo `history.json` R4. `v3/companion_chat.py` é a ponte da bolha/bandeja para essa entrada. Foram reconciliados os 19 pins (14 existentes atualizados quando necessário + 5 módulos novos). Não criamos outra pasta de instalação, outro aplicativo ou atalho.
- O arquivo `history.lock` já existente continua sendo a exclusividade de uma instância. O candidato anota somente PID após o primeiro byte travado e, na segunda abertura, tenta focar a janela com mesmo PID e título; sem fechar processo, sem iniciar supervisor, sem afirmar foco se o Windows não permitir.
- O painel supervisor segue acessível pela bandeja, item "Painel de supervisão". O monitor secundário apenas verifica o PID/endpoint local existente e abre o painel; não inicia mineração. Não alteramos nenhum atalho do PC.
- O watchdog produz diagnóstico sem ação/restart automático. Corrigimos a projeção: `held` validado vira revisão necessária na conversa, sem ocultar os outros anéis. O supervisor original preserva as guardas e política de reentrada; recebemos apenas overlay verificado.
- O gerente principal mantém o fluxo R4/R1, proposta e confirmação exata para **registro em revisão**, não execução. A lista usa os recibos do RIP verificados, sem ler histórico antigo ou fontes de projeto; vínculos de identidade evitam duplicatas. Projetos/tarefas possuem conversa e rascunhos independentes, armazenamento integral local explicitamente ativado por projeto, sem enviar histórico bruto ao modelo. Ditado local só mediante clique, sem envio automático.
- Se o host original, a entrada, o lançador ou outro arquivo a substituir divergir do manifesto quando houver futura homologação, parar e reconciliar a nova revisão. Não copiar cegamente os demais arquivos do fixture.

## Conteúdo
- `ccs-chat-r4`: overlay e dependências R4 exatas necessárias aos pins/testes; **somente os módulos indicados no manifest são candidatos de troca/adição**.
- `v3`: somente três mudanças (ponte, projeção de proatividade, supervisor) e novo watchdog; teste sintético no mesmo diretório.
- `baseline`: preimagens exatas host R4 e supervisor (fixture/regressão, não instalar); `reference`: fontes inalteradas da bolha/monitor para prova de roteamento, não instalar.
- `fixtures/admissao-bim.cjs`: módulo nativo RIP pinado usado somente com perfil sintético. A admissão real do candidato requer contrato e ambiente homologados.
- `tests`: QA R6, R4 original, integração de entrada e janela Tk Win32 real no runner. O CI tem permissão somente leitura; sem deploy/release, sem dispositivos físicos ou contas.

## Evidência cloud
96 verificações R6, 39 R4 exato, 42 watchdog e 35 entrada/pins/projeções; suites compartilham regressões. Duas admissões reais no módulo Node, apenas com arquivos temporários/sintéticos. Sem microfone, modelo ou worker real. O CI Windows tenta mapear a janela Tk, verificar 3 panes/2 projetos nativos e 4 anéis, redimensionar, clicar nos dois compositores, testar persistência e trocar o contexto, e testar a própria trava de instância em subprocesso. A captura, se o runner permitir pixels reais, será artefato de fixture. **Não confundir o runner com o PC do usuário.**

## Próxima etapa
Homologar no mesmo ponto de entrada após revalidar os hashes do PC, confirmar fonte canônica e os resultados da CI. Nenhuma instalação, publicação de release, merge, desligamento/restart, remoção de arquivos ou alteração de atalho foi autorizada por esta entrega técnica. A única entrada de desktop deve continuar a existente `BIM V3`; os itens de painel permanecem acessíveis no tray. Se for necessário algum rollback posterior, usar código canônico/Library (sem pasta backup no PC), sob autorização e fonte exata.
