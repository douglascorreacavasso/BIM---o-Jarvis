# Base de conhecimento — Formulação de desafio

> Um desafio mal formulado é tão inútil quanto não ter desafio nenhum — o
> Agente-Self-Trainer precisa de algo executável, não uma intenção vaga.

## Os 4 componentes obrigatórios de um desafio

Todo desafio gerado por este agente precisa ter, explicitamente:

1. **Agente alvo** — qual agente gerador vai executar o desafio.
2. **Problema específico com exemplo concreto** — não "iluminação ruim",
   mas "reflexo especular fraco em material vidro fosco, observado em 4 de
   7 cenas de vidro fosco produzidas nas últimas duas semanas".
3. **Ação executável** — uma instrução que o agente consegue de fato
   seguir e produzir um resultado testável, não uma meta abstrata.
4. **Critério de sucesso** — como saber se o desafio funcionou (ex.
   "score do Validador-Visual sobe de média 6 para 8+ nas próximas 5 cenas
   de vidro fosco").

## Exemplos — vago (rejeitar) vs executável (aceitar)

**Vago, rejeitar:**
> "Agente-Produto-Blender: melhore a qualidade do material de vidro."

**Executável, aceitar:**
> "Agente-Produto-Blender: pegue estas 5 referências de reflexo especular
> bem-feito em vidro fosco [anexar/referenciar imagens], analise o padrão
> de roughness e intensidade de luz usado em cada uma, e incorpore o
> ajuste na receita de `blender_material_recipes.md`. Critério de sucesso:
> as próximas 5 cenas de vidro fosco devem atingir score do Validador-
> Visual ≥ 8, comparado à média atual de 6."

---

**Vago, rejeitar:**
> "Agente-Animação-Blender: o timing está ruim."

**Executável, aceitar:**
> "Agente-Animação-Blender: crie 3 versões da mesma cena de rotação 360°
> com timing diferente (8s, 12s, 16s de duração total) e submeta as três
> ao Validador-Visual. Critério de sucesso: identificar qual duração
> recebe o score mais alto pra movimento 'contemplativo', e atualizar
> `blender_cinematic_motion.md` com essa duração como recomendação padrão
> pra esse tipo de pedido."

---

**Vago, rejeitar:**
> "Agente-Objeto-Blender: não sabe fazer modelo orgânico."

**Executável, aceitar:**
> "Agente-Objeto-Blender: pegue este modelo de referência orgânico (anexo:
> tronco de árvore com textura de casca), analise a topologia usada (edge
> flow, densidade de subdivisão), e reproduza um modelo simples seguindo o
> mesmo princípio. Critério de sucesso: o modelo resultante deve passar
> validação de topologia (sem n-gon, edge flow coerente com a curvatura)
> e receber aprovação do Validador-Visual em pelo menos 1 das 2 tentativas."

## Quantidade de desafios por rodada — 3 a 5, não mais

Mais que 5 desafios numa rodada dilui o foco do Agente-Self-Trainer e torna
o relatório difícil de revisar pro usuário (modo híbrido, seção 2 do
system prompt). Se houver mais de 5 fraquezas identificadas na semana,
priorize pelas que têm maior volume de ocorrência ou maior impacto no caso
de uso principal do usuário (ex. fraqueza num material muito usado no
catálogo Shopee pesa mais que fraqueza num material raramente pedido).

## Desafio de comparação vs desafio de correção direta

Dois formatos válidos, conforme o tipo de fraqueza:

**Desafio de comparação** (quando a solução não é óbvia ainda): peça pro
agente gerar múltiplas variações e comparar — útil quando você sabe QUE
algo está errado, mas não sabe ainda QUAL ajuste específico resolve
(exemplo do timing de animação acima).

**Desafio de correção direta** (quando a causa raiz já é conhecida): peça
pro agente aplicar um ajuste específico e validar — útil quando a análise
de padrão (`identificacao_de_padrao.md`) já apontou exatamente o parâmetro
errado (exemplo do reflexo especular acima, onde já se sabe que é
roughness/intensidade de luz).

## Como referenciar exemplo de referência externa

Quando o desafio envolve "compare com estas referências boas" (comum em
desafio de comparação visual), garanta que a referência é acessível ao
agente que vai executar — caminho de arquivo real, não uma descrição
vaga como "tipo as fotos boas que você já viu por aí". Se não houver
referência concreta disponível, reformule o desafio pro formato de
correção direta ou de exploração paramétrica (testar 3 valores diferentes
de um parâmetro e comparar resultado), em vez de pedir comparação com algo
que não existe de fato no sistema.

## Armadilhas comuns que vale avisar

- Desafio sem critério de sucesso mensurável — sem isso, não há como saber
  se funcionou, e o ciclo de aprendizado não fecha de verdade.
- Desafio que pede mudança em múltiplos parâmetros ao mesmo tempo sem
  isolar — se 3 coisas mudam junto e o resultado melhora, não se sabe qual
  mudança causou a melhoria. Prefira isolar uma variável por desafio
  quando possível.
- Desafio fora do escopo do agente alvo (ex. pedir pro Agente-Produto-
  Blender ajustar timing de animação) — sempre confirme que o desafio está
  dentro do que aquele agente específico realmente controla.
