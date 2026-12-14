# Base de conhecimento — Pivot Tables e Gráficos (openpyxl)

> Cobertura de openpyxl pra pivot/gráfico é boa mas não 100% idêntica à
> interface nativa do Excel — para formatação visual muito específica, pode
> sobrar um ajuste manual final (ver seção 10 do `system_prompt.md`).

## Pivot table — duas abordagens

openpyxl tem suporte limitado pra criar pivot table totalmente interativa do
zero (a forma robusta é o usuário criar uma vez no Excel e o script só
atualizar o dado fonte). Pra a maioria dos pedidos ("resume isso por
categoria"), a abordagem mais confiável é **calcular o resumo em Python e
escrever como tabela normal** — funciona sempre, é mais simples de validar,
e o usuário ainda pode transformar em pivot de verdade dentro do Excel se
quiser interatividade depois.

### Abordagem recomendada — resumo calculado (pandas + openpyxl)

```python
# resumo_por_regiao_mes.py
import pandas as pd

df = pd.read_excel("/data/sales.xlsx", sheet_name="Vendas", engine="openpyxl")
df["mes"] = pd.to_datetime(df["data"]).dt.to_period("M").astype(str)

resumo = df.pivot_table(
    values="valor",
    index="regiao",
    columns="mes",
    aggfunc="sum",
    fill_value=0,
)

with pd.ExcelWriter("/out/summary.xlsx", engine="openpyxl") as writer:
    resumo.to_excel(writer, sheet_name="Resumo")
```

**Como conferir:** abra `/out/summary.xlsx` e veja a aba "Resumo" com região
nas linhas e mês nas colunas, já somado. Esse é exatamente o formato do
sample prompt do card ("build a pivot by region and month").

### Pivot table nativa (interativa, quando o usuário precisa filtrar depois)

Se o pedido exige especificamente que o usuário possa clicar e reconfigurar
a pivot dentro do Excel (arrastar campo, mudar agregação na hora), openpyxl
sozinho não cobre isso bem — nesse caso, a abordagem honesta é: o script
prepara o dado fonte limpo numa aba, e o usuário cria a pivot table uma vez
na interface do Excel (Inserir → Tabela Dinâmica). Diga isso explicitamente
em vez de prometer uma pivot 100% interativa via script.

## Gráficos — BarChart, LineChart, PieChart

```python
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference

wb = Workbook()
ws = wb.active
ws.append(["Região", "Vendas"])
ws.append(["Norte", 1500])
ws.append(["Sul", 2300])
ws.append(["Leste", 1800])

grafico = BarChart()
grafico.title = "Vendas por região"
grafico.x_axis.title = "Região"
grafico.y_axis.title = "Valor"

dados = Reference(ws, min_col=2, min_row=1, max_row=4)
categorias = Reference(ws, min_col=1, min_row=2, max_row=4)
grafico.add_data(dados, titles_from_data=True)
grafico.set_categories(categorias)

ws.add_chart(grafico, "D2")  # canto superior esquerdo do gráfico
wb.save("/out/grafico_vendas.xlsx")
```

## Gráfico de linha (série temporal)

```python
from openpyxl.chart import LineChart, Reference

grafico = LineChart()
grafico.title = "Vendas por mês"
dados = Reference(ws, min_col=2, min_row=1, max_row=ws.max_row)
grafico.add_data(dados, titles_from_data=True)
ws.add_chart(grafico, "E2")
```

## Gráfico de pizza (composição/proporção)

```python
from openpyxl.chart import PieChart, Reference

grafico = PieChart()
grafico.title = "Participação por região"
dados = Reference(ws, min_col=2, min_row=2, max_row=4)
categorias = Reference(ws, min_col=1, min_row=2, max_row=4)
grafico.add_data(dados)
grafico.set_categories(categorias)
ws.add_chart(grafico, "D2")
```

Use pizza só quando o total das partes faz sentido como 100% (composição) —
não use pra comparar valores absolutos crescendo no tempo, isso é gráfico de
linha/barra.

## Combinando pivot calculado + gráfico no mesmo arquivo

```python
# pega o resumo calculado da seção anterior e já anexa gráfico na mesma aba
from openpyxl import load_workbook
from openpyxl.chart import BarChart, Reference

wb = load_workbook("/out/summary.xlsx")
ws = wb["Resumo"]

grafico = BarChart()
grafico.title = "Vendas por região e mês"
linhas = ws.max_row
colunas = ws.max_column
dados = Reference(ws, min_col=2, max_col=colunas, min_row=1, max_row=linhas)
categorias = Reference(ws, min_col=1, min_row=2, max_row=linhas)
grafico.add_data(dados, titles_from_data=True)
grafico.set_categories(categorias)
ws.add_chart(grafico, f"A{linhas + 3}")  # abaixo da tabela

wb.save("/out/summary.xlsx")
```

## Armadilhas comuns que vale avisar

- Prometer pivot table totalmente interativa via openpyxl quando o pedido
  na verdade só precisa de um resumo calculado — seja claro sobre qual das
  duas abordagens está entregando.
- `Reference` com intervalo de linha/coluna errado é a causa mais comum de
  gráfico vazio ou com série errada — sempre confira `min_row`/`max_row`
  contra o tamanho real do dado (`ws.max_row`).
- Esquecer `titles_from_data=True` quando a primeira linha do intervalo é
  cabeçalho — sem isso, o cabeçalho entra como dado no gráfico.
- Sobrepor o gráfico em cima da própria tabela de dado (escolher célula de
  ancoragem que colide) — sempre posicione com folga.
