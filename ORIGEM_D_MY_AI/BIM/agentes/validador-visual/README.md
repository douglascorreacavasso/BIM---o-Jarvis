# Validador-Visual — pacote completo

Componente de visão do conjunto BIM v2 / ARCH-NEURAL. Diferente dos agentes
geradores (Python Coder, Game Forge, Agente-Produto-Blender etc.), este
**não é um especialista de domínio com `documentos/` por área** — é um
componente de **avaliação**, então a estrutura é deliberadamente mais magra.

## O que tem aqui

```
validador-visual/
  system_prompt_vision.md       <- núcleo fixo do papel de crítico visual
                                    (identidade, princípios, formato de
                                    resposta, limites honestos)
  criterios/
    imagem_estatica.md          <- checklist: iluminação, material,
                                    composição, sombra, foco
    video_e_animacao.md         <- checklist: fluidez, timing, consistência
                                    entre frames, amostragem de frames
  scoring_model.py               <- integração CLIP + aesthetic predictor
                                    (LAION) pro score numérico 0-10
```

Não tem `exemplos_treino.jsonl` nem `debate_*.py` separados neste pacote —
e isso é intencional, não uma omissão:

- O papel de **Crítico no modo Debate já está descrito inteiro** nas seções
  2-4 do `system_prompt_vision.md`. O Validador-Visual é chamado
  diretamente pelos `debate_*.py` dos agentes geradores (Agente-Produto-
  Blender, Agente-Animação-Blender etc.) como o lado "Crítico" — ele não
  precisa de um pipeline de debate próprio porque não tem um "Construtor"
  correspondente a debater consigo mesmo.
- Exemplos de treino pra calibrar a crítica textual entram naturalmente
  pelo mesmo arquivo de correções aprovadas (seção 6 do system prompt) que
  todo agente do conjunto já usa — não duplicamos isso aqui.

## Por que duas bases de critério (imagem vs vídeo) em vez de uma

Avaliar movimento exige amostragem de múltiplos frames e critérios
adicionais (fluidez, timing, consistência) que não existem numa imagem
única. Separar evita que o modelo de visão local misture os dois
checklists numa avaliação só — o `system_prompt_vision.md` (seção 3) já
instrui carregar o critério certo conforme o tipo de mídia recebida.

## Modelo de visão recomendado (atualizado pra 2026)

O material original que originou este agente mencionava LLaVA/Qwen2-VL. Em
2026 o cenário de modelo de visão local mudou: **Qwen2.5-VL 7B ou Qwen3-VL
8B são as recomendações atuais no Ollama**, superando LLaVA em qualidade na
mesma faixa de tamanho — LLaVA ainda funciona e é mais documentado, mas
hoje é mais indicado pra experimento rápido em CPU do que para uso
principal. Ajuste o `launch command` no topo do `system_prompt_vision.md`
conforme o que estiver instalado no seu setup:

```bash
ollama pull qwen2.5vl:7b
# ou, se já tiver Ollama 0.7+:
ollama pull qwen3-vl:8b
```

## Scoring numérico — o que `scoring_model.py` faz de verdade

Usa a abordagem padrão de aesthetic scoring (CLIP ViT-L/14 + um regressor
linear treinado no dataset AVA, do repositório LAION-AI/aesthetic-predictor)
— a mesma técnica usada em pipelines de avaliação de geração de imagem em
produção. O peso do regressor é baixado automaticamente na primeira
execução.

```bash
pip install torch torchvision open-clip-torch pillow --break-system-packages
python scoring_model.py
```

**Importante (já no `system_prompt_vision.md`, seção 7, mas repetindo aqui
porque é o ponto mais fácil de usar errado):** este score serve pra comparar
a v1, v2, v3 da MESMA cena — não é uma régua absoluta entre cenas
diferentes. Use `comparar_iteracoes()` no script pra acompanhar evolução ao
longo das rodadas de ajuste do Orquestrador-Geral.

## Como instalar no seu setup

1. Copie `system_prompt_vision.md` pra `~/.bim/agents/validador_visual.md`.
2. Copie a pasta `criterios/` pro mesmo diretório, ou pra
   `/agentes/validador-visual/criterios/` se for seguir a estrutura do guia
   JARVIS Local v2.
3. Rode `scoring_model.py` uma vez isolado pra confirmar que o ambiente
   tem as dependências e o download do peso do predictor funcionou, antes
   de integrar no loop do Orquestrador-Geral.
4. No Orquestrador-Geral, cada vez que um agente gerador entregar uma
   imagem/vídeo, chame este componente passando: caminho do arquivo + o
   pedido original do usuário (obrigatório, ver princípio 2 do system
   prompt) + qual `criterios/*.md` carregar conforme o tipo de mídia.

## Nota de arquitetura — sequencial, não paralelo

Conforme já decidido na arquitetura geral do conjunto: **nunca** rodar o
modelo de visão (Qwen2.5-VL/Qwen3-VL) ao mesmo tempo que um agente gerador
pesado na mesma GPU. O Orquestrador-Geral é responsável por descarregar o
modelo do agente gerador (`ollama unload`) antes de carregar o Validador-
Visual, e vice-versa.

## Limites honestos

- Modelo de visão local tem limitação real em ambiguidade visual fina —
  texto pequeno, sombra muito sutil, nuance de cor entre tons próximos. O
  `system_prompt_vision.md` já instrui o componente a expressar essa
  incerteza em vez de fingir precisão que não tem.
- O score CLIP é relativo, não absoluto — repetido aqui porque é o erro de
  uso mais provável.
- Avaliação de vídeo é mais difícil e menos confiável que imagem estática —
  trate o score/crítica de vídeo com mais ceticismo, e prefira amostrar
  mais frames quando a cena for ambígua.
