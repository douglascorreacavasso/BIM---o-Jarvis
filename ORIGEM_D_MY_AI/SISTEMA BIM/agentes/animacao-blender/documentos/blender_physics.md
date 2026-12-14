# Base de conhecimento — Física simples

> Diferente de keyframe manual (determinístico, você controla cada
> posição), física é **simulada** — você define propriedades e o Blender
> calcula o resultado. Isso significa que pode precisar de mais de uma
> tentativa pra calibrar o resultado desejado (ver limite honesto no
> system_prompt.md).

## Quando usar física em vez de keyframe manual

- Movimento que seria muito trabalhoso de animar manualmente keyframe por
  keyframe (objeto caindo e quicando, tecido ondulando, líquido).
- Quando o realismo físico importa mais que controle exato do timing.

**Quando preferir keyframe manual:** quando o timing exato é o que importa
(ex. "a câmera precisa chegar na posição final exatamente no frame 120
pra sincronizar com um corte de edição depois") — física simulada não dá
esse nível de controle preciso de timing.

## Rigid Body — objeto sólido caindo/colidindo

```python
import bpy

def configurar_rigid_body(objeto, tipo='ACTIVE', massa=1.0):
    """tipo='ACTIVE': objeto que reage à física (cai, colide).
    tipo='PASSIVE': objeto que outros colidem mas ele mesmo não se move
    (ex. uma superfície/chão)."""
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.rigidbody.object_add(type=tipo)
    objeto.rigid_body.mass = massa
    objeto.rigid_body.friction = 0.5
    objeto.rigid_body.restitution = 0.3  # "elasticidade" do quique ao colidir
```

```python
def configurar_chao_passivo(objeto_chao):
    """O objeto que serve de superfície pra outros objetos colidirem —
    necessário ter pelo menos um PASSIVE na cena pra rigid body funcionar
    de forma útil."""
    configurar_rigid_body(objeto_chao, tipo='PASSIVE')
```

## Soft Body — deformação orgânica (tecido, gelatina, objeto mole)

```python
def configurar_soft_body(objeto, rigidez=0.5, amortecimento=0.5):
    """rigidez baixa = mais 'mole'/deformável; rigidez alta = quase rígido
    mas ainda com alguma flexão. amortecimento controla quão rápido o
    movimento de oscilação se estabiliza."""
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_add(type='SOFT_BODY')
    config = objeto.modifiers["Softbody"].settings
    config.goal_default = 1.0 - rigidez  # inverso: goal alto = mais rígido
    config.damping = amortecimento
```

Soft body costuma precisar de mais de uma rodada de ajuste pra ficar
visualmente correto — comece com valores moderados e ajuste conforme o
resultado simulado, não tente acertar o valor exato na primeira tentativa.

## Cloth (tecido) — caso especializado de soft body

```python
def configurar_pano(objeto, qualidade_estrutural=15):
    """qualidade_estrutural mais alto = simulação mais precisa mas mais
    lenta. 15 é um bom padrão pra preview; aumente pra 25+ em render final
    se o resultado de preview estiver com aparência 'rígida demais'."""
    bpy.context.view_layer.objects.active = objeto
    bpy.ops.object.modifier_add(type='CLOTH')
    config = objeto.modifiers["Cloth"].settings
    config.quality = qualidade_estrutural
```

## Gravidade da cena

```python
def configurar_gravidade(cena, intensidade=-9.81):
    """Gravidade padrão da Terra é -9.81 m/s² no eixo Z. Reduzir o valor
    absoluto (ex. -3.0) simula efeito de "gravidade lunar"/mais lento;
    valores positivos invertem a gravidade (objeto sobe)."""
    cena.gravity[2] = intensidade
```

## Cache de simulação — necessário pra física aparecer no render final

```python
def configurar_cache_fisica(objeto, frame_inicial=1, frame_final=120):
    """Física precisa ser 'assada' (baked) em cache pra renderizar de
    forma consistente — sem isso, a simulação pode recalcular de forma
    diferente em cada render, gerando resultado inconsistente entre
    frames."""
    if objeto.rigid_body:
        bpy.context.scene.frame_start = frame_inicial
        bpy.context.scene.frame_end = frame_final
        bpy.ops.ptcache.bake_all(bake=True)
```

**Sempre assar (bake) a simulação antes do render final** — pular essa
etapa é a causa mais comum de física que parece "diferente" entre o
preview e o render final.

## Armadilhas comuns que vale avisar

- Esquecer pelo menos um objeto `PASSIVE` na cena com rigid body —
  objetos `ACTIVE` sem nada pra colidir simplesmente caem infinitamente
  pelo espaço.
- Não assar (bake) a simulação antes do render — resultado inconsistente
  ou simulação recalculada do zero a cada render.
- Configurar soft body/cloth com qualidade muito baixa pra "ser rápido" e
  depois reclamar que o resultado parece rígido/errado — qualidade baixa é
  uma troca legítima de velocidade por precisão, não bug.
- Prometer resultado físico exato de primeira tentativa — diferente de
  keyframe manual, física simulada quase sempre exige pelo menos um ajuste
  de parâmetro depois de ver o resultado da primeira simulação.
- Misturar `rigid_body` e `soft_body` modifier no mesmo objeto sem
  necessidade — geralmente um objeto usa um ou outro, não os dois ao mesmo
  tempo, a menos que o efeito pedido genuinamente precise da combinação.
