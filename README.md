# BIM — o Jarvis

Base inicial local, criada porque o repositório continha somente .gitignore e .gitattributes. Não representa a recuperação de uma edição desktop anterior.

## Executar
1. Instale e inicie o Ollama local (porta 11434).
2. Instale o modelo de sua preferência pelo Ollama. O BIM lista todos os modelos instalados, sem uma lista fixa.
3. Com Python 3.10+ execute `python server.py` e abra http://127.0.0.1:8765.
4. Escolha o modelo, escreva o pedido e envie. É possível selecionar outro modelo para o próximo pedido mesmo durante uma consulta.

O fluxo é emitido pelo servidor: pedido → plano operacional (validação do modelo) → execução da consulta → resposta. Erros encerram o fluxo na etapa real; não há execução automática de comandos nem acesso a arquivos locais pelo modelo. A síntese de voz é opcional e usa o navegador; as esferas pulsam durante a fala efetiva.

Testes unitários com Ollama simulado: `python -m unittest -v`. A integração real depende de uma instalação local do Ollama e do modelo. Não há executável compilado nesta versão.

## Revisão do cockpit e fluxo
- O plano exibido é operacional (validar o modelo e consultar o Ollama), não uma simulação de planejamento autônomo.
- O servidor identifica o modelo em cada evento. A interface rejeita etapas repetidas, fora de ordem ou com modelo divergente e marca etapas não executadas após falhas.
- A seleção é persistida no navegador, quando permitido. A atualização da lista não sobrescreve o resultado do pedido. A troca não interrompe nem modifica uma geração já iniciada.
- Variantes sem censura são aceitas como qualquer modelo instalado. A indicação visual por nome é apenas informativa, não certifica o comportamento do modelo. Nenhum download automático é feito.
- O painel responsivo usa recursos locais; as esferas pulsam apenas durante a fala, inclusive retomada após pausa, respeitando a preferência por movimento reduzido.

## Revisão: controle e concorrência
- Cancelar visualização encerra a requisição no navegador; não garante cancelar a geração no Ollama. Enquanto a consulta anterior permanecer no servidor, outra recebe HTTP 429 para evitar concorrência e consumo duplicado de memória.
- A resposta pode ser copiada; a voz continua independente do fluxo.
- Teste HTTP local com Ollama simulado: `python -m unittest -v`. Teste da transição usada na interface: `node test_ui.mjs`.

## Disponibilidade do motor
A interface consulta `/api/status` para indicar quando uma geração anterior ainda ocupa o servidor e reabilita o envio automaticamente após a liberação. O endpoint é apenas local e não consulta o modelo. A conexão HTTP com Ollama ignora proxies de ambiente. A verificação automatizada executa testes Python e JavaScript em Linux e Windows no GitHub Actions.

## Métricas reais da consulta
- Tempo acumulado de cada etapa medido pelo relógio monotônico do servidor. A resposta exibe tempo total, carregamento, tokens e tokens/s quando o Ollama retorna esses dados; valores ausentes não são inventados.
- O estado de disponibilidade é atualizado também quando o servidor está livre. Falhas na consulta de status bloqueiam temporariamente o envio e provocam nova verificação automática; o bloqueio HTTP 429 continua protegendo contra concorrência.
- As métricas ficam na interface local e não são enviadas a serviços externos. O estado de disponibilidade não mede consultas feitas fora do BIM.
