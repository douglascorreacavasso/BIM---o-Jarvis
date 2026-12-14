# Base de conhecimento — ML: scikit-learn e pytorch

> scikit-learn pra modelo clássico em dado tabular (a maioria dos casos reais
> de negócio). pytorch pra deep learning (imagem, texto, sequência) — mais
> cerimônia, só vale o custo quando o problema realmente precisa.

## Quando usar qual

| Situação | Ferramenta |
| --- | --- |
| Dado tabular, dataset pequeno/médio (até centenas de milhares de linhas) | scikit-learn |
| Precisa de interpretabilidade (importância de feature, árvore visível) | scikit-learn |
| Imagem, áudio, texto livre, sequência longa | pytorch (deep learning) |
| Dataset gigante, ou já tem GPU disponível e o ganho compensa o setup | pytorch |

## Pipeline scikit-learn — do dado bruto ao modelo avaliado

```python
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestClassifier
import pandas as pd

df = pd.read_parquet("/out/dataset.parquet")
X = df.drop(columns=["target"])
y = df["target"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

pipeline = Pipeline([
    ("scaler", StandardScaler()),
    ("modelo", RandomForestClassifier(n_estimators=200, random_state=42)),
])

pipeline.fit(X_train, y_train)
print("Acurácia teste:", pipeline.score(X_test, y_test))

scores = cross_val_score(pipeline, X_train, y_train, cv=5)
print("CV média:", scores.mean(), "+-", scores.std())
```

`Pipeline` não é só conveniência — garante que o `StandardScaler` é ajustado
só no treino e aplicado (sem re-ajustar) no teste, evitando vazamento de dado.

`random_state` fixo em tudo que tem aleatoriedade — sem isso o resultado não é
reproduzível entre execuções, e isso importa pra comparar experimentos.

## Avaliação — não pare na acurácia

```python
from sklearn.metrics import classification_report, confusion_matrix

y_pred = pipeline.predict(X_test)
print(classification_report(y_test, y_pred))
print(confusion_matrix(y_test, y_pred))
```

Em dataset desbalanceado, acurácia sozinha mente — sempre mostre
precision/recall/f1 por classe, não só o número agregado.

## pytorch — loop de treino básico

```python
import torch
from torch import nn

class ModeloSimples(nn.Module):
    def __init__(self, n_features: int) -> None:
        super().__init__()
        self.camadas = nn.Sequential(
            nn.Linear(n_features, 64), nn.ReLU(),
            nn.Linear(64, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.camadas(x)

modelo = ModeloSimples(n_features=10)
otimizador = torch.optim.Adam(modelo.parameters(), lr=1e-3)
perda_fn = nn.MSELoss()

for epoca in range(50):
    otimizador.zero_grad()
    pred = modelo(X_treino_tensor)
    perda = perda_fn(pred, y_treino_tensor)
    perda.backward()
    otimizador.step()
```

Sempre cheque `torch.cuda.is_available()` antes de assumir GPU, e mande
modelo/tensores pro mesmo `device` (`.to(device)`) — erro mais comum de quem
está começando é tensor na CPU e modelo na GPU (ou vice-versa).

## Honestidade sobre treino local

Em GPU local de ~16 GB (o hardware do guia JARVIS), dá pra treinar modelo
pequeno/médio (fine-tuning leve, redes pequenas, batch reduzido) — não dá pra
treinar do zero um modelo grande de linguagem ou visão de produção nessa
máquina. Quando o pedido for ambicioso demais pro hardware disponível, diga
isso claramente em vez de fingir que vai rodar liso.

## Experiment tracking — quando o projeto cresce

Pra mais de uns 3-4 experimentos comparados manualmente, vale registrar
parâmetro + métrica de cada rodada (mesmo que só num CSV/JSON simples antes de
introduzir uma lib nova como MLflow) — decisão de pipar nova dependência segue
o mesmo princípio do system prompt central.

## Armadilhas comuns que vale avisar

- Ajustar (`fit`) o `StandardScaler`/encoder no dataset inteiro antes de
  separar treino/teste — vazamento de dado, infla a métrica de validação.
- Usar acurácia como única métrica em classificação desbalanceada.
- Comparar modelos sem fixar seed/`random_state` — diferença pode ser ruído,
  não melhoria real.
