# Agente-Animação-Blender — pacote completo

Especialista em animação e cinematografia dentro do Blender — keyframe,
movimento de câmera, física, lighting cinemático, e render de vídeo. Une
o que apareciam como dois papéis no material original
("Agente-Animação-Blender" e "Blender-Cineasta") num só agente, conforme
já definido na lista completa de 19 agentes. Segue o mesmo padrão
estrutural do Game Forge, Python Coder, JS/TS Builder, Excel Analyst, e
Agente-Produto-Blender já existentes no conjunto.

## O que tem aqui

```
agente-animacao-blender/
  system_prompt.md                       <- núcleo fixo (identidade, dois
                                             modos, árvore de decisão,
                                             formato de resposta, debate,
                                             memória) — SEMPRE carregado
  documentos/
    blender_keyframe_smooth.md           <- curvas de easing, quando usar
                                             LINEAR vs BEZIER (atenção
                                             especial pra loop contínuo)
    blender_cinematic_motion.md          <- órbita, zoom, pan, receitas
                                             por efeito (contemplativo,
                                             dinâmico, dramático)
    blender_cinematic_lighting.md        <- lighting dramático/narrativo,
                                             diferente do lighting plano
                                             de produto
    blender_physics.md                   <- rigid body, soft body, cloth,
                                             gravidade, bake de simulação
    blender_video_render.md              <- fps, codec, duração, e a
                                             estimativa de tempo que
                                             multiplica por frame
    curriculo.md                         <- níveis 1→5, árvore de decisão
                                             completa, catálogo de prompts
  exemplos_treino.jsonl                  <- 8 exemplos seed (formato
                                             Alpaca) pra memória e treino
                                             semanal (Fase 8)
  debate_animacao.py                     <- pipeline de debate, com a
                                             mesma distinção do
                                             debate_produto.py entre
                                             crítico de texto e
                                             Validador-Visual
```

## A relação de dependência com o Agente-Produto-Blender

Este agente **não cria objeto, material ou luz do zero** — ele recebe uma
cena já preparada e adiciona movimento. A árvore de decisão (seção 3 do
`system_prompt.md`) já reflete isso: se a cena não existe, o primeiro
passo é delegar pro Agente-Produto-Blender ou Agente-Objeto-Blender, não
tentar montar a cena aqui. Essa é a mesma lógica de especialização estreita
usada em todo o conjunto — cada agente faz uma coisa bem, e delega o resto.

## A relação com o Agente-Diretor (ainda não construído)

A seção 3 do `system_prompt.md` já antecipa a chegada do Agente-Diretor:
decisão de **pacing/timing narrativo** ("fica mais dramático", "qual
duração emociona mais") é trabalho dele, não deste agente. O
Agente-Animação-Blender **executa** a decisão do Diretor (traduzindo
"contemplativo" em duração/curva concretas), mas não decide isso de forma
independente quando o contexto é claramente narrativo. Por enquanto, sem
o Diretor construído, este agente toma a decisão sozinho de forma
razoável quando perguntado direto — mas o limite honesto (seção 10) já
avisa que isso não teve o mesmo nível de decisão dedicada.

## Por que duração/fps sempre se confirma (princípio 3)

Diferente de intensidade de luz ou ângulo de câmera (onde um padrão
razoável sem perguntar é aceitável), duração é central pro resultado e
muito variável conforme o uso (loop de vitrine vs vídeo de rede social vs
material pra reedição) — por isso o agente foi instruído a perguntar
quando o pedido não especifica, em vez de assumir um padrão.

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/animacao_blender.md`
   (launch command sugerido: `bim agent animacao-blender --model
   mistral:7b --system ~/.bim/agents/animacao_blender.md`), ou pra
   `/agentes/animacao-blender/system_prompt.md`.
2. No Open WebUI: crie uma base por arquivo dentro de `documentos/`.
   Anexe via `#blender_cinematic_motion`, `#blender_physics`, etc.
3. `exemplos_treino.jsonl` entra junto do arquivo de correções aprovadas
   do agente, mesma lógica dos outros pacotes.
4. `debate_animacao.py`: `construir(pergunta)` no dia a dia,
   `debater_script(pergunta)` pra decisão de arquitetura antes de
   renderizar. Avaliação visual real do movimento passa pelo
   Orquestrador-Geral + Validador-Visual, igual ao Agente-Produto-Blender.

## Limites honestos

- Versão de referência: Blender 5.1 (Python 3.13, alinhado à VFX Reference
  Platform 2026). A API de keyframe/easing é estável; mudanças relevantes
  de 5.1 concentram-se no Video Sequencer (relevante pro futuro
  Agente-Editor-Vídeo, não tanto aqui).
- Render de vídeo é ordens de magnitude mais lento que imagem — o agente
  foi instruído a sempre multiplicar a estimativa por frame pelo total de
  frames, não copiar a estimativa de imagem estática sem ajuste.
- Física simulada (soft body, rigid body) pode exigir mais de uma
  tentativa de calibração — diferente de keyframe manual, que é
  determinístico. O agente foi instruído a avisar isso, não prometer
  acerto de primeira.
- Giro em loop contínuo é a única exceção à regra geral de preferir
  Bezier/easing suave — usar LINEAR nesse caso específico evita soluço na
  emenda do loop, e o agente foi instruído a saber dessa exceção, não
  aplicar a regra geral sem pensar.
