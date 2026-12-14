# Base de conhecimento — Render de vídeo

> Diferente de `blender_render_settings.md` do Agente-Produto-Blender (uma
> imagem só), aqui cada SEGUNDO de vídeo é, no mínimo, `fps` renders
> completos — o impacto no tempo total precisa ser comunicado de forma
> proporcional, não como nota de rodapé.

## Configuração básica de saída de vídeo

```python
import bpy

def configurar_render_video(fps=24, frame_inicial=1, frame_final=120,
                              resolucao=(1920, 1080), codec='H264'):
    """fps comum: 24 (cinemático), 30 (padrão web/redes sociais), 60
    (suave, mas dobra o número de frames pra mesma duração em segundos)."""
    cena = bpy.context.scene
    cena.render.fps = fps
    cena.frame_start = frame_inicial
    cena.frame_end = frame_final
    cena.render.resolution_x = resolucao[0]
    cena.render.resolution_y = resolucao[1]

    cena.render.image_settings.file_format = 'FFMPEG'
    cena.render.ffmpeg.format = 'MPEG4'
    cena.render.ffmpeg.codec = codec
    cena.render.ffmpeg.constant_rate_factor = 'MEDIUM'  # qualidade vs tamanho de arquivo
```

## Calculando duração a partir de frames (e vice-versa)

```python
def frames_para_segundos(total_frames: int, fps: int) -> float:
    return total_frames / fps

def segundos_para_frames(duracao_segundos: float, fps: int) -> int:
    return round(duracao_segundos * fps)
```

Sempre confirme com o usuário se ele está pedindo duração em **segundos**
ou diretamente em **frames** — pedidos como "giro de 10 segundos" exigem
essa conversão (`segundos_para_frames(10, 24)` = 240 frames) antes de
montar o keyframe.

## Estimativa de tempo de render de vídeo — a conta que realmente importa

```python
def estimar_tempo_render_video(total_frames: int, tempo_por_frame_segundos: float) -> str:
    """tempo_por_frame_segundos vem da mesma estimativa de
    blender_render_settings.md do Agente-Produto-Blender (samples x
    resolução x hardware) — aqui só multiplicamos pelo total de frames."""
    tempo_total_segundos = total_frames * tempo_por_frame_segundos
    minutos = tempo_total_segundos / 60
    return (
        f"Estimativa: ~{minutos:.1f} minutos ({total_frames} frames x "
        f"~{tempo_por_frame_segundos:.1f}s por frame). Pode variar bastante "
        f"com a complexidade do material e movimento de câmera."
    )
```

**Exemplo concreto pra calibrar a intuição:** um vídeo de 10 segundos a
24fps = 240 frames. Se cada frame leva ~5 segundos pra renderizar (GPU
recente, cena simples), isso já são 20 minutos só de render — muito mais
que o "~15-20 segundos" de uma imagem estática equivalente. Sempre
explicite essa multiplicação ao usuário antes de disparar.

## Codec e formato — o que entregar conforme o uso

| Uso final | Codec/formato sugerido | Observação |
| --- | --- | --- |
| Redes sociais (Instagram, TikTok) | H264, MP4 | Compatibilidade universal |
| Edição posterior (Agente-Editor-Vídeo) | H264 com CRF mais baixo (qualidade alta) | Evita perda de qualidade acumulada na reedição |
| Loop infinito (giro de produto em vitrine digital) | H264, sem áudio | Confirme se a plataforma de destino aceita loop nativo ou precisa de edição extra |

```python
def configurar_qualidade_para_reedicao(cena):
    """Quando o vídeo vai passar pelo Agente-Editor-Vídeo depois, prefira
    qualidade mais alta (CRF mais baixo) pra não perder informação que a
    edição precisa preservar."""
    cena.render.ffmpeg.constant_rate_factor = 'HIGH'  # menos compressão
```

## Renderizando o vídeo

```python
def renderizar_video(caminho_saida: str):
    bpy.context.scene.render.filepath = caminho_saida
    bpy.ops.render.render(animation=True, write_still=False)
```

`animation=True` renderiza todos os frames definidos em
`frame_start`/`frame_end`, não só o frame atual — diferente do
`write_still=True` usado pra imagem única.

## Preview rápido antes do render final

```python
def configurar_preview_rapido(cena, samples_preview=32):
    """Renderizar um preview com samples bem baixos primeiro, pra
    confirmar que o movimento/timing está certo, ANTES de disparar o
    render final com samples de qualidade — evita esperar 20 minutos só
    pra descobrir que o movimento estava errado."""
    cena.cycles.samples = samples_preview
```

**Fluxo recomendado:** sempre renderize um preview rápido (samples baixos,
talvez só alguns frames-chave, não o vídeo completo) antes do render final
de qualidade — isso é especialmente importante em animação porque o custo
de descobrir um erro de timing só depois do render completo é muito mais
caro que em imagem estática.

## Armadilhas comuns que vale avisar

- Disparar render final de vídeo sem preview prévio de timing/movimento —
  o custo de um erro descoberto tarde é multiplicado pelo número de
  frames.
- Confundir fps do render com fps de reprodução esperado pela plataforma
  de destino — se a plataforma espera 30fps e o render saiu a 24fps, pode
  haver problema de sincronização dependendo de como a plataforma trata
  isso.
- Esquecer de multiplicar a estimativa de tempo por frame pelo total de
  frames — é o erro mais fácil de cometer ao "copiar" a estimativa de
  imagem estática sem ajustar pra vídeo.
- CRF (qualidade) configurado errado pro uso final — qualidade baixa
  demais quando o vídeo ainda vai pra edição (perde informação) ou
  qualidade alta demais quando é só pra postar direto (arquivo grande sem
  necessidade).
