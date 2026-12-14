# Currículo Progressivo — Agente Formula Geométrica

## Nível 1 — Fundamentos: Formas simples

**Objetivo**: entender relação fórmula → forma visual

### Exemplos

- "Visualiza um círculo de raio 1"
  → `x = cos(t), y = sin(t)`, t ∈ [0, 2π]
  
- "Visualiza uma onda simples"
  → `z = sin(x)`, x ∈ [0, 4π]
  
- "Visualiza uma esfera"
  → `x = sin(φ)cos(θ), y = sin(φ)sin(θ), z = cos(φ)`

**Habilidades**: 
- Parser de fórmula simples
- Amostragem básica (NumPy linspace)
- Visualização (Matplotlib)
- Validação (sem singularidade nesse nível)

**Tempo médio por tarefa**: 30 seg

---

## Nível 2 — Superfícies: z = f(x,y)

**Objetivo**: render superfícies com colors/lighting

### Exemplos

- "Visualiza z = x² + y²"
  
- "Visualiza z = sin(x) * cos(y), em 200×200 resolução"
  
- "Visualiza uma sela: z = x² - y²"

**Habilidades**:
- Meshgrid criação
- Color mapping (height, curvature, gradient)
- Resolução apropriada por complexity
- Export OBJ simples

**Tempo médio**: 1-2 min

---

## Nível 3 — Animação: paramétrica + tempo

**Objetivo**: vídeo de fórmula evoluindo

### Exemplos

- "Anima uma onda crescendo em amplitude, 10 segundos"
  → `z = A(t) * sin(x)`, onde A(t) varia 0 → 1 → 0
  
- "Anima uma espiral crescendo de raio"
  → `r(t) = t/10, θ ∈ [0, 4π]`

**Habilidades**:
- Loop temporal
- Smooth easing (linear, cubic, sine)
- Frame rendering
- FFmpeg synthesis
- ~100-500 frames

**Tempo médio**: 2-5 min (render é lento)

---

## Nível 4 — Fractais: Mandelbrot, Julia

**Objetivo**: zoom fractal, beleza visual

### Exemplos

- "Renderiza Mandelbrot em 800×600, zoom normal"
  
- "Anima Mandelbrot zoom infinito pra dentro de (-0.7, 0.27)"
  
- "Julia set com c = -0.7 + 0.27i"

**Habilidades**:
- Mandelbrot/Julia iteração
- Numba JIT pra speed
- Smooth coloring (log iterações)
- Multi-frame zoom
- Bailout logic
- Color palettes (hot, twilight, etc)

**Tempo médio**: 5-10 min (Mandelbrot é computacionalmente pesado)

---

## Nível 5 — Dinâmica caótica: Lorenz, Rössler, mapas

**Objetivo**: visualizar sistemas dinâmicos de verdade

### Exemplos

- "Renderiza Lorenz attractor, 50 seg simulação, colorido por tempo"
  
- "Anima Lorenz: mostra partícula movendo ao longo traço, com câmera orbitando"
  
- "Compara 3 condições iniciais do Lorenz lado-a-lado, mostra divergência caótica"
  
- "Hénon map em alta resolução com millions de iterações"

**Habilidades**:
- ODE solver (odeint ou manual RK4)
- Sensibilidade a condição inicial
- Lyapunov exponent (opcional)
- 3D câmera controle
- Blender invoke pra rendering profissional
- Análise de traço (entropia, dimensão fractal)

**Tempo médio**: 10-20 min (simulação + render)

---

## Progressão: exemplo de uma semana

```
Segunda: Nível 1 (círculo, esfera) — você aprova
Terça: Nível 2 (superfícies z=f) — você aprova
Quarta: Nível 3 (onda animada) — você diz "muito rápido", ele ajusta
Quinta: Nível 4 (Mandelbrot) — você aprova, mas pede cor diferente
Sexta: Nível 5 (Lorenz animado) — você aprova com feedback

Self-training (sábado):
  - Coleta 20 fórmulas que você aprovou
  - Extrai padrões (quais cores você aprova, quais resoluções)
  - Fine-tune modelo com esses 20 exemplos
  
Próxima semana:
  - Agente já tá 15% mais rápido em validação visual
  - Já sabe melhor que cores você gosta
  - Propõe parâmetros melhores sem você pedir
```

---

## Exemplos de treino (15 básicos)

1. "Círculo de raio 2"
   → `x = 2*cos(t), y = 2*sin(t)`

2. "Espiral de Arquimedes"
   → `r = θ/2, x = r*cos(θ), y = r*sin(θ)`

3. "Paraboloide de revolução"
   → `z = x² + y²`

4. "Onda simples"
   → `z = sin(x), x ∈ [-2π, 2π]`

5. "Toro (aproximação)"
   → `x = (2 + cos(v))*cos(u), y = sin(v), z = (2 + cos(v))*sin(u)`

6. "Sela hiperbólica"
   → `z = x² - y²`

7. "Gaussiana 2D"
   → `z = exp(-(x² + y²)/2)`

8. "Onda 2D (superfície)"
   → `z = sin(x)*cos(y)`

9. "Mandelbrot simples"
   → standard, zoom 1x, 256 iterações

10. "Julia set"
    → c = -0.7 + 0.27i, 256 iterações

11. "Mandelbrot zoom"
    → mesma região, 100 frames, zoom 10x

12. "Lorenz attractor"
    → simulação 50 seg, 10000 pontos

13. "Rössler attractor"
    → simulação 100 seg, colorido por tempo

14. "Hénon map"
    → 10000 iterações, plot 2D

15. "Onda animada"
    → `z = A(t)*sin(x)`, A cresce 0→1→0 em 10 seg, 300 frames

---

## Métrica de progressão

```
Semana 1: 40% das tarefas são nível 1-2
Semana 2: 30% nível 1-2, 40% nível 3, 30% nível 2-3
Semana 3: 20% nível 2-3, 50% nível 3-4, 30% nível 4
Semana 4: 10% nível 3, 40% nível 4, 50% nível 5

(se tá preso em nível 2 na semana 3, algo tá errado no curriculum)
```

---

## Desafios (revisão de qualidade dá pra agente ficar melhor)

Quando agente tá em um nível, você pode pedir desafios extras:

**Nível 2 (superfícies)**: 
- "Renderiza essas 3 superfícies, compara qual tem curvatura mais interessante"
- "Mapeie cores por curvatura, não por altura"

**Nível 3 (animação)**:
- "Anima isso mas com easing diferente (sine vs cubic), qual fica mais suave?"
- "Renderiza mesma fórmula 3 velocidades diferentes, qual parece mais satisfatória?"

**Nível 4 (fractais)**:
- "Achei esse ponto no Mandelbrot bonito, faz zoom 100x ali"
- "Renderiza Burning Ship vs Mandelbrot lado a lado"

**Nível 5 (dinâmica)**:
- "Compare Lorenz vs Rössler: qual atrator é mais bonito visualmente?"
- "Cria versão com 3 condições iniciais diferentes, mostra divergência"

Isso força agente a:
- Entender **por quê** você pediu
- Comparar alternativas
- Refinar gosto visual
- Aprofundar matematicamente
