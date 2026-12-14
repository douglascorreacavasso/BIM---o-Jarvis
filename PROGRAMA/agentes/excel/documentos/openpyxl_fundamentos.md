# Base de conhecimento — openpyxl fundamentos

> Em 2026: openpyxl está estável na série 3.1.x (3.1.5), é a biblioteca de
> referência em Python pra ler/escrever `.xlsx`/`.xlsm` — sem concorrente
> real nessa função específica. Suporta Python 3.8+. `Pillow` é necessário
> só se for inserir imagem na planilha.

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install openpyxl
```

## Ler uma planilha existente — preservando o que já existe

```python
from openpyxl import load_workbook

# data_only=True: pega o ÚLTIMO VALOR calculado pelo Excel, não a fórmula em si
# data_only=False (padrão): pega a fórmula como texto ("=SOMA(A1:A10)")
wb = load_workbook("/data/vendas.xlsx", data_only=True)
ws = wb["Vendas"]  # ou wb.active pra primeira aba

for linha in ws.iter_rows(min_row=2, values_only=True):  # pula cabeçalho
    print(linha)
```

**Cuidado importante:** `data_only=True` só funciona se o arquivo já foi
salvo pelo Excel de verdade com o cálculo feito — se o arquivo foi gerado só
por script sem nunca abrir no Excel, a célula com fórmula aparece como
`None` em `data_only=True`, porque nunca houve cálculo cacheado.

## Backup antes de qualquer edição destrutiva (sempre, sem exceção)

```python
import shutil
from pathlib import Path
from datetime import datetime

def fazer_backup(caminho: Path) -> Path:
    selo = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = caminho.with_stem(f"{caminho.stem}_backup_{selo}")
    shutil.copy2(caminho, destino)
    return destino

caminho_original = Path("/data/vendas.xlsx")
fazer_backup(caminho_original)
# só depois do backup, segue com a edição
```

## Editar preservando formatação — abrir, não recriar do zero

```python
from openpyxl import load_workbook

wb = load_workbook("/data/vendas.xlsx")  # mantém estilo, largura, formatação condicional
ws = wb["Vendas"]

ws["D1"] = "Total com desconto"
for linha in range(2, ws.max_row + 1):
    valor = ws.cell(row=linha, column=2).value
    ws.cell(row=linha, column=4).value = valor * 0.9 if valor else None

wb.save("/data/vendas.xlsx")  # ou um novo nome, se preferir não sobrescrever
```

Usar `Workbook()` novo e copiar dado célula por célula **perde** formatação
condicional, largura de coluna customizada, e estilo já presente — só crie
workbook do zero quando o pedido é gerar uma planilha nova, não editar uma
existente.

## Estilo de célula — fonte, cor, borda

```python
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

ws["A1"].font = Font(bold=True, size=12, color="FFFFFF")
ws["A1"].fill = PatternFill(start_color="4472C4", fill_type="solid")
ws["A1"].alignment = Alignment(horizontal="center")

borda_fina = Side(style="thin", color="000000")
ws["A1"].border = Border(left=borda_fina, right=borda_fina, top=borda_fina, bottom=borda_fina)
```

## Formato numérico (moeda, percentual, data)

```python
ws["B2"].number_format = "R$ #,##0.00"      # moeda BRL
ws["C2"].number_format = "0.00%"             # percentual
ws["D2"].number_format = "DD/MM/YYYY"        # data BR
```

## Largura de coluna e congelar painel

```python
ws.column_dimensions["A"].width = 20
ws.freeze_panes = "A2"  # congela cabeçalho ao rolar
```

## Múltiplas abas

```python
from openpyxl import Workbook

wb = Workbook()
ws1 = wb.active
ws1.title = "Resumo"
ws2 = wb.create_sheet("Detalhe")  # nova aba
wb.save("/out/relatorio.xlsx")
```

## Lendo com pandas (quando o objetivo é análise, não edição de formatação)

Se o pedido é puramente analítico (agregar, calcular, sem se importar com
estilo visual do arquivo), pandas com engine openpyxl é mais direto:

```python
import pandas as pd

df = pd.read_excel("/data/vendas.xlsx", sheet_name="Vendas", engine="openpyxl")
```

Use openpyxl puro quando o pedido envolve **preservar ou criar** formatação,
fórmula nativa, gráfico ou pivot table — isso pandas não faz. Se o pedido
cruzar pra pipeline de dado maior fora do Excel, considere chamar o
**Python Coder**.

## Modo somente leitura / somente escrita (arquivos grandes)

```python
# leitura — usa muito menos memória, mais rápido, mas sem acesso a gráfico/imagem
wb = load_workbook("/data/grande.xlsx", read_only=True)

# escrita — pra gerar planilha enorme sem estourar RAM
from openpyxl import Workbook
wb = Workbook(write_only=True)
ws = wb.create_sheet()
for linha in dados_grandes:
    ws.append(linha)
wb.save("/out/grande.xlsx")
```

## Armadilhas comuns que vale avisar

- Recriar workbook do zero quando o pedido era só editar — perde formatação
  e qualquer coisa que já estava na planilha original.
- Esquecer backup antes de sobrescrever o arquivo original — sempre crie
  cópia primeiro, mesmo que o usuário não tenha pedido explicitamente.
- Confundir `data_only=True` com "openpyxl recalcula a fórmula" — ele não
  recalcula, só lê o que já estava em cache.
- Não tratar célula vazia (`None`) antes de fazer operação matemática —
  `valor * 0.9` quebra se `valor` for `None`.
- Esquecer `keep_vba=True` ao abrir um `.xlsm` que tem macro e precisa
  preservar ela depois de editar (`load_workbook(caminho, keep_vba=True)`).
