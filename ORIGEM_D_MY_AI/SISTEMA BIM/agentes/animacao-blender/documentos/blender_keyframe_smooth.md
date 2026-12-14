# Base de conhecimento — Keyframe e curvas de easing

> Referência: Blender 5.1, API `bpy.types.Keyframe`/`FCurve`. A curva de
> interpolação entre dois keyframes é o que determina se o movimento
> parece "natural" ou "robótico" — escolher a curva certa importa tanto
> quanto escolher a posição certa.

## Inserindo keyframe básico

```python
import bpy

def inserir_keyframe_posicao(objeto, frame: int, posicao: tuple[float, float, float]):
    """Move o objeto pra posição dada e insere keyframe de localização
    naquele frame específico."""
    bpy.context.scene.frame_set(frame)
    objeto.location = posicao
    objeto.keyframe_insert(data_path="location", frame=frame)
```

## Tipos de interpolação — a diferença que mais importa

| Interpolação | Comportamento | Quando usar |
| --- | --- | --- |
| `CONSTANT` | Salto abrupto, sem transição | Efeito stop-motion intencional, nunca pra movimento "fluido" |
| `LINEAR` | Velocidade uniforme, sem aceleração/desaceleração | Movimento mecânico/robótico intencional |
| `BEZIER` (com easing) | Acelera e desacelera suavemente | **Padrão pra movimento natural** — é o que você quer na maioria dos pedidos |

```python
def configurar_interpolacao_suave(objeto, data_path="location"):
    """Aplica Bezier com easing automático em todos os keyframes do
    data_path especificado — o padrão recomendado pra movimento natural."""
    if objeto.animation_data and objeto.animation_data.action:
        for fcurve in objeto.animation_data.action.fcurves:
            if fcurve.data_path == data_path:
                for keyframe in fcurve.keyframe_points:
                    keyframe.interpolation = 'BEZIER'
                    keyframe.easing = 'AUTO'  # Blender decide ease-in/out automaticamente
```

## Easing manual — quando o automático não é o que você quer

```python
def configurar_easing_manual(keyframe, tipo_easing='EASE_IN_OUT'):
    """tipo_easing: 'EASE_IN' (começa lento, acelera — bom pra início de
    movimento), 'EASE_OUT' (começa rápido, desacelera — bom pra fim de
    movimento, pra não "bater" na posição final), 'EASE_IN_OUT' (os dois —
    o mais usado pra movimento contemplativo completo)."""
    keyframe.interpolation = 'BEZIER'
    keyframe.easing = tipo_easing
```

**Regra prática:** `EASE_OUT` no fim de um movimento é o que evita a
sensação de "bateu" na posição final — é um dos ajustes mais simples que
mais aumenta a percepção de qualidade num giro de produto, por exemplo.

## Handles de Bezier — controle fino (quando o preset automático não basta)

```python
def ajustar_handle_bezier(keyframe, handle_esquerdo, handle_direito):
    """Ajuste manual dos handles — necessário quando o easing automático
    não dá o timing exato pedido (ex. 'acelera bem rápido no meio, desacelera
    só no fim'). handle_*: tupla (frame, valor) relativa ao ponto de controle."""
    keyframe.handle_left_type = 'FREE'
    keyframe.handle_right_type = 'FREE'
    keyframe.handle_left = handle_esquerdo
    keyframe.handle_right = handle_direito
```

A maioria dos pedidos não precisa desse nível de controle manual — comece
sempre pelo `easing='AUTO'` (seção anterior) e só desça pra handle manual
se o resultado automático genuinamente não atender o timing pedido.

## Animação de rotação 360° (giro de produto) — exemplo completo

```python
import bpy
import math

def animar_giro_360(objeto, frame_inicial=1, frame_final=120, eixo='Z'):
    """Giro completo de 360° no eixo especificado, com easing suave no
    início e fim — o padrão pra vídeo de produto giratório."""
    bpy.context.scene.frame_set(frame_inicial)
    objeto.rotation_euler = (0, 0, 0)
    objeto.keyframe_insert(data_path="rotation_euler", frame=frame_inicial)

    bpy.context.scene.frame_set(frame_final)
    rotacao_final = [0, 0, 0]
    indice_eixo = {'X': 0, 'Y': 1, 'Z': 2}[eixo]
    rotacao_final[indice_eixo] = math.radians(360)
    objeto.rotation_euler = tuple(rotacao_final)
    objeto.keyframe_insert(data_path="rotation_euler", frame=frame_final)

    # easing suave em todos os keyframes inseridos
    configurar_interpolacao_suave(objeto, data_path="rotation_euler")
```

**Nota sobre giro 360° completo:** como o ponto inicial e final são o
"mesmo" ângulo (0° = 360°), o easing automático pode tentar suavizar de
forma que cause uma pausa perceptível na junção do loop. Pra giro contínuo
em loop (ex. vídeo que repete infinitamente), prefira `LINEAR` em vez de
`BEZIER` — é o caso em que movimento "robótico"/uniforme é na verdade o
correto, porque dá a sensação de rotação constante sem soluço na emenda.

## Armadilhas comuns que vale avisar

- Usar `BEZIER` com `easing='AUTO'` em giro de loop contínuo — gera uma
  pausa perceptível na emenda entre o fim e o início do loop; use `LINEAR`
  pra esse caso específico (única exceção à regra geral de preferir
  Bezier).
- Esquecer de chamar `bpy.context.scene.frame_set(frame)` antes de mudar a
  propriedade e inserir o keyframe — sem isso, o keyframe pode ser
  inserido no frame errado (o frame atual da cena, não o pretendido).
- Handles de Bezier com `handle_left_type`/`handle_right_type` deixados
  como `'AUTO_CLAMPED'` (padrão) quando você editou manualmente o valor do
  handle — o Blender pode recalcular automaticamente e ignorar seu ajuste;
  sempre mude pra `'FREE'` antes de definir handle manual.
- Confundir `rotation_euler` com `rotation_quaternion` — Euler é mais
  intuitivo pra a maioria dos casos de produto/câmera, mas pode sofrer de
  "gimbal lock" em rotações compostas complexas; se notar comportamento
  estranho em rotação combinando múltiplos eixos, considere quaternion.
