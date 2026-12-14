# Base de conhecimento — Fórmulas Paramétricas

> Curvas definidas por equação x(t), y(t), z(t) onde t varia de a até b.
> Incluem: círculo, espiral, onda, rosa, nó tórico, helocoide.

## Quando usar

- Você quer uma **curva** (linha, não superfície)
- A forma é mais fácil de descrever em **parâmetro único** (t)
- Exemplos: trajetória de movimento, padrão 2D, corda em 3D

## Exemplos clássicos

### Círculo (2D)
```python
import numpy as np
import matplotlib.pyplot as plt

t = np.linspace(0, 2*np.pi, 100)
x = np.cos(t)
y = np.sin(t)

plt.plot(x, y)
plt.axis('equal')
plt.show()
```

**Propriedades**: fecha em si mesma (periódica), raio=1, suave.

### Espiral (3D)
```python
t = np.linspace(0, 4*np.pi, 1000)
x = np.cos(t)
y = np.sin(t)
z = t / (2*np.pi)  # sobe conforme t avança

# Visualizar em 3D
from mpl_toolkits.mplot3d import Axes3D
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot(x, y, z)
plt.show()
```

**Propriedades**: sobe uniformemente (linear em z), rotaciona (senoidal em x,y).

### Curva de Rosa (Rosa de 4 pétalas)
```python
t = np.linspace(0, 2*np.pi, 1000)
r = np.cos(4*t)  # 4 pétalas porque multiplicador é 4
x = r * np.cos(t)
y = r * np.sin(t)

plt.polar(t, r)  # plotar em coordenadas polares
plt.show()
```

**Propriedades**: simétrica, número de pétalas = multiplicador, oscila entre -1 e 1.

### Lissajous (órbita complexa)
```python
# x = sin(3t), y = sin(2t)
# Isso cria padrão visual complexo baseado na razão 3:2
t = np.linspace(0, 2*np.pi, 1000)
x = np.sin(3*t)
y = np.sin(2*t)

plt.plot(x, y)
plt.axis('equal')
plt.show()
```

**Propriedades**: padrão depende da razão de frequências (3:2, 5:3, etc).
Razão racional = padrão fecha. Razão irracional = nunca fecha (caótico visual).

### Nó Tórico (3D, muito legal)
```python
u = np.linspace(0, 2*np.pi, 100)
v = np.linspace(0, 2*np.pi, 100)
U, V = np.meshgrid(u, v)

# Toro parametrizado
R = 2  # raio grande
r = 1  # raio pequeno
X = (R + r*np.cos(V)) * np.cos(U)
Y = (R + r*np.cos(V)) * np.sin(U)
Z = r * np.sin(V)

# Visualizar com Matplotlib 3D
from mpl_toolkits.mplot3d import Axes3D
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z)
plt.show()
```

**Propriedades**: superfície em forma de donut, suave, dual-paramétrica (u, v).

### Helocoide (parafuso em 3D)
```python
u = np.linspace(0, 4*np.pi, 100)
v = np.linspace(-1, 1, 100)
U, V = np.meshgrid(u, v)

X = v * np.cos(u)
Y = v * np.sin(u)
Z = u / (2*np.pi)

from mpl_toolkits.mplot3d import Axes3D
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot_surface(X, Y, Z)
plt.show()
```

**Propriedades**: parafuso, raio varia (v), altura sobe (u), smooth.

## Mapeamento de cores para paramétricas

### Opção 1: Baseado em t
```python
# Cores mudam conforme t avança (arco-íris)
colors = plt.cm.hsv(t / (2*np.pi))
# HSV: hue varia com t, saturation/value constantes
```

### Opção 2: Baseado em curvatura
```python
# Mais curvado = cor mais quente
def curvatura_numerica(x, y, z, t_idx):
    # Aproxima k = |dT/ds| onde T é tangente
    # Rápido: simplesmente distância de (x,y,z) a linha reta
    if t_idx == 0 or t_idx == len(t)-1:
        return 0
    p_prev = np.array([x[t_idx-1], y[t_idx-1], z[t_idx-1]])
    p_curr = np.array([x[t_idx], y[t_idx], z[t_idx]])
    p_next = np.array([x[t_idx+1], y[t_idx+1], z[t_idx+1]])
    
    v1 = p_curr - p_prev
    v2 = p_next - p_curr
    return np.linalg.norm(v2 - v1)  # mudança de direção = curvatura

colors = plt.cm.coolwarm(curvatura / curvatura.max())
```

### Opção 3: Baseado em velocidade
```python
# Mais rápido (maior |dx/dt|) = cor mais vermelha
velocity = np.sqrt(
    np.gradient(x)**2 + 
    np.gradient(y)**2 + 
    np.gradient(z)**2
)
colors = plt.cm.hot(velocity / velocity.max())
```

## Armadilhas comuns

- **Períodos mistos**: se t vai 0 a 2π mas a fórmula tem múltiplos períodos,
  você vê só parte da forma. Amostra 0 a 2π * multiplo mínimo.
- **Resolução baixa**: curva fica angular. Sempre 1000+ pontos pra curva suave.
- **Singularidades**: divisão por zero em algum t? Filtra ou contorna.
- **3D muito complexo**: linha 3D é difícil visualizar se "emaranhada".
  Considere colorir pra ajudar percepção de profundidade.
- **Malha dual-paramétrica (u,v)**: se você quer exportar pra Blender,
  exporta como `plot_surface`, não `plot_wireframe` — precisa de faces, não só arestas.

## Exportar pra Blender

```python
from mpl_toolkits.mplot3d import Axes3D
import matplotlib.pyplot as plt
from scipy.io import savemat
import trimesh

# Depois de calcular X, Y, Z (mesh)
# Converte pra trimesh object
verts = np.column_stack([X.ravel(), Y.ravel(), Z.ravel()])
# Faces: conecta pontos em grid
faces = []
for i in range(X.shape[0]-1):
    for j in range(X.shape[1]-1):
        # Cria dois triângulos por grid cell
        v0 = i*X.shape[1] + j
        v1 = i*X.shape[1] + (j+1)
        v2 = (i+1)*X.shape[1] + j
        v3 = (i+1)*X.shape[1] + (j+1)
        
        faces.append([v0, v1, v2])
        faces.append([v1, v3, v2])

mesh = trimesh.Trimesh(vertices=verts, faces=faces)
mesh.export('curva_parametrica.obj')
```

Agora open em Blender: File → Import → OBJ → curva_parametrica.obj
