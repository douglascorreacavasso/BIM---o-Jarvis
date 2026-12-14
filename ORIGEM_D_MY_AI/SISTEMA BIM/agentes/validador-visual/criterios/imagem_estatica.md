# Critérios de validação — Imagem estática

> Usado para avaliar saída de Agente-Produto-Blender, Agente-Objeto-Blender,
> e Agente-Fórmula-Geométrica (modo imagem única, não animação).

## 1. Iluminação

**Bom:**
- Reflexo especular presente e proporcional ao material (vidro/metal
  refletem forte; plástico/tecido refletem difuso).
- Sombra com transição suave (penumbra), não um corte duro de 100% luz pra
  100% sombra — a menos que o estilo pedido seja propositalmente dramático/
  duro.
- Três fontes de luz distinguíveis numa cena de produto (chave, preenchimento,
  fundo) — não tudo vindo de uma única direção, que gera sombra dura e plana.

**Precisa ajustar:**
- Reflexo ausente ou fraco demais num material que deveria refletir bem
  (vidro/metal "morto", sem brilho nenhum).
- Sombra 100% preta sem nenhuma luz de preenchimento suavizando.
- Estouro de luz (área branca sem detalhe, "queimada") em parte importante
  do produto.

## 2. Material

**Bom:**
- Vidro com refração visível (objeto atrás distorcido de forma plausível) e
  reflexo especular nítido.
- Metal com reflexo de ambiente coerente com a cena ao redor (não um
  reflexo genérico desconectado do ambiente).
- Cor do material consistente com o que foi pedido (ex. "vidro azul" não
  sai transparente sem nenhuma tinta de cor).

**Precisa ajustar:**
- Material "plástico" quando o pedido era vidro (sem refração, reflexo
  difuso demais).
- Textura repetitiva/quadriculada visível (sinal de mapeamento UV mal
  configurado).

## 3. Composição

**Bom:**
- Produto centralizado ou seguindo regra dos terços de forma intencional,
  não cortado de forma acidental na borda do quadro.
- Profundidade de campo coerente com o pedido (produto nítido, fundo
  desfocado, se for esse o estilo pedido).
- Ângulo de câmera mostra a característica principal do produto (não um
  ângulo que esconde justamente o que o produto tem de mais relevante).

**Precisa ajustar:**
- Produto cortado de forma não intencional na borda.
- Ângulo que distorce a proporção do objeto de forma não-favorável (ex.
  perspectiva extrema sem ser esse o efeito pedido).
- Fundo competindo visualmente com o produto (cor/padrão do fundo do mesmo
  tom do produto, perdendo contraste).

## 4. Sombra

**Bom:**
- Sombra de contato no ponto onde o objeto toca a superfície (ancora o
  objeto na cena, evita efeito "flutuando").
- Direção da sombra coerente com a direção da luz principal.

**Precisa ajustar:**
- Ausência total de sombra de contato (objeto parece colado/flutuando).
- Múltiplas sombras em direções inconsistentes (sinal de luzes
  conflitantes sem hierarquia clara entre chave/preenchimento).

## 5. Foco

**Bom:**
- Ponto de foco no produto/elemento principal, nítido o suficiente pra
  mostrar detalhe relevante (textura, label, borda).
- Ruído de render (grain) dentro do aceitável pro nível de samples pedido —
  não confundir grain de poucos samples com escolha estética.

**Precisa ajustar:**
- Foco no fundo em vez do produto.
- Ruído excessivo (samples insuficientes) deixando a imagem granulada de
  forma não-intencional.

## Como pontuar (0-10)

| Faixa | Significado |
| --- | --- |
| 9-10 | Pronto pra entrega — nenhum ponto dos critérios acima falha, no máximo ajuste cosmético opcional |
| 7-8 | Bom mas com 1 ponto específico de ajuste antes de aprovar pra uso profissional |
| 5-6 | Conceito correto, mas 2+ pontos precisam de ajuste real (ex. luz e composição) |
| 3-4 | Problema estrutural (material errado, composição quebrada) — não é só ajuste fino |
| 0-2 | Render falhou ou não corresponde ao pedido de forma básica |

Sempre que o score for 7 ou 8 (zona "quase lá"), nomeie exatamente qual é o
único ponto faltando — essa é a informação mais valiosa pro agente gerador
corrigir rápido.
