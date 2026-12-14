# Base de conhecimento — Movimento de câmera cinemático

> Receitas de movimento por efeito desejado — diferente de
> `blender_camera_product.md` (do Agente-Produto-Blender), que cobre
> posicionamento estático. Aqui o foco é o movimento ao longo do tempo.

## Órbita (giro de câmera em torno do objeto) — o movimento mais pedido

```python
import bpy
import math

def animar_orbita_camera(camera_obj, raio=3.0, altura=1.5, frame_inicial=1, frame_final=120):
    """Câmera orbitando o objeto (em vez do objeto girar) — efeito visual
    similar ao giro 360° de produto, mas com a vantagem de poder combinar
    com zoom/altura variável ao mesmo tempo."""
    total_frames = frame_final - frame_inicial

    for i in range(total_frames + 1):
        frame = frame_inicial + i
        angulo = 2 * math.pi * (i / total_frames)
        bpy.context.scene.frame_set(frame)
        camera_obj.location = (raio * math.sin(angulo), -raio * math.cos(angulo), altura)
        camera_obj.keyframe_insert(data_path="location", frame=frame)

    # LINEAR pra órbita em loop contínuo (mesma lógica do giro 360° em
    # blender_keyframe_smooth.md — evita soluço na emenda do loop)
    if camera_obj.animation_data and camera_obj.animation_data.action:
        for fcurve in camera_obj.animation_data.action.fcurves:
            for kf in fcurve.keyframe_points:
                kf.interpolation = 'LINEAR'
```

## Zoom (dolly) — aproximação/afastamento

```python
def animar_zoom(camera_obj, distancia_inicial=5.0, distancia_final=2.5,
                 frame_inicial=1, frame_final=90, direcao=(0, -1, 0)):
    """Zoom suave ao longo do eixo de direção especificado. EASE_OUT no
    final evita a sensação de 'parada brusca' — importante em zoom porque
    a mudança de escala visual amplifica esse efeito mais que em rotação."""
    bpy.context.scene.frame_set(frame_inicial)
    camera_obj.location = tuple(d * distancia_inicial for d in direcao)
    camera_obj.keyframe_insert(data_path="location", frame=frame_inicial)

    bpy.context.scene.frame_set(frame_final)
    camera_obj.location = tuple(d * distancia_final for d in direcao)
    camera_obj.keyframe_insert(data_path="location", frame=frame_final)

    for fcurve in camera_obj.animation_data.action.fcurves:
        for kf in fcurve.keyframe_points:
            kf.interpolation = 'BEZIER'
            kf.easing = 'EASE_OUT'
```

## Pan (deslocamento lateral mantendo o enquadramento)

```python
def animar_pan(camera_obj, deslocamento_x=2.0, frame_inicial=1, frame_final=90):
    """Movimento lateral simples — bom pra revelar parte de uma cena maior
    sem mudar a distância do objeto principal."""
    bpy.context.scene.frame_set(frame_inicial)
    posicao_inicial = camera_obj.location.copy()
    camera_obj.keyframe_insert(data_path="location", frame=frame_inicial)

    bpy.context.scene.frame_set(frame_final)
    camera_obj.location = (posicao_inicial.x + deslocamento_x, posicao_inicial.y, posicao_inicial.z)
    camera_obj.keyframe_insert(data_path="location", frame=frame_final)
```

## Receitas por efeito desejado

### Contemplativo / calmo
- Duração mais longa (10-16 segundos a 24fps = 240-384 frames).
- Velocidade de órbita/movimento lenta e constante (`LINEAR` se for loop,
  `BEZIER` com `EASE_IN_OUT` se não for loop).
- Evitar zoom rápido ou corte abrupto de ângulo.

### Dinâmico / energético
- Duração mais curta (3-6 segundos = 72-144 frames).
- Pode combinar órbita + zoom simultâneo.
- `EASE_OUT` mais acentuado (handle manual, ver
  `blender_keyframe_smooth.md`) pra dar sensação de "chegada" com impacto.

### Dramático / tensão
- Zoom lento progressivo (dolly-in) combinado com lighting mais contrastado
  (ver `blender_cinematic_lighting.md`).
- Movimento de câmera mais sutil que o "dinâmico" — tensão geralmente vem
  de quase-imobilidade com um detalhe de movimento muito lento, não de
  movimento rápido.

## Combinando órbita + zoom (movimento composto)

```python
def animar_orbita_com_zoom(camera_obj, raio_inicial=4.0, raio_final=2.5, altura=1.5,
                            frame_inicial=1, frame_final=120):
    """Órbita que também se aproxima gradualmente — efeito mais dinâmico
    que órbita pura, comum em vídeo de produto mais elaborado."""
    total_frames = frame_final - frame_inicial

    for i in range(total_frames + 1):
        frame = frame_inicial + i
        progresso = i / total_frames
        raio_atual = raio_inicial + (raio_final - raio_inicial) * progresso
        angulo = 2 * math.pi * progresso

        bpy.context.scene.frame_set(frame)
        camera_obj.location = (
            raio_atual * math.sin(angulo),
            -raio_atual * math.cos(angulo),
            altura,
        )
        camera_obj.keyframe_insert(data_path="location", frame=frame)
```

## Câmera sempre apontando pro objeto (TRACK_TO) — necessário em qualquer movimento

```python
def garantir_camera_aponta_objeto(camera_obj, objeto_alvo):
    """Sem isso, qualquer movimento de câmera vai eventualmente perder o
    objeto do quadro — necessário em TODA animação de câmera deste
    documento."""
    for c in camera_obj.constraints:
        if c.type == 'TRACK_TO':
            return  # já configurado
    restricao = camera_obj.constraints.new(type='TRACK_TO')
    restricao.target = objeto_alvo
    restricao.track_axis = 'TRACK_NEGATIVE_Z'
    restricao.up_axis = 'UP_Y'
```

## Armadilhas comuns que vale avisar

- Esquecer `TRACK_TO` em movimento de órbita — a câmera gira em torno do
  objeto mas não necessariamente continua apontando pra ele, perdendo o
  enquadramento no meio do movimento.
- Inserir keyframe frame a frame manualmente em loop Python sem checar
  performance — pra animações longas (300+ frames), considere inserir
  keyframes só nos pontos-chave e deixar a interpolação calcular o resto,
  em vez de um keyframe por frame (que também usa mais memória e dificulta
  edição manual depois no Blender).
- Misturar `BEZIER` com `LINEAR` na mesma animação sem intenção — gera
  movimento com partes suaves e partes robóticas de forma inconsistente;
  decida o tipo de movimento (loop vs não-loop) antes de escolher a
  interpolação, não misture por acidente.
