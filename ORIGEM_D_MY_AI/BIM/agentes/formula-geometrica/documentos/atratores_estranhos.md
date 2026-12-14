# Base de conhecimento — Atratores Estranhos

> Sistemas dinâmicos caóticos visualizados: Lorenz, Rössler, Hénon, Tinkerbell.
> Beleza visual vem da trajetória de uma partícula em espaço 3D, caótica mas estruturada.

## Lorenz Attractor (o clássico)

**Equações diferenciais**:
```
dx/dt = σ(y - x)
dy/dt = x(ρ - z) - y
dz/dt = xy - βz

Parâmetros tipicamente: σ=10, ρ=28, β=8/3
```

**Implementação**:
```python
import numpy as np
from scipy.integrate import odeint
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D

def lorenz(state, t, sigma=10, rho=28, beta=8/3):
    x, y, z = state
    dx_dt = sigma * (y - x)
    dy_dt = x * (rho - z) - y
    dz_dt = x * y - beta * z
    return [dx_dt, dy_dt, dz_dt]

# Resolve ODE
t = np.linspace(0, 50, 10000)  # 50 unidades de tempo, 10000 pontos
initial_state = [1.0, 1.0, 1.0]
solution = odeint(lorenz, initial_state, t)

x, y, z = solution.T

# Visualiza
fig = plt.figure(figsize=(12, 9))
ax = fig.add_subplot(111, projection='3d')
ax.plot(x, y, z, linewidth=0.5, color='blue')
ax.set_xlabel('X')
ax.set_ylabel('Y')
ax.set_zlabel('Z')
plt.title('Lorenz Attractor')
plt.show()
```

**Propriedade**: 2 "asas", trajetória orbita, **nunca se repete** mas fica na mesma região.

**Variações de parâmetro** (muda visual drasticamente):
```python
# ρ = 28: caótico clássico
# ρ = 100: forma diferente
# ρ = 166: muito caótico, trama fina
```

## Rössler Attractor

**Mais simples que Lorenz** (só 2 multiplicações não 3):

```python
def rossler(state, t, a=0.2, b=0.2, c=5.7):
    x, y, z = state
    dx_dt = -y - z
    dy_dt = x + a*y
    dz_dt = b + z*(x - c)
    return [dx_dt, dy_dt, dz_dt]

t = np.linspace(0, 100, 20000)
initial_state = [1, 1, 1]
solution = odeint(rossler, initial_state, t)

x, y, z = solution.T

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')
ax.plot(x, y, z, linewidth=0.3, color='red')
plt.show()
```

**Propriedade**: padrão em "espiral", menos caótico que Lorenz.

## Hénon Map (discreta, não contínua)

**Mapa bidimensional iterado** (mais rápido, não precisa ODE solver):

```python
def henon_iterate(x, y, a=1.4, b=0.3, iterations=10000):
    trajectory = np.zeros((iterations, 2))
    for i in range(iterations):
        x_new = 1 - a*x**2 + y
        y_new = b*x
        x, y = x_new, y_new
        trajectory[i] = [x, y]
    return trajectory

trajectory = henon_iterate(0, 0)
x = trajectory[:, 0]
y = trajectory[:, 1]

plt.plot(x, y, ',k', markersize=0.5)
plt.xlim(-1.5, 1.5)
plt.ylim(-0.5, 0.5)
plt.title('Hénon Map')
plt.show()
```

**Propriedade**: padrão fractal, estrutura fina infinita.

## Tinkerbell Map

**Outro mapa 2D, colorido**:

```python
def tinkerbell_iterate(x, y, a=0.9, b=-0.6013, c=2, d=0.50, iterations=5000):
    trajectory = np.zeros((iterations, 2))
    for i in range(iterations):
        x_new = x**2 - y**2 + a*x + b*y
        y_new = 2*x*y + c*x + d*y
        x, y = x_new, y_new
        trajectory[i] = [x, y]
    return trajectory

trajectory = tinkerbell_iterate(-0.3, -0.6)
x = trajectory[:, 0]
y = trajectory[:, 1]

plt.scatter(x, y, c=range(len(x)), cmap='twilight', s=1)
plt.colorbar(label='Tempo (iteração)')
plt.title('Tinkerbell Map')
plt.show()
```

**Propriedade**: cores representam tempo/iteração, trajetória forma padrão.

## Colorização por tempo

```python
# Cores = quando no tempo (gradual)
fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

# Pinta cada segmento com cor diferente
for i in range(len(x)-1):
    color = plt.cm.rainbow(i / len(x))
    ax.plot(x[i:i+2], y[i:i+2], z[i:i+2], color=color, linewidth=1)

ax.set_xlabel('X')
ax.set_ylabel('Y')
ax.set_zlabel('Z')
plt.show()
```

## Animação: traço ao longo do tempo

```python
# Anima a partícula movendo ao longo da trajetória
import matplotlib.animation as animation

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

def animate(frame):
    ax.clear()
    # Mostra traço até frame atual
    ax.plot(x[:frame], y[:frame], z[:frame], 'b-', linewidth=1)
    # Mostra ponto atual em vermelho
    ax.scatter([x[frame]], [y[frame]], [z[frame]], color='red', s=50)
    ax.set_xlim([x.min(), x.max()])
    ax.set_ylim([y.min(), y.max()])
    ax.set_zlim([z.min(), z.max()])
    return ax,

anim = animation.FuncAnimation(fig, animate, frames=len(x), interval=10)
plt.show()

# Salva como vídeo
# anim.save('lorenz_animation.mp4', fps=60)
```

## Colorização por velocidade

```python
# Mais rápido = cor mais quente
velocity = np.sqrt(np.diff(x)**2 + np.diff(y)**2 + np.diff(z)**2)
velocity = np.append(velocity, 0)  # padding pro tamanho

fig = plt.figure()
ax = fig.add_subplot(111, projection='3d')

# Scatter com cor por velocidade
sc = ax.scatter(x, y, z, c=velocity, cmap='hot', s=1)
plt.colorbar(sc, label='Velocidade')
plt.show()
```

## Exportar mesh da trajetória (pra Blender)

```python
import trimesh

# Cria um cilindro ao redor da trajetória
# (tipo um fio que você pode renderizar em Blender)

radius = 0.1
vertices = []
faces = []

# Para cada ponto na trajetória, cria círculo ao redor
segments = 8  # quantos segmentos no círculo
for i in range(len(x)):
    # Calcula vetor tangente (direção do movimento)
    if i == 0:
        tangent = np.array([x[1]-x[0], y[1]-y[0], z[1]-z[0]])
    elif i == len(x)-1:
        tangent = np.array([x[i]-x[i-1], y[i]-y[i-1], z[i]-z[i-1]])
    else:
        tangent = np.array([x[i+1]-x[i-1], y[i+1]-y[i-1], z[i+1]-z[i-1]])
    
    tangent /= np.linalg.norm(tangent) + 1e-6
    
    # Calcula perpendiculares pra criar círculo
    if i % 10 == 0:  # sample cada 10 pontos pra acelerar
        # Cria vértices ao redor do ponto
        center = np.array([x[i], y[i], z[i]])
        for seg in range(segments):
            angle = 2 * np.pi * seg / segments
            # Perpendicular ao tangente
            vert = center + radius * np.array([np.cos(angle), np.sin(angle), 0])
            vertices.append(vert)

mesh = trimesh.Trimesh(vertices=vertices)
mesh.export('lorenz_tube.obj')
```

## Performance (ODE solver)

- **odeint** (SciPy): fácil, aceita função Python, relativamente rápido.
- **Numba + manual RK4**: você implementa integrador, muito mais rápido.

```python
from numba import jit

@jit(nopython=True)
def lorenz_step(state, dt=0.01, sigma=10, rho=28, beta=8/3):
    x, y, z = state
    # RK4 step (4ª ordem)
    k1 = np.array([sigma*(y-x), x*(rho-z)-y, x*y-beta*z])
    k2 = ... # matemática complexa
    # Retorna novo state
    return state + dt*(k1 + 2*k2 + 2*k3 + k4)/6
```

(Implementação completa em documentos se precisar.)

## Parâmetros interessantes

```
Lorenz (σ, ρ, β):
  (10, 28, 8/3) — clássico
  (10, 166.07, 8/3) — muito caótico
  (28, 28, 8/3) — bifurcação
  
Rössler (a, b, c):
  (0.2, 0.2, 5.7) — clássico
  (0.1, 0.1, 14) — espiral
  
Hénon (a, b):
  (1.4, 0.3) — clássico
  (1.4, 0.2) — outra forma
```
