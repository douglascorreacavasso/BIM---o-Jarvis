# Base de conhecimento — Métricas semanais

> O relatório semanal só tem valor se mostrar tendência, não só o número
> absoluto da semana atual isolado.

## A métrica central: taxa de aprovação por agente

```
taxa_aprovacao = outputs_aprovados_na_validacao_final / total_de_outputs_da_semana
```

Use a aprovação **final** (depois de todas as iterações de ajuste do loop
de feedback), não a aprovação na primeira tentativa — o que importa pro
usuário é se o resultado final ficou bom, não se acertou de primeira.
Acertar de primeira é uma métrica secundária útil (ver seção seguinte),
mas não substitui a taxa de aprovação final.

## Métrica secundária: iterações médias até aprovação

```
iteracoes_medias = soma_de_iteracoes_de_todos_os_outputs_aprovados / total_de_outputs_aprovados
```

Essa métrica cai ao longo do tempo se o agente está genuinamente
aprendendo (precisando de menos rodadas de ajuste pra acertar) — é um sinal
complementar à taxa de aprovação, especialmente útil quando a taxa de
aprovação já está alta e estável (perto de um teto), mas ainda há espaço
pra melhorar a eficiência.

## Como apresentar a comparação semana a semana

```
Agente-Produto-Blender:
  Semana passada (2026-W25): 30 cenas, 18 aprovadas (60%), 2.3 iterações médias
  Esta semana (2026-W26):    35 cenas, 28 aprovadas (80%), 1.6 iterações médias
  Variação: +20 pontos percentuais na taxa de aprovação; -0.7 iterações médias
```

Sempre mostrar as duas semanas lado a lado com a variação explícita — não
só "esta semana: 80%" sem contexto do que era antes.

## Visualização em texto (barra simples) — útil no relatório em chat

```
Taxa de aprovação por semana:

Agente-Produto-Blender:
  Semana 23: ████░░░░░░ 40%
  Semana 24: ██████░░░░ 60%
  Semana 25: ██████░░░░ 60%   <- platô, mencionar explicitamente
  Semana 26: ████████░░ 80%
```

Se o usuário tiver acesso a um ambiente que renderiza gráfico de verdade
(não só texto), considere usar uma ferramenta de visualização — mas o
formato texto acima já é suficiente pro relatório semanal padrão em chat.

## Quando declarar platô ou regressão explicitamente

```
2+ semanas consecutivas sem melhora (variação entre -3 e +3 pontos
percentuais)? ──sim──> declarar PLATÔ explicitamente no relatório
Queda de mais de 5 pontos percentuais vs semana anterior? ──sim──> declarar
                                                                     REGRESSÃO
                                                                     explicitamente
```

Em ambos os casos, não enterre a informação no meio do relatório — coloque
como uma seção própria e visível (ver seção 6, item 4 do system_prompt.md),
porque é exatamente o tipo de informação que justifica mudar a abordagem
dos desafios da semana, não repetir o que não está funcionando.

## Possíveis causas de platô/regressão a considerar antes de culpar o agente

- O volume de outputs da semana caiu (menos dado = métrica mais instável,
  não necessariamente pior desempenho real).
- O tipo de pedido mudou pra algo mais difícil (ver
  `identificacao_de_padrao.md`, seção "sinais de que pode ser ruído").
- Um fine-tune recente do Agente-Self-Trainer pode ter piorado em vez de
  melhorar (overfitting em exemplo de uma única semana, dataset pequeno
  demais) — se a regressão coincide com a data de um fine-tune recente,
  isso é a primeira hipótese a checar, e pode justificar reportar ao
  usuário que vale considerar rollback do checkpoint (ver limites do
  Agente-Self-Trainer).

## Frequência mínima de dado pra confiar na métrica

Com menos de ~10 outputs na semana, a taxa de aprovação tem alta variância
(um único output aprovado ou reprovado muda a porcentagem de forma
desproporcional). Nesses casos, mencione explicitamente no relatório que o
volume é baixo e a métrica deve ser lida com mais ceticismo, em vez de
apresentar o número como se tivesse a mesma confiança de uma semana com
volume maior.
