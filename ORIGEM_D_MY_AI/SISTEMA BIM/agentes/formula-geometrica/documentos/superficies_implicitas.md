# Base de conhecimento — Superfícies Implícitas

> Superfícies definidas por f(x,y,z) = 0 ou z = f(x,y).
> Incluem: esfera, toro, Klein bottle, Möbius strip, superfícies complexas.

## Quando usar

- Você quer uma **superfície** 2D (não linha)
- A forma é mais fácil de descrever em **altura z = f(x,y)**
- Você quer renderizar com lighting/material (precisa de faces, normais)

## Exemplos clássicos

### Paraboloide
```python
import numpy as np
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.pyplot as plt

x = np.linspace(-2, 2, 100)
y = np.linspace(-2, 2, 100)
X, Y = np.meshgrid(x, y)
Z = X**2 + Y**2  # z = x² + y²

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='viridis')
plt.show()
```

**Propriedades**: suave, convexo, simetria cilíndrica.

### Sela (Hyperbolic Paraboloid)
```python
x = np.linspace(-2, 2, 100)
y = np.linspace(-2, 2, 100)
X, Y = np.meshgrid(x, y)
Z = X**2 - Y**2  # sela hiperbólica

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='coolwarm')
plt.show()
```

**Propriedades**: côncavo em uma direção, convexo na outra, ponto de sela no centro.

### Onda Senoidal 2D
```python
x = np.linspace(0, 4*np.pi, 200)
y = np.linspace(0, 4*np.pi, 200)
X, Y = np.meshgrid(x, y)
Z = np.sin(X) * np.cos(Y)  # onda 2D

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='twilight')
plt.show()
```

**Propriedades**: periódica em X e Y, oscila entre -1 e 1, padrão visual bonito.

### Toro (Donut 2D → z)
```python
# Toro como superfície de altura (ortho projection)
# Não é o toro 3D verdadeiro, é uma aproximação
x = np.linspace(-3, 3, 150)
y = np.linspace(-3, 3, 150)
X, Y = np.meshgrid(x, y)
R = np.sqrt(X**2 + Y**2)
Z = np.sin(R) + 0.3*np.cos(2*R)  # padrão que lembra toro

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='plasma')
plt.show()
```

**Propriedades**: padrão radial, anéis concêntricos, simetria.

### Gaussiana (Bell curve 2D)
```python
x = np.linspace(-3, 3, 100)
y = np.linspace(-3, 3, 100)
X, Y = np.meshgrid(x, y)
Z = np.exp(-(X**2 + Y**2) / 2)  # Gaussian

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z, cmap='hot')
plt.show()
```

**Propriedades**: pico suave no centro, cai exponencialmente, simétrico.

### Mandelbrot Set (2D, colorido)
```python
def mandelbrot(c, max_iter=100):
    z = 0
    for n in range(max_iter):
        if abs(z) > 2:
            return n
        z = z**2 + c
    return max_iter

width, height = 800, 600
xmin, xmax = -2.5, 1.0
ymin, ymax = -1.25, 1.25

image = np.zeros((height, width))
for y in range(height):
    for x in range(width):
        cx = xmin + (x / width) * (xmax - xmin)
        cy = ymin + (y / height) * (ymax - ymin)
        c = complex(cx, cy)
        image[y, x] = mandelbrot(c)

plt.imshow(image, extent=[xmin, xmax, ymin, ymax], cmap='hot', origin='lower')
plt.colorbar()
plt.title('Mandelbrot Set')
plt.show()
```

**Propriedades**: fractal, infinita complexidade, cores = iterações até divergência.

## Mapeamento de cores

### Opção 1: Height map (z → cor)
```python
# Cor varia com altura (baixo = azul, alto = vermelho)
colors = plt.cm.RdYlBu_r(Z / Z.max())  # Red-Yellow-Blue reversed
ax.plot_surface(X, Y, Z, facecolors=colors, shade=False)
```

### Opção 2: Curvatura Gaussiana
```python
# Calcula segunda derivada = curvatura local
def curvatura_gaussiana(Z):
    Zx = np.gradient(Z, axis=0)
    Zy = np.gradient(Z, axis=1)
    Zxx = np.gradient(Zx, axis=0)
    Zyy = np.gradient(Zy, axis=1)
    Zxy = np.gradient(Zy, axis=0)
    
    # K = (Zxx * Zyy - Zxy²) / (1 + Zx² + Zy²)²
    K = (Zxx * Zyy - Zxy**2) / (1 + Zx**2 + Zy**2)**2
    return K

K = curvatura_gaussiana(Z)
colors = plt.cm.coolwarm((K - K.min()) / (K.max() - K.min()))
```

### Opção 3: Gradiente (inclinação)
```python
# Quanto mais abrupto, mais vermelho
grad = np.sqrt(np.gradient(Z, axis=0)**2 + np.gradient(Z, axis=1)**2)
colors = plt.cm.hot(grad / grad.max())
```

## Armadilhas comuns

- **Resolução baixa**: parece pixelado. 200×200 mínimo, 500×500 pra qualidade.
- **Escala desproporcionada**: Z muito pequeno comparado com X,Y, parece achatado.
  Usa `ax.set_zlim()` pra dar profundidade visual.
- **NaN/Inf**: singularidade divide por zero. Filtra com `np.isfinite()`.
- **Periódico demais**: tá repetindo padrão? Verifica intervalo.

## Exportar pra Blender (via OBJ)

```python
import trimesh

# Depois de calcular X, Y, Z
verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])

# Gera faces conectando grid
faces = []
nx, ny = X.shape
for i in range(nx-1):
    for j in range(ny-1):
        v0 = i*ny + j
        v1 = i*ny + (j+1)
        v2 = (i+1)*ny + j
        v3 = (i+1)*ny + (j+1)
        
        faces.append([v0, v1, v2])
        faces.append([v1, v3, v2])

mesh = trimesh.Trimesh(vertices=verts, faces=faces)
# Suaviza malha (opcional, mas recomendado)
mesh.remove_degenerate_faces()
mesh.merge_vertices()

mesh.export('superficie.obj')
```

Depois: Blender → File → Import → OBJ → superficie.obj
