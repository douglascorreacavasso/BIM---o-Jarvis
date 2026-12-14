# Base de conhecimento — Dados: pandas e polars (ETL)

> Os dois resolvem "tabela na memória", mas com filosofias diferentes: pandas é
> o ecossistema (toda lib de ML/plot espera DataFrame pandas); polars é
> performance + API lazy, melhor pra dataset grande ou pipeline que precisa
> rodar rápido. Decisão prática em `curriculo.md`; aqui o "como fazer".

## ETL básico — exatamente o sample prompt do card

> "Read /data/sales.csv, group by month, write to /out/monthly.parquet."

### Em pandas

```python
import pandas as pd
from pathlib import Path

def gerar_relatorio_mensal(entrada: Path, saida: Path) -> None:
    df = pd.read_csv(entrada, parse_dates=["data_venda"])
    mensal = (
        df.assign(mes=df["data_venda"].dt.to_period("M"))
          .groupby("mes", as_index=False)["valor"]
          .sum()
    )
    saida.parent.mkdir(parents=True, exist_ok=True)
    mensal.to_parquet(saida, index=False)

if __name__ == "__main__":
    gerar_relatorio_mensal(Path("/data/sales.csv"), Path("/out/monthly.parquet"))
```

### A mesma coisa em polars (lazy, sem carregar tudo de uma vez)

```python
import polars as pl
from pathlib import Path

def gerar_relatorio_mensal(entrada: Path, saida: Path) -> None:
    (
        pl.scan_csv(entrada, try_parse_dates=True)
          .with_columns(pl.col("data_venda").dt.truncate("1mo").alias("mes"))
          .group_by("mes")
          .agg(pl.col("valor").sum())
          .sort("mes")
          .sink_parquet(saida)
    )
```

`scan_csv` + `sink_parquet` nunca materializam o dataset inteiro em RAM — é o
motivo de polars ganhar em dataset grande. Pra dataset que cabe tranquilo na
memória (a maioria dos casos do dia a dia), a diferença não importa tanto e
pandas continua ganhando em ecossistema/familiaridade da equipe.

## Operações centrais (lado a lado)

| Operação | pandas | polars |
| --- | --- | --- |
| Filtrar linhas | `df[df.valor > 100]` | `df.filter(pl.col("valor") > 100)` |
| Selecionar colunas | `df[["a", "b"]]` | `df.select("a", "b")` |
| Nova coluna | `df["c"] = df.a + df.b` | `df.with_columns((pl.col("a")+pl.col("b")).alias("c"))` |
| Merge/join | `df.merge(df2, on="id")` | `df.join(df2, on="id")` |
| Pivot | `df.pivot_table(...)` | `df.pivot(...)` |
| Agrupar + agregar | `df.groupby("x").agg(...)` | `df.group_by("x").agg(...)` |

## Leitura/escrita — formatos e quando usar cada um

- **CSV**: universal, mas lento e sem tipo — só usar de entrada/saída na borda
  do pipeline (interoperar com outro sistema), não como formato intermediário.
- **Parquet**: formato padrão pra qualquer etapa intermediária — colunar,
  tipado, comprimido, rápido de ler de novo. Sempre prefira a CSV quando o
  dado só circula entre etapas do seu próprio pipeline.
- **Excel (.xlsx)**: só quando o consumidor final é humano abrindo no Excel —
  nesse caso, considere se a tarefa não é melhor resolvida pelo agente Excel
  Analyst em vez de gerar planilha "às cegas" via pandas.

## Qualidade de dado — não pule isso num ETL de verdade

```python
assert df["valor"].notna().all(), "valores nulos inesperados em 'valor'"
assert (df["valor"] >= 0).all(), "valor negativo encontrado"
```

Pra pipeline que roda recorrente (não só uma vez), vale sugerir uma lib de
validação (`pandera` pra pandas, ou os `schema`/`assert` nativos do polars) —
mas só introduza essa dependência nova se o usuário topar, lembrando do
princípio "stdlib/pandas antes de nova dependência".

## Performance — antes de trocar de ferramenta, otimize o básico

- Tipo de coluna errado é a causa nº 1 de pandas "lento": `category` em vez de
  `object` pra coluna com poucos valores distintos repetidos.
- Evite `apply` com função Python pura em coluna grande — quase sempre dá pra
  vetorizar (`df.a + df.b` em vez de `df.apply(lambda r: r.a + r.b, axis=1)`).
- Só migre o pipeline inteiro pra polars depois de confirmar que o gargalo é
  mesmo volume de dado, não código não-vetorizado.

## Armadilhas comuns que vale avisar

- `SettingWithCopyWarning` no pandas — geralmente sinal de encadear
  fatiamento (`df[df.x>0]["y"] = ...`); use `.loc` ou `.copy()` explícito.
- Esquecer `parse_dates`/`try_parse_dates` e a coluna de data virar string —
  qualquer operação de data depois quebra silenciosamente.
- Comparar float com `==` direto (`df.valor == 10.0`) — usar tolerância
  (`np.isclose`) quando o valor vem de cálculo, não de leitura direta.
