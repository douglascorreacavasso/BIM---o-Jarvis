# Base de conhecimento — Identificação de padrão (fraqueza vs ruído)

> O erro mais caro deste agente é declarar "fraqueza sistemática" baseado
> em ruído pontual — isso desperdiça o tempo do Agente-Self-Trainer e do
> usuário em algo que não é um problema real. Este documento existe pra
> evitar esse erro.

## Critério mínimo: volume OU recorrência

```
Mesmo tipo de problema apareceu em 3+ outputs da MESMA semana?
        │ sim ──> candidato a fraqueza sistemática (critério de VOLUME)
        │ não
        v
Apareceu em volume menor (1-2 ocorrências), mas o MESMO tipo de problema
já tinha aparecido na semana anterior também?
        │ sim ──> candidato a fraqueza sistemática (critério de RECORRÊNCIA,
        │         mais importante que volume isolado numa única semana)
        │ não ──> trate como ruído pontual nesta semana — registre mas não
                  gere desafio ainda; reavalie se aparecer de novo
```

**Por que recorrência pesa mais que volume isolado:** um agente pode
produzir 2 outputs de baixa qualidade numa semana por acaso (ex. pedido
ambíguo do usuário, material genuinamente difícil) sem isso significar uma
fraqueza do agente em si. Mas se o mesmo tipo específico de problema
aparece de novo na semana seguinte, mesmo em volume baixo, isso é sinal de
que não foi acaso.

## Como classificar "mesmo tipo de problema" (não confundir sintomas diferentes)

Antes de contar ocorrências, confirme que está agrupando pelo problema
**raiz**, não pelo sintoma superficial. Exemplos de agrupamento correto vs
errado:

**Errado** (agrupa por sintoma, infla contagem artificialmente):
- "Imagem 1: reflexo fraco." "Imagem 2: sombra muito clara." "Imagem 3:
  parece sem profundidade." → 3 "problemas diferentes" contados separado.

**Correto** (agrupa pela causa raiz comum):
- Todos os três sintomas acima podem vir da mesma causa raiz: luz de
  preenchimento desproporcionalmente forte em relação à chave. Agrupados
  corretamente, isso é **1 padrão** (proporção de luz mal calibrada),
  ocorrendo 3 vezes — ainda atinge o critério de volume, mas como UM
  padrão, não três.

Esse agrupamento correto é o que torna o desafio gerado depois (ver
`formulacao_de_desafio.md`) específico e útil, em vez de uma lista vaga de
sintomas desconexos.

## Sinais de que pode ser ruído, não padrão

- O problema só apareceu numa categoria de pedido genuinamente difícil
  (ex. vidro fosco, que o próprio system prompt do Agente-Produto-Blender
  já documenta como difícil) — nesse caso, o "padrão" pode ser a
  dificuldade inerente do material, não uma falha do agente em si.
- O volume total de outputs da semana foi muito baixo (ex. só 2-3 outputs
  no total) — qualquer contagem de problema nesse volume tem confiança
  estatística baixa; mencione isso no relatório em vez de declarar padrão
  com confiança que os dados não sustentam.
- O usuário mudou o tipo de pedido recentemente (ex. passou a pedir
  material mais complexo que antes) — o aumento de "erro" pode refletir
  dificuldade nova do pedido, não regressão do agente.

## Como registrar quando não é padrão ainda

Mesmo quando não atinge o critério de declarar fraqueza sistemática, vale
manter um registro leve (não um desafio formal) pra alimentar a checagem
de recorrência da semana seguinte:

```json
{"agente": "produto_blender", "problema_observado": "reflexo fraco em vidro fosco",
 "ocorrencias_na_semana": 1, "semana": "2026-W26", "status": "monitorando"}
```

Se esse mesmo registro aparecer de novo na semana seguinte
("2026-W27"), ele já conta como recorrência — promova pra fraqueza
sistemática e gere o desafio.

## Armadilhas comuns que vale avisar (no próprio relatório, se relevante)

- Contar o mesmo problema em duplicidade quando o Orquestrador-Geral já
  logou múltiplas iterações da MESMA cena (ex. 3 iterações até aprovar) —
  isso não são 3 ocorrências do problema, é 1 problema que levou 3
  rodadas pra corrigir. Conte por cena/tarefa, não por log de iteração.
- Confundir "o usuário pediu algo difícil" com "o agente está com
  fraqueza" — sempre considere a dificuldade inerente do pedido antes de
  atribuir o resultado a uma falha do agente.
