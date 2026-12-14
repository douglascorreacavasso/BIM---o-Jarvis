# Critérios de validação — Vídeo e animação

> Usado para avaliar saída de Agente-Animação-Blender, Agente-Editor-Vídeo,
> e Agente-Fórmula-Geométrica (modo animação). Avaliação de vídeo é
> estruturalmente mais difícil que imagem estática — sempre amostre
> múltiplos frames (sugerido: início, 25%, 50%, 75%, fim) em vez de avaliar
> só um quadro.

## 1. Fluidez de movimento

**Bom:**
- Transição suave entre frames, sem "saltos" perceptíveis de posição.
- Curva de easing coerente com o tipo de movimento pedido (ease-in/out pra
  movimento orgânico, linear só quando intencionalmente mecânico).
- Velocidade de rotação/translação constante quando pedido "uniforme", ou
  variando suavemente quando pedido "acelerando/desacelerando".

**Precisa ajustar:**
- Salto abrupto de posição entre frames consecutivos (keyframe mal
  espaçado).
- Movimento linear robótico quando o pedido era algo "natural" ou
  "contemplativo".
- Velocidade inconsistente sem motivo (acelera e desacelera sem ser esse o
  efeito pedido).

## 2. Timing

**Bom:**
- Duração de cada movimento/corte proporcional ao que foi pedido (ex.
  "lento e contemplativo" realmente lento, não rápido com nome
  contemplativo).
- Pausa/permanência em momentos que merecem destaque (ex. ponto de maior
  brilho do reflexo numa rotação de produto).

**Precisa ajustar:**
- Tudo na mesma velocidade sem variação, mesmo quando o pedido sugeria
  ênfase em algum momento específico.
- Duração total muito diferente do pedido (pediu 10 segundos, saiu 3 ou
  30).

## 3. Consistência entre frames

**Bom:**
- Material/cor do objeto consistente em todos os frames amostrados (sem
  "flicker" de cor ou brilho entre frames).
- Iluminação da cena estável (a menos que variação de luz seja o efeito
  pedido).

**Precisa ajustar:**
- Flicker perceptível (brilho ou cor mudando de frame pra frame sem
  motivo).
- Objeto "pulando" de posição entre frames próximos (sinal de keyframe
  conflitante ou física instável).

## 4. Câmera (quando há movimento de câmera)

**Bom:**
- Órbita/rotação de câmera mantém o objeto principal sempre dentro do
  quadro, sem cortar acidentalmente.
- Profundidade de campo (se usada) acompanha o foco pretendido ao longo do
  movimento.

**Precisa ajustar:**
- Câmera perde o objeto de vista em algum trecho da animação.
- Mudança abrupta de ângulo sem ser um corte intencional.

## Como amostrar frames pra avaliação

```
1. Pegue o frame inicial, 25%, 50%, 75% e final da animação/vídeo.
2. Avalie cada um pelos critérios de imagem estática (imagem_estatica.md)
   primeiro — qualidade de cada frame individualmente importa tanto quanto
   o movimento entre eles.
3. Depois avalie a TRANSIÇÃO entre os frames amostrados — é aqui que
   fluidez, timing e consistência entram.
4. Se notar algo suspeito entre dois frames amostrados (ex. mudança grande
   de posição), amostre um frame intermediário extra pra confirmar se é
   salto real ou só o movimento esperado sendo rápido demais pra amostragem
   grossa.
```

## Como pontuar (0-10)

| Faixa | Significado |
| --- | --- |
| 9-10 | Movimento e timing coerentes com o pedido, qualidade de frame individual também alta |
| 7-8 | Movimento bom, mas timing ou um frame específico precisa de ajuste |
| 5-6 | Conceito de movimento correto, mas fluidez ou consistência comprometida em mais de um ponto |
| 3-4 | Movimento quebrado ou completamente diferente do pedido |
| 0-2 | Render falhou, ou vídeo não corresponde ao pedido de forma básica |

Sempre cite o **frame ou intervalo de tempo aproximado** onde o problema
ocorre (ex. "entre o segundo 3 e 4 da animação"), não uma crítica vaga sobre
o vídeo como um todo — isso é o que permite o agente gerador corrigir o
keyframe específico em vez de refazer tudo.
