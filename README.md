# BIM — o Jarvis

Base inicial local, criada porque o repositório continha somente .gitignore e .gitattributes. Não representa a recuperação de uma edição desktop anterior.

## Executar
1. Instale e inicie o Ollama local (porta 11434).
2. Instale o modelo de sua preferência pelo Ollama. O BIM lista todos os modelos instalados, sem uma lista fixa.
3. Com Python 3.10+ execute `python server.py` e abra http://127.0.0.1:8765.
4. Escolha o modelo, escreva o pedido e envie. É possível selecionar outro modelo para o próximo pedido mesmo durante uma consulta.

O fluxo é emitido pelo servidor: pedido → plano operacional (validação do modelo) → execução da consulta → resposta. Erros encerram o fluxo na etapa real; não há execução automática de comandos nem acesso a arquivos locais pelo modelo. A síntese de voz é opcional e usa o navegador; as esferas pulsam durante a fala efetiva.

Testes unitários com Ollama simulado: `python -m unittest -v`. A integração real depende de uma instalação local do Ollama e do modelo. Não há executável compilado nesta versão.
