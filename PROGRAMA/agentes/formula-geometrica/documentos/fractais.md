# Base de conhecimento — Fractais

> Fractais: formas que repetem a si mesmas em escalas diferentes.
> Incluem: Mandelbrot, Julia, Burning Ship, Newton, Sierpinski.

## Quando usar

- Você quer **auto-similaridade** (padrão repete em zoom)
- Você quer **complexidade infinita** em espaço finito
- Você quer **cores que representam iterações** até divergência

## Mandelbrot Set (clássico)

**Definição matemática**:
```
Para cada ponto c no plano complexo:
  z_0 = 0
  z_{n+1} = z_n² + c
  
Se |z_n| diverge (fica > 2), ponto tá fora.
Se |z_n| fica limitado, ponto tá dentro.

Cores: quantas iterações levou pra divergir.
```

**Implementação básica**:
```python
def mandelbrot(c, max_iter=100):
    """Retorna número de iterações até divergência"""
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = z**2 + c
    return max_iter

# Render
width, height = 1024, 768
xmin, xmax = -2.5, 1.0
ymin, ymax = -1.25, 1.25

image = np.zeros((height, width))
for y in range(height):
    for x in range(width):
        # Mapeia pixel (x,y) pra complexo (cx, cy)
        cx = xmin + (x / width) * (xmax - xmin)
        cy = ymin + (y / height) * (ymax - ymin)
        c = complex(cx, cy)
        image[y, x] = mandelbrot(c, max_iter=256)

# Visualiza
plt.imshow(image, extent=[xmin, xmax, ymin, ymax], 
           cmap='hot', origin='lower', interpolation='bilinear')
plt.colorbar(label='Iterações até divergência')
plt.title('Mandelbrot Set')
plt.show()
```

**Propriedades**:
- Ponto principal cardioid (grande bulbo)
- Circulo à esquerda (bulbo circular)
- Infinitos "mini-Mandelbrots" em bordas
- Zoom infinito: sempre mais detalhe

**Otimização** (pra render rápido):
```python
# Usa Numba pra JIT compile (50x+ mais rápido)
from numba import jit

@jit(nopython=True)
def mandelbrot_fast(c, max_iter):
    z = 0j
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = z*z + c
    return max_iter
```

## Julia Set (irmão do Mandelbrot)

**Definição**: fixe um c, varie z inicial.

```python
def julia(z, c, max_iter=100):
    """Variação: começa com z, não c"""
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = z**2 + c
    return max_iter

# Render (c é constante, escolha um que acha bonito)
c = complex(-0.7, 0.27015)  # Esta é linda
width, height = 1024, 768
xmin, xmax = -1.5, 1.5
ymin, ymax = -1.2, 1.2

image = np.zeros((height, width))
for y in range(height):
    for x in range(width):
        zx = xmin + (x / width) * (xmax - xmin)
        zy = ymin + (y / height) * (ymax - ymin)
        z = complex(zx, zy)
        image[y, x] = julia(z, c, max_iter=256)

plt.imshow(image, extent=[xmin, xmax, ymin, ymax], 
           cmap='twilight', origin='lower')
plt.show()
```

**Propriedade**: muda drasticamente conforme muda c.

## Burning Ship

**Variação do Mandelbrot** (usa valor absoluto):

```python
def burning_ship(c, max_iter=100):
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = (abs(z.real) + 1j*abs(z.imag))**2 + c  # Abs antes do quadrado!
    return max_iter
```

**Propriedade**: simetria diferente (4-fold, não 2-fold).

## Newton Fractal

**Encontra raízes de polinômio via iteração**.

```python
# Achar raízes de z³ - 1 = 0
# z_{n+1} = z_n - f(z_n)/f'(z_n)
# z_{n+1} = z_n - (z_n³ - 1) / (3*z_n²)

def newton_cubic(z, max_iter=50):
    for n in range(max_iter):
        if abs(z**3 - 1) < 0.0001:
            # Encontrou raiz, retorna qual raiz (por fase)
            phase = np.angle(z)
            return phase % (2*np.pi/3)  # 3 raízes => 3 cores
        
        # Newton step
        z = z - (z**3 - 1) / (3*z**2 + 0.0001)  # +eps pra evitar divisão por zero
    return 0

width, height = 800, 800
xmin, xmax = -1.5, 1.5
ymin, ymax = -1.5, 1.5

image = np.zeros((height, width))
for y in range(height):
    for x in range(width):
        zx = xmin + (x / width) * (xmax - xmin)
        zy = ymin + (y / height) * (ymax - ymin)
        z = complex(zx, zy)
        image[y, x] = newton_cubic(z)

plt.imshow(image, extent=[xmin, xmax, ymin, ymax], 
           cmap='hsv', origin='lower')
plt.show()
```

**Propriedade**: 3 cores = 3 raízes, fronteiras são fractais bonitas.

## Zoom infinito (animação)

```python
# Anima zoom pra dentro do Mandelbrot
frames = 300
output_frames = []

for frame in range(frames):
    # Zoom: cada frame, intervalo fica 0.9x anterior
    zoom = 0.9 ** frame
    center_x, center_y = -0.7472, 0.1102  # Ponto interessante
    
    # Recalcula intervalo
    width_zoom = 3.5 * zoom
    height_zoom = 2.625 * zoom
    xmin = center_x - width_zoom/2
    xmax = center_x + width_zoom/2
    ymin = center_y - height_zoom/2
    ymax = center_y + height_zoom/2
    
    # Render fractal nessa região
    image = np.zeros((768, 1024))
    for y in range(768):
        for x in range(1024):
            cx = xmin + (x / 1024) * (xmax - xmin)
            cy = ymin + (y / 768) * (ymax - ymin)
            c = complex(cx, cy)
            image[y, x] = mandelbrot_fast(c, 256)
    
    # Salva frame
    plt.imshow(image, cmap='hot')
    plt.savefig(f'frame_{frame:04d}.png', dpi=50)
    plt.close()
    output_frames.append(image)

# Depois: combina frames com FFmpeg
# ffmpeg -framerate 30 -i frame_%04d.png -c:v libx264 -pix_fmt yuv420p mandelbrot_zoom.mp4
```

## Colorização (o que torna bonito)

### Método 1: Iterações puras
```python
colors = plt.cm.hot(image / image.max())
```

### Método 2: Smooth coloring
```python
# Suaviza a contagem de iterações usando log
def mandelbrot_smooth(c, max_iter=256):
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            # Iteração "fracionária" pra cor suave
            return n + 1 - np.log(np.log(abs(z)))/np.log(2)
        z = z**2 + c
    return max_iter

image_smooth = np.zeros((height, width))
for y in range(height):
    for x in range(width):
        cx = xmin + (x / width) * (xmax - xmin)
        cy = ymin + (y / height) * (ymax - ymin)
        c = complex(cx, cy)
        image_smooth[y, x] = mandelbrot_smooth(c, 256)

plt.imshow(image_smooth, cmap='twilight', origin='lower')
plt.show()
```

### Método 3: Múltiplos canais RGB
```python
# Renderiza 3 fractais ligeiramente diferentes
# e combina como R, G, B pra cor 3D
red = mandelbrot_multi(c, 256, offset=0)
green = mandelbrot_multi(c, 256, offset=30)
blue = mandelbrot_multi(c, 256, offset=60)

image_rgb = np.dstack([red, green, blue])
plt.imshow(image_rgb / 256, origin='lower')
plt.show()
```

## Performance

**Dica 1**: Mandelbrot 1024x768 256 iterações sem Numba = ~30 seg.
Com Numba JIT = ~0.5 seg. **USE NUMBA.**

**Dica 2**: Bailout radius = 2. Pra valores maiores (ex 4) = mais rápido,
mas contorno menos preciso. Trade-off.

**Dica 3**: Períodos das raízes principais já foram calculados.
Você pode pular muitas iterações iniciais amostrando só fronteira.

## Exportar fractais pra vídeo

```python
# Depois de gerar frames:
os.system('ffmpeg -framerate 60 -i frame_%04d.png '
          '-c:v libx264 -pix_fmt yuv420p '
          '-crf 18 mandelbrot_final.mp4')
```

Ou se quiser 4K:
```python
os.system('ffmpeg -framerate 60 -i frame_%04d.png '
          '-c:v libx265 -preset fast -crf 23 '
          'mandelbrot_4k.mp4')
```
