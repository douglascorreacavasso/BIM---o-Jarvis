# Base de conhecimento — FastAPI

> Sempre Pydantic v2 (sintaxe atual). `async def` só quando a função faz IO
> que realmente se beneficia de async (chamada de rede/DB assíncrona); função
> que só faz cálculo em memória pode ser `def` normal — FastAPI lida com os
> dois sem problema, não force `async` por hábito.

## Serviço mínimo — exatamente o sample prompt do card

> "Build a tiny API with /predict that takes a JSON payload and returns a JSON
> response."

```python
# main.py
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Predict Service")

class EntradaPredict(BaseModel):
    feature_1: float
    feature_2: float

class SaidaPredict(BaseModel):
    resultado: float

@app.post("/predict", response_model=SaidaPredict)
def predict(payload: EntradaPredict) -> SaidaPredict:
    resultado = payload.feature_1 * 0.7 + payload.feature_2 * 0.3
    return SaidaPredict(resultado=resultado)
```

Rodar:

```bash
uvicorn main:app --reload
```

`response_model` não é decoração — é o que garante que a API documenta e
valida a *saída*, não só a entrada.

## Estrutura de projeto pra serviço que vai crescer

```
servico/
  app/
    __init__.py
    main.py          # cria o FastAPI(), inclui routers
    routers/
      predict.py
    models.py        # Pydantic models compartilhados
    dependencies.py  # Depends() reutilizáveis (ex.: auth, conexão de DB)
  tests/
    test_predict.py
  requirements.txt
```

## Dependency Injection (`Depends`) — pra recurso compartilhado

```python
from fastapi import Depends

def get_modelo_carregado():
    return modelo_global  # carregado uma vez no startup

@app.post("/predict")
def predict(payload: EntradaPredict, modelo = Depends(get_modelo_carregado)):
    ...
```

Use `Depends` pra conexão de banco, modelo de ML carregado, config — não
recarregue recurso pesado dentro da função do endpoint a cada chamada.

## Tratamento de erro

```python
from fastapi import HTTPException

@app.post("/predict")
def predict(payload: EntradaPredict) -> SaidaPredict:
    if payload.feature_1 < 0:
        raise HTTPException(status_code=422, detail="feature_1 não pode ser negativo")
    ...
```

Deixe o Pydantic validar formato/tipo (ele já devolve 422 automático); use
`HTTPException` pra regra de negócio que a validação de tipo não cobre.

## Testando a API (liga direto com `testes_pytest.md`)

```python
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_predict_retorna_200():
    resposta = client.post("/predict", json={"feature_1": 1.0, "feature_2": 2.0})
    assert resposta.status_code == 200
    assert resposta.json()["resultado"] == 1.3
```

`TestClient` não precisa de servidor rodando — testa direto contra a app.

## Quando NÃO é FastAPI

- Tarefa roda uma vez e termina (script ETL, treino de modelo pontual) — não
  embrulhe isso em endpoint só porque "parece mais profissional".
- Comunicação é só entre processos na mesma máquina sem precisar de HTTP —
  considere fila/IPC mais simples antes de montar um serviço web.

## Armadilhas comuns que vale avisar

- Carregar modelo/conexão pesada dentro da função do endpoint em vez de no
  startup (`@app.on_event("startup")` ou `lifespan`) — reprocessa a cada
  request.
- Misturar lógica de negócio dentro do router em vez de extrair pra função
  testável separada — dificulta testar sem subir a API inteira.
- Esquecer `response_model`/tipo de retorno — perde validação e documentação
  automática (Swagger em `/docs`) da saída.
