# Base de conhecimento — Jupyter notebooks

> Notebook é ferramenta de **exploração**, não de produção. A decisão mais
> importante deste documento é saber quando recomendar notebook e quando
> recomendar script `.py` — não como usar células, isso o usuário já sabe.

## Quando notebook é a ferramenta certa

- Explorar um dataset novo (entender shape, distribuição, outlier) antes de
  decidir o que o pipeline final vai fazer.
- Prototipar um gráfico/análise pontual que não vai rodar de novo.
- Ensinar/demonstrar algo passo a passo com saída visual intermediária.

## Quando NÃO é — e o que fazer em vez disso

- Lógica que vai rodar recorrente (diário/sob demanda) → extrair pra `.py` +
  agendar (cron, Airflow, o que já existir no ambiente) — notebook não é
  pipeline de produção.
- Função que vai ser testada → extrair pra módulo `.py` importável, com testes
  em `pytest` (notebook não tem teste automatizado de verdade).
- Código que outro colega/agente vai reutilizar → módulo, não notebook.

Padrão saudável: comece no notebook pra explorar, e assim que a lógica
"estabilizar", mova a função pra um `.py` em `src/` e **importe** ela de volta
no notebook (`from meu_pacote.core import gerar_relatorio`) — em vez de deixar
a lógica de verdade presa em células.

## Boas práticas dentro do notebook

```python
# célula 1 — imports e config, sempre no topo
import pandas as pd
from src.meu_pacote.core import gerar_relatorio_mensal

# célula 2 — carregar dado uma vez
df = pd.read_csv("/data/sales.csv")

# célula 3 — exploração
df.describe()
```

- Reinicie o kernel e rode tudo (`Run All`) antes de considerar o notebook
  "pronto" — célula executada fora de ordem é a causa nº 1 de notebook que
  "funciona na minha máquina" e não reproduz.
- Não deixe célula de debug (`print` solto, `df.head()` no meio) misturada com
  célula que faz parte do fluxo real — ou limpe antes de compartilhar, ou
  separe num notebook de "scratch".

## Versionamento — o problema clássico do `.ipynb`

`.ipynb` é JSON com saída embutida (inclusive imagem em base64) — diff no git
fica ilegível. Duas saídas honestas:

1. **jupytext**: mantém o notebook sincronizado com um `.py` espelho (`py:percent`
   format) — você versiona o `.py`, que dá diff limpo, e abre como notebook
   normalmente.
2. Aceitar o `.ipynb` no git só pra notebook de exploração descartável, e
   garantir que tudo que importa de verdade já foi extraído pra módulo `.py`
   (voltando ao ponto anterior).

## Rodar notebook como pipeline (quando realmente precisa)

Se notebook precisa rodar automatizado mesmo assim (parâmetro variando), use
**papermill** em vez de copiar célula pra script manualmente:

```bash
papermill analise.ipynb saida_executada.ipynb -p mes "2026-06"
```

Mas isso é exceção — a recomendação padrão continua sendo extrair pra `.py`
quando a lógica deixa de ser exploração pontual.

## Armadilhas comuns que vale avisar

- Estado de variável "fantasma" (célula deletada que ainda deixou variável na
  memória do kernel) — sempre reinicie antes de validar que o notebook
  funciona do zero.
- Caminho de arquivo absoluto da máquina de quem criou o notebook, que não
  existe na máquina de quem vai rodar depois.
- Notebook gigante (50+ células) fazendo o trabalho de um pipeline inteiro —
  sinal claro de que já passou a hora de extrair pra módulo.
