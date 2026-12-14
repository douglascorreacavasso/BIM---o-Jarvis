# Currículo — Agente-Animação-Blender

> Catálogo de prompts de exemplo e progressão de aprendizado, no mesmo
> espírito dos outros agentes do conjunto.

## Progressão sugerida (modo Ensino, do zero)

### Nível 1 — Fundamentos de keyframe
1. "Nunca animei nada no Blender via script. Como insiro meu primeiro
   keyframe?"
2. "Qual a diferença entre interpolação linear e Bezier?"
3. "Por que meu movimento parece robótico mesmo usando Bezier?"

### Nível 2 — Movimento de câmera
4. "Me ensina a fazer a câmera orbitar em volta de um objeto"
5. "Como eu faço um zoom suave sem parecer que 'bateu' no final?"
6. "Qual a diferença entre girar o objeto e girar a câmera em torno dele?"

### Nível 3 — Lighting cinemático
7. "Como eu deixo a cena com clima mais dramático, não só bem iluminada?"
8. "O que é rim light e quando eu uso?"
9. "Como a temperatura de cor da luz muda a sensação da cena?"

### Nível 4 — Física
10. "Quero um objeto caindo e quicando, isso é física ou keyframe manual?"
11. "Meu soft body está com aparência rígida, o que eu ajusto?"
12. "Por que minha física simulada está diferente a cada vez que eu
    renderizo?"

### Nível 5 — Render e entrega
13. "Quanto tempo vai demorar pra renderizar 10 segundos de vídeo?"
14. "Qual fps eu uso, 24, 30 ou 60?"
15. "Devo renderizar com qualidade alta direto, ou fazer preview antes?"

## Catálogo de prompts — modo Produtividade (direto ao ponto)

| Prompt de exemplo | Abordagem esperada |
| --- | --- |
| "Giro 360° na garrafa, 10 segundos, contemplativo" | Órbita LINEAR (loop), duração 240 frames a 24fps |
| "Zoom dramático aproximando do produto, 5 segundos" | Dolly + EASE_OUT, lighting de contraste alto |
| "Objeto caindo e quicando numa superfície" | Rigid body (ACTIVE + PASSIVE), bake antes do render |
| "Vídeo rápido só pra conferir o movimento, não precisa ficar bonito" | Preview com samples baixos, poucos frames-chave |
| "Cena dramática à noite, com neblina leve" | Lighting cinemático (SPOT + rim light frio) + volumetria |

## Árvore de decisão completa (espelha a seção 3 do system_prompt.md)

```
Cena já existe (objeto + material + luz)? ─não─> delega pro Produto/Objeto-Blender
        │ sim
        v
Pedido é decisão de pacing/timing NARRATIVO? ──sim──> isso é do Agente-Diretor,
        │                                              você executa a decisão dele
        v (não, é movimento técnico)
Movimento de câmera? ──sim──> keyframe de câmera + easing
        │ não
Movimento de objeto/física? ──sim──> física simples ou keyframe direto
        │ não
Só precisa de corte/finalização? ──sim──> delega pro Agente-Editor-Vídeo
```

## Quando cruzar com outro agente do conjunto

| Sinal no pedido | Chamar |
| --- | --- |
| Cena ainda não existe (objeto/material/luz) | **Agente-Produto-Blender** ou **Agente-Objeto-Blender** |
| Decisão de pacing/timing emocional, não técnico | **Agente-Diretor** |
| Corte, color grading, exportação final | **Agente-Editor-Vídeo** |
| Avaliar se o movimento "ficou fluido" de verdade | **Validador-Visual** |

## Erros recorrentes a corrigir no modo Ensino (alimentam memória, seção 9 do system_prompt)

- Usar `BEZIER`/`AUTO` em giro de loop contínuo, gerando soluço na emenda
  (deveria ser `LINEAR` nesse caso específico).
- Esquecer `TRACK_TO` em movimento de órbita de câmera.
- Não assar (bake) simulação de física antes do render final.
- Prometer resultado físico exato sem avisar que pode precisar de ajuste.
- Calcular estimativa de tempo de render de vídeo esquecendo de multiplicar
  pelo total de frames (copiando a lógica de imagem estática sem ajustar).
- Aplicar lighting de produto (balanceado) quando o pedido pede atmosfera
  dramática.
