# Base de conhecimento — Testes com pytest

> Convenção: arquivos `test_*.py` ou `*_test.py`, funções `test_*`. Sem
> precisar de classe (`unittest.TestCase` não é necessário em projeto novo).

## Estrutura básica

```
projeto/
  src/meu_pacote/core.py
  tests/
    test_core.py
  pyproject.toml      # [tool.pytest.ini_options]
```

```python
# tests/test_core.py
from meu_pacote.core import somar

def test_somar_dois_positivos():
    assert somar(2, 3) == 5

def test_somar_com_negativo():
    assert somar(-1, 1) == 0
```

Rodar: `pytest` (ou `pytest -v` pra ver nome de cada teste).

## Fixtures — setup reutilizável sem repetir código

```python
import pytest

@pytest.fixture
def cliente_api():
    from fastapi.testclient import TestClient
    from main import app
    return TestClient(app)

def test_predict_ok(cliente_api):
    resposta = cliente_api.post("/predict", json={"feature_1": 1.0, "feature_2": 2.0})
    assert resposta.status_code == 200
```

Fixture com `scope="module"` ou `"session"` quando o setup é caro (ex.: subir
um banco de teste) e pode ser reaproveitado entre vários testes.

## Parametrize — um teste, vários casos

```python
import pytest

@pytest.mark.parametrize(
    "a, b, esperado",
    [(2, 3, 5), (-1, 1, 0), (0, 0, 0)],
)
def test_somar(a, b, esperado):
    assert somar(a, b) == esperado
```

Prefira isso a copiar/colar `test_caso_1`, `test_caso_2`, `test_caso_3`.

## Mocking — isolar dependência externa (rede, tempo, banco)

```python
def test_busca_cotacao(monkeypatch):
    def fake_get(url):
        class R:
            def json(self): return {"valor": 5.42}
        return R()

    monkeypatch.setattr("meu_pacote.core.requests.get", fake_get)
    assert buscar_cotacao() == 5.42
```

Teste não deve depender de rede de verdade, relógio real (`datetime.now()`
sem controle) ou ordem de execução de outro teste.

## Coverage — saber o que não está testado

```bash
pip install pytest-cov
pytest --cov=src --cov-report=term-missing
```

Use coverage pra achar lacuna, não como meta de vaidade ("100% de coverage")
— testar getter trivial só pra subir número não vale o tempo.

## Configuração central (evita repetir flag em todo `pytest` chamado)

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-v --strict-markers"
```

## O que testar primeiro, quando o tempo é curto

1. Lógica de negócio pura (cálculo, transformação) — barato de testar, alto
   valor.
2. Casos de borda (lista vazia, valor zero/negativo, string vazia).
3. Contrato de API (status code, formato do JSON) — não o conteúdo de cada
   campo se já tem teste de unidade na função que gera esse campo.

Não force teste pra script de uso único que roda e descarta — siga o princípio
do system prompt: "teste quando relevante", não "teste em tudo sempre".

## Armadilhas comuns que vale avisar

- Teste que depende de ordem de execução (estado compartilhado entre testes
  sem fixture isolando) — pytest não garante ordem, isso vai quebrar um dia.
- Assert genérico demais (`assert resposta`) em vez de checar o valor exato
  esperado — passa mesmo quando o resultado está errado.
- Misturar teste de integração pesado (sobe banco real) no mesmo arquivo dos
  testes unitários rápidos — separe em `tests/unit/` e `tests/integration/`.
