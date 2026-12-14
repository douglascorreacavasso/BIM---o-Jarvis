# Revisão da seleção de modelos

A interface orbital lista modelos instalados e testa o nome selecionado. O maestro usa a preferência salva em modo normal, preservando o modo profundo e a variável de teste BIM_MODELO. O rótulo da resposta usa o modelo informado pelo motor. A seleção de um modelo local inexistente é recusada. O teste de provedor externo utiliza a configuração de chave já salva; não envia o campo de chave em edição.

Regressão: `python PROGRAMA/testes/teste_selecao_modelo.py` (simulado). A sintaxe JS foi analisada; a execução Python e a homologação com GPU/WebView2 permanecem pendentes nesta revisão.
