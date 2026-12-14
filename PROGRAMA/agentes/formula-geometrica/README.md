# Agente Formula Geométrica — Pacote Completo

Seu agente especialista em **visualizar fórmulas matemáticas** como arte.
Transforma equações em imagens/vídeos profissionais, com animação e cores significativas.

Padrão: seguindo o mesmo modelo do **Word Writer** e **Game Forge**, porém especializado em matemática visual.

## O que tem aqui

```
agente-formula-geometrica/
  system_prompt.md                 ← núcleo fixo (identidade, método, protocolo)
  
  documentos/
    formulas_parametricas.md       ← curvas 2D/3D, Lissajous, Nó, Helocoide
    superficies_implicitas.md      ← z=f(x,y), paraboloide, sela, Gaussiana
    fractais.md                     ← Mandelbrot, Julia, Burning Ship, Newton
    atratores_estranhos.md         ← Lorenz, Rössler, Hénon, Tinkerbell
    curriculo_formulas.md           ← trilha nível 1→5, progressão de complexidade
  
  exemplos_treino.jsonl             ← 15 exemplos seed (instruction/output)
  debate_formula.py                 ← pipeline Constructor × Critic (visual validation)
```

## Funcionalidades core

### Nível 1: Formas simples
- Círculo, espiral, curva parametrizada
- Superfícies z=f(x,y): paraboloide, sela, onda
- ~30 segundos por tarefa

### Nível 2: Superfícies complexas
- Cores por height, curvatura, gradiente
- Exportar OBJ pra Blender
- ~1-2 minutos

### Nível 3: Animação temporal
- Fórmula evolui ao longo do tempo
- Easing suave (sine, cubic, linear)
- ~2-5 minutos

### Nível 4: Fractais
- Mandelbrot, Julia, Burning Ship
- Zoom infinito com Numba JIT
- Smooth coloring
- ~5-10 minutos (pesado)

### Nível 5: Dinâmica caótica
- Lorenz, Rössler, Hénon, Tinkerbell
- Simulação de ODE
- Visualização em 3D com cores significativas
- ~10-20 minutos

## Como usar

### Setup (seu PC local)

1. **Copiar system prompt**:
   ```bash
   cp system_prompt.md ~/.bim/agents/formula.md
   ```
   (ou `/agentes/formula/system_prompt.md` se seguir guia JARVIS)

2. **Carregar bases de conhecimento** (Open WebUI):
   - Workspace → Knowledge
   - Upload: `documentos/formulas_parametricas.md`
   - Upload: `documentos/superficies_implicitas.md`
   - Upload: `documentos/fractais.md`
   - Upload: `documentos/atratores_estranhos.md`
   
   Na conversa, referencie: `#parametricas`, `#superficies`, `#fractais`, `#atratores`

3. **Integrar exemplos de treino**:
   ```python
   # No seu self-trainer (sexta-feira):
   with open('exemplos_treino.jsonl') as f:
       exemplos = [json.loads(l) for l in f]
   # Esses entram no dataset de fine-tune
   ```

4. **Ferramentas necessárias** (pip install):
   ```bash
   pip install numpy scipy matplotlib plotly trimesh numba pillow opencv-python
   ```

### Fluxo de uma tarefa

**VOCÊ**: "Visualiza z = sin(x)*cos(y), em alta resolução, cores por curvatura"

**AGENTE**:
1. Valida: `z=sin(x)*cos(y)`, x,y ∈ [-2π, 2π], sem singularidade ✓
2. Plano: "superfície 2D, 300×300 resolução, color map por curvatura Gaussiana"
3. Executa: amostra, calcula curvatura, plota
4. Mostra resultado (imagem PNG ou interativo Plotly)
5. Pergunta: "Confira: cores representam bem a curvatura? Próximo: animar? exportar?"

**VOCÊ**: "Cores estão boas. Mas queria as regiões mais curvas em vermelho quente."
**AGENTE**: "Mudando color map de 'coolwarm' pra 'hot'" (regenera)

---

## Integração com outros agentes

### Agente-Blender-Objeto (refinamento 3D)
Quando você quer renderização profissional:
```python
# Formula-Geométrica gera mesh OBJ
# Invoca Blender-Objeto: "suaviza essa malha, adiciona subdivisão"
# Blender-Cineasta: "renderiza com lighting e câmera"
```

### Agente-Editor-Video (pós-processamento)
Para animações:
```python
# Formula-Geométrica gera frames PNG
# Invoca Editor-Video: "compile em MP4, 60fps, adiciona efeito de fade"
```

### Agente-Validador-Qualidade (feedback visual)
Para validação rigorosa:
```python
# Após render, invoca Qwen2-VL:
# "Analisa se essa visualização representa fielmente a fórmula"
```

---

## Self-training (sexta-feira)

```python
# Agente-Self-Trainer coleta outputs da semana:
# - 30 fórmulas que você aprovou (8/10+)
# - Extrai padrões: quais cores você prefere? qual resolução?
# - Agrupa por tipo: fractais tiveram taxa X% de aprovação
# - Fine-tune QLoRA com esses 30 exemplos

# Próxima semana:
# - Agente já sabe que cores azul-roxo você gosta
# - Já sabe que Mandelbrot precisa 256+ iterações
# - Propõe parâmetros melhores sem você pedir
```

---

## Desafios (revisor de qualidade propõe)

Conforme agente evolui, você pode dar desafios extras:

**Nível 2**:
- "Renderiza essas 3 superfícies, diz qual tem curvatura mais interessante"

**Nível 3**:
- "Anima a mesma fórmula com 3 easing diferentes, qual parece mais suave?"

**Nível 4**:
- "Faz zoom 100x no ponto (-0.7, 0.27) do Mandelbrot"

**Nível 5**:
- "Compara Lorenz com 3 condições iniciais diferentes, mostra divergência"

Isso força agente a:
- Entender **por quê** você pediu
- Comparar alternativas
- Refinar gosto visual

---

## Performance (seu PC)

```
Superfícies simples (z=f):         ~10-30 seg
Animação (100 frames):            ~1-3 min
Mandelbrot (800×600, 256 iter):   ~2-3 min (com Numba)
Lorenz (ODE 50s):                 ~1 min
```

**Dica**: use Numba JIT pra fractais. Sem JIT = 30-50x mais lento.

---

## Arquivos principais pra customizar

- `system_prompt.md` — comportamento, protocolo, limites honestos
- `documentos/curriculo_formulas.md` — ajuste níveis conforme seu progresso
- `exemplos_treino.jsonl` — adicione seus próprios exemplos favoritos
- `debate_formula.py` — modifique critérios de validação

---

## Limitações honestas (não esconda isso)

- **Cálculo pesado**: fractais 4K = 10-20 min. Avise.
- **Caótico**: Lorenz é sensível a condição inicial, pode divergir, explica.
- **Singularidade**: se tem divisão por zero, contorna ou avisa.
- **Suavização**: mesh calculada pode ter artefatos, invoca Blender-Objeto pra suavizar.
- **Tempo real**: seu PC não roda fractal 4K em tempo real, é pré-processado.
- **Export**: O que sai é OBJ/PNG/MP4 — se quiser mais, específique o agente.

---

## Próximos passos (você)

1. ✅ Carregar bases de conhecimento no Open WebUI
2. ✅ Testar com pedido simples ("visualiza um círculo")
3. ✅ Dar feedback toda semana (cores, resolução, próximos passos)
4. ✅ Sexta-feira: deixar self-trainer rodar
5. ✅ Semana seguinte: agente melhora 10-15%

---

## Card no BIM v2 (`src/lib/agents.tsx`)

Se quiser adicionar ao seu dashboard:

```tsx
{
  id: 'formula',
  name: 'Formula Geométrica',
  model: 'qwen2.5-coder:32b',
  category: 'visual',
  color: 'purple',
  systemPromptPreview:
    'Transforma fórmulas matemáticas em visualizações visuais — ' +
    'fractais, atratores, superfícies, curvas. Nível 1→5, ' +
    'do círculo ao Lorenz animado.',
  href: '#formula',
  samples: [
    { label: 'Círculo', prompt: 'Visualiza um círculo de raio 1' },
    { label: 'Mandelbrot', prompt: 'Renderiza Mandelbrot Set, zoom normal' },
    { label: 'Lorenz animado', prompt: 'Lorenz attractor, traço colorido por tempo' },
    { label: 'Onda 2D', prompt: 'z = sin(x)*cos(y), cores por curvatura' },
  ],
}
```

---

## Feedback? Bugs? Melhorias?

Cada vencimento de semana:
- Reporte qual nível tá travado
- Apontar exatamente qual fórmula foi "errada" e por quê
- Sugerir cores/resoluções preferidas

Isso alimenta self-training e faz agente converger pra **seu gosto** + **qualidade**.
