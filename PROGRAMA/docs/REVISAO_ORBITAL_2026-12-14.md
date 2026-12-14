# Revisão da conversa orbital

- Contexto anterior capturado antes de inserir o pedido atual: o Maestro já acrescenta esse pedido, então o cliente não deve enviá-lo duas vezes.
- Indicador de fala inicia no evento `playing`, limpa o áudio e a amplitude ao finalizar e só marca mensagem como falada quando a reprodução termina.
- Trocas de conversa ficam bloqueadas durante a consulta ou áudio, para não misturar respostas com outra conversa. O tour mantém exclusão durante a fala; modelo e configurações continuam acessíveis. Configuração disponível em telas estreitas.
- Teste: `node PROGRAMA/testes/teste_contexto_orbital.mjs`. Cinco verificações de contexto e uma sequência de fluxo e análise sintática executadas nesta revisão; áudio e interface WebView2 ainda precisam de teste real.
