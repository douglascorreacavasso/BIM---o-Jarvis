# Base de conhecimento — Lighting cinemático

> Diferente do `blender_product_lighting.md` do Agente-Produto-Blender (que
> busca mostrar o produto de forma clara e uniforme), aqui o objetivo é
> **atmosfera e intenção narrativa** — contraste, sombra expressiva, e
> direção de luz que comunica humor.

## A diferença central: produto vs cinemático

| Aspecto | Lighting de produto | Lighting cinemático |
| --- | --- | --- |
| Objetivo | Mostrar tudo claramente | Comunicar humor/atmosfera |
| Contraste | Baixo-médio (sombra suave) | Alto (sombra expressiva é desejável) |
| Número de luzes | 3 pontos balanceados | Pode ser 1-2 luzes dominantes de propósito |
| Sombra | Evitar | Frequentemente o elemento mais importante da composição |

## Contraste alto — quando a sombra é a composição

```python
import bpy

def configurar_luz_dramatica(intensidade_chave=2000, intensidade_preenchimento=100):
    """Proporção de preenchimento MUITO menor que no padrão de produto
    (5% em vez de 30-40%) — contraste alto é o objetivo aqui, não defeito."""
    luz_chave = bpy.data.lights.new(name="LuzChaveDramatica", type='SPOT')
    luz_chave.energy = intensidade_chave
    luz_chave.spot_size = 0.6  # cone mais fechado = luz mais direcional/dramática
    obj_chave = bpy.data.objects.new(name="LuzChaveDramatica", object_data=luz_chave)
    bpy.context.collection.objects.link(obj_chave)

    # preenchimento quase ausente — mantém a sombra escura e definida
    luz_fill = bpy.data.lights.new(name="LuzPreenchimentoMinimo", type='AREA')
    luz_fill.energy = intensidade_preenchimento
    obj_fill = bpy.data.objects.new(name="LuzPreenchimentoMinimo", object_data=luz_fill)
    bpy.context.collection.objects.link(obj_fill)

    return obj_chave, obj_fill
```

**`SPOT` em vez de `AREA` pra luz-chave dramática:** o cone direcional do
spot light cria uma área de luz definida com sombra ao redor, o que é mais
expressivo cinematicamente que a luz difusa de área usada em produto.

## Luz de recorte (rim light / contraluz)

```python
def adicionar_luz_recorte(intensidade=800, cor=(0.7, 0.8, 1.0)):
    """Luz posicionada atrás/lateral do objeto, criando uma borda
    iluminada que separa a silhueta do fundo escuro — clássico de cena
    dramática/noturna."""
    luz = bpy.data.lights.new(name="LuzRecorte", type='AREA')
    luz.energy = intensidade
    luz.color = cor  # tonalidade fria (azulada) é comum em rim light noturno
    obj = bpy.data.objects.new(name="LuzRecorte", object_data=luz)
    bpy.context.collection.objects.link(obj)
    return obj
```

## Cor de luz — temperatura comunica humor

| Temperatura aproximada | Sensação | Uso comum |
| --- | --- | --- |
| Quente (laranja/âmbar, ~2700-3500K) | Aconchego, nostalgia, calor | Cena interna, pôr do sol |
| Neutro (~5000-5600K) | Realista, sem viés emocional forte | Documentário, produto |
| Frio (azulado, ~7000K+) | Tensão, distanciamento, noite | Cena noturna, suspense |

```python
def definir_temperatura_cor(luz, temperatura_kelvin):
    """Conversão aproximada de temperatura Kelvin pra RGB — usa a função
    nativa do Blender via nó Blackbody, mais precisa que tabela manual."""
    if not luz.use_nodes:
        luz.use_nodes = True
    # Adicionar nó Blackbody ao node tree da luz e conectar à saída de cor
    # (implementação completa depende da versão — ver documentação do nó
    # ShaderNodeBlackbody se precisar de conversão exata)
    pass  # placeholder — na prática, ajustar luz.color diretamente já
          # resolve a maioria dos pedidos sem precisar do nó Blackbody
```

Pra a maioria dos pedidos, ajustar `luz.color` diretamente com um RGB
aproximado da tabela acima já é suficiente — só use o nó Blackbody se o
pedido exigir precisão de temperatura de cor real (raro fora de produção
profissional de cinema).

## Volumetria / neblina (atmosfera)

```python
def adicionar_neblina_volumetrica(densidade=0.02):
    """Adiciona um cubo grande com shader de volume — cria efeito de
    neblina/poeira no ar, comum em cena dramática com luz atravessando o
    ambiente (raios visíveis de luz)."""
    bpy.ops.mesh.primitive_cube_add(size=20, location=(0, 0, 5))
    volume_obj = bpy.context.active_object
    volume_obj.name = "VolumeAtmosferico"

    mat = bpy.data.materials.new(name="MaterialVolume")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    no_volume = nodes.new(type='ShaderNodeVolumePrincipled')
    no_volume.inputs['Density'].default_value = densidade
    no_saida = nodes.new(type='ShaderNodeOutputMaterial')
    mat.node_tree.links.new(no_volume.outputs['Volume'], no_saida.inputs['Volume'])

    volume_obj.data.materials.append(mat)
    return volume_obj
```

Volumetria aumenta significativamente o tempo de render (Cycles precisa
calcular espalhamento de luz através do volume) — sempre avise isso junto
da estimativa de tempo (ver `blender_video_render.md`).

## Armadilhas comuns que vale avisar

- Aplicar lighting de produto (3 pontos balanceado) quando o pedido é
  claramente narrativo/dramático — resultado fica "limpo" mas sem
  atmosfera, oposto do que foi pedido.
- Volumetria com densidade alta sem avisar o impacto no tempo de render —
  pode multiplicar o tempo de render várias vezes.
- Esquecer que luz dramática com pouco preenchimento pode deixar partes da
  cena completamente pretas sem detalhe nenhum — isso é desejável até um
  ponto, mas vale confirmar que não está escondendo justamente o que o
  pedido queria mostrar.
- Misturar temperatura de cor inconsistente entre luz-chave e luz de
  recorte sem intenção — gera uma cena com cor "confusa" em vez de
  atmosfera coerente; escolha uma paleta de temperatura antes de configurar
  cada luz separadamente.
