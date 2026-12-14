# Estado — 06/12/2026

## Funciona

- nova tela é o padrão do iniciador;
- conversa textual ligada à ponte real;
- voz do BIM ligada à esfera;
- orbe WebGL exata do HTML fornecido pelo Douglas: os shaders original e de fragmento foram incorporados sem alterações;
- vidro, fumaça, núcleo, quatro gêiseres/veios e modo de quatro tentáculos são os da orbe do Douglas;
- estados diferentes de repouso, escuta, pensamento e fala;
- fallback Canvas 2D;
- menu recolhível, pesquisa local, texto maior e nova conversa;
- layout responsivo sem rolagem horizontal;
- árvore real projeto → conversas, mais a raiz `Sem projeto`;
- painel Contexto com ocupação, histórico, modelo e camadas persistentes;
- painel Threads alimentado pelo estado real do Gerente/Executor, separado em andamento, aguardando e concluídas;
- nova rota `GET /api/gerente/estado`, com resposta segura para a interface;
- energia da esfera sincronizada com a amplitude real do áudio da voz por Web Audio API, mantendo pulsos temporizados apenas como fallback;
- esfera ampliada e visualmente ativa em repouso, preservando shader e paleta originais;
- memória em camadas: histórico integral, estado de retomada, páginas persistentes por projeto e recuperação relevante;
- executor configurado para persistir até validar, sem teto numérico por padrão;
- cache versionado dos recursos visuais para impedir que o navegador reapresente CSS ou JavaScript antigo;
- telas antigas preservadas.

## Validação

- JavaScript passou em `node --check`;
- iniciador passou em `py_compile`;
- inspeção visual realizada no navegador em 1280×720;
- inspeção responsiva realizada em 375×812 e 812×375;
- modo paisagem compacto confirmado, painel lateral oculto, compositor e orbe dentro do viewport;
- modo retrato confirmado sem rolagem horizontal e com menu recolhido ao abrir;
- igualdade dos dois shaders comprovada por comparação (`VERTEX_EXATO=True`, `FRAGMENT_EXATO=True`);
- API real da árvore: 21 projetos, 175 conversas e raiz `Sem projeto`;
- API real do Gerente validada durante execução: tarefa ativa, fila, bloqueios e decisões do Douglas retornados corretamente;
- regressão de conversas: 15/15;
- memória em camadas: 6/6;
- persistência sem teto e teto explícito: 2/2;
- verificador de design executado.

## Próxima rodada

- Douglas escolher entre as variações de organização dos painéis;
- teste manual final da voz e do microfone no iniciador nativo.
- ligar pesquisa autônoma, geração de estratégias, permissões persistentes e instalação auditada de skills ao ciclo principal;
- implementar compactação semântica por ocupação real de tokens.

## 06/12/2026 tarde (Claude, thread do BIM): esfera Prisma, tour e caixa do Claude

- **Esfera trocada** pelo shader da `esfera-ia-prism.html` (Gemini, a "versão final" do doug), sem alteração; ajustes exportados no próprio arquivo (INITIAL_ORB_CONFIG). A tela do GPT usava o shader do "(1)", não o da prism. Backup da versão anterior em `_backup_antes_esfera_prism_06dez`.
- Relógio do shader em onda triangular de 20 s (o giro de vórtice cresce com o tempo e viraria espiral fechada em minutos).
- A esfera não some mais depois da 1ª mensagem: fica menor e fixa no topo (`.com-mensagens` no CSS). Canvas 150% do palco.
- `orbital_tour.js` (14 balões, motor comum `../js/tour.js`): F1 ou escrever/dizer "tour"; `tour_ativo` e comando `r.tour` ligados na ponte; Enter e setas do tour ignoram campos de texto (correção no motor comum).
- `window.BIMVivo.falar`, lembretes da agenda, resposta da caixa do Claude (`/api/claude/respostas`) e resumo do gerente falados sozinhos, só com a conversa parada.
- Caixa do Claude: `bat/bim_claude.py` ("avisa/pergunta pro Claude", "o que o Claude respondeu?"; pasta `workspace\claude_caixa`).
- Testes: `testes/teste_orbital_playwright.py` 17/17; `testes/teste_claude_caixa.py` 27/27; regressão agenda, agente, fila, bancada 3.000 ciclos 0 falhas.
- Falta: ver na placa real; microfone contínuo (Whisper local, hoje só tela 488); resposta imediata do Claude por `claude -p` (precisa do OK do doug).

## 07/12/2026 — TELA ÚNICA (ordem do doug)
- Esta é a ÚNICA tela do BIM. bim.html, bim_hud.html, welcome.html, tela488\, tela_circulo\, css\ e os scripts só delas saíram do programa: E:\BACKUPS_CLAUDE\BIM_telas_antigas_07dez (com os _backup_* que estavam na pasta). BIM_abrir.bat, BIM_server.ps1 e bim_janela.py abrem esta tela.
- O BIM sabe da própria tela (bat\bim_saber.py: "o que tem na sua tela?", "para que serve a bolinha?", "qual a cor da sua esfera agora?") e muda a tela (bat\bim_tela.py, ajustes em conversa_orbital\ajustes_doug.json): esfera maior/menor/esconde/tema/brilho/velocidade, fundo, letras, partes da tela; "desfaz" e "volta a tela como era".
- Pesquisa na internet (Wikipédia + DuckDuckGo, só leitura, resposta com a fonte), pesquisa nos dados do doug (memória do BIM, caderno, caixa do Claude, conversas do Claude, memórias do projeto), contas exatas, "o que você sabe fazer?".
- Aba CONSELHO (agentes, aprovado no item 6 da avaliação), menu Conversa/Projetos/Artefatos/Ferramentas, anexar arquivo de texto e filtros das threads funcionam. Mensagem escrita durante um aviso não se perde mais.
- Teste: testes\teste_tela_unica_real.py (navegador + ponte + gemma4 reais), prints em testes\prints_tela_unica\.
