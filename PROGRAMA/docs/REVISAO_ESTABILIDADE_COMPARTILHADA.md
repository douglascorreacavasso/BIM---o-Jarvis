# Estabilidade local compartilhada com Arquiteto Infinity

Maestro e adaptador de conversa Ollama usam a mesma trava de geração por usuário que o Infinity. A espera de fila é limitada a 30 s, dentro do prazo de resposta. Retenção solicitada: 2 minutos, em lugar de 30 minutos no Maestro. Não mede VRAM, não bloqueia OCR, voz, embeddings, clientes externos ou toda a infraestrutura BIM. Se a chamada expirar, o servidor ainda pode estar gerando; não tenta outro modelo local imediatamente nesse turno.

Quando uma falha confirmada do modelo local (HTTP 400/404/500, envelope inválido, truncamento ou ausência de fala após recuperação) ocorre, o Maestro pode tentar até dois modelos de texto alternativos conhecidos e instalados, preferindo gemma3:4b e llama3.1:8b. A rota continua local, o prazo é compartilhado, a configuração original não muda, o resultado registra os modelos efetivamente tentados. Os agentes de voz e a interface orbital existentes são preservados. Não há avaliação de qualidade real dos modelos alternativos neste incremento.

Testes: PROGRAMA/test_maestro_robustez.py e PROGRAMA/test_ollama_guard.py, além da suíte existente. Modelos simulados, concorrência testada por subprocesso real. Validação de GPU, áudio e instalação desktop no computador do usuário continua pendente.
