# Base de conhecimento — Scripts e fundamentos (stdlib)

> Referência: Python 3.12/3.13 como padrão de produção; 3.14 mencionado quando
> relevante (t-strings, `concurrent.interpreters`). Esta é a base que resolve a
> maioria dos pedidos de "script rápido" sem precisar de dependência nova.

## Setup de projeto padrão

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -U pip
```

```
meu_script/
  .venv/                 # nunca commitar
  src/
    meu_script/
      __init__.py
      core.py
  tests/
    test_core.py
  requirements.txt        # ou pyproject.toml
  README.md
```

Pra script único e pequeno, não force essa estrutura toda — um `script.py` +
`requirements.txt` já basta. Estrutura completa é pra algo que vai crescer.

## Type hints — o padrão, não o extra

```python
from pathlib import Path

def contar_linhas(caminho: Path) -> int:
    with caminho.open(encoding="utf-8") as f:
        return sum(1 for _ in f)
```

Use `|` em vez de `Optional`/`Union` (sintaxe moderna, PEP 604):

```python
def buscar_usuario(id: int) -> dict[str, str] | None:
    ...
```

Pra estrutura de dado simples, `dataclass` em vez de dict solto ou classe
manual com `__init__` repetitivo:

```python
from dataclasses import dataclass

@dataclass
class Pedido:
    id: int
    valor: float
    status: str = "pendente"
```

## pathlib em vez de os.path

```python
from pathlib import Path

base = Path("/data")
arquivos_csv = list(base.glob("*.csv"))
destino = base / "out" / "resultado.parquet"
destino.parent.mkdir(parents=True, exist_ok=True)
```

## Logging em vez de print em qualquer coisa que não seja script descartável

```python
import logging

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)

log.info("processando %s arquivos", len(arquivos_csv))
```

## CLI simples — argparse (stdlib) vs click/typer (dependência)

Pra CLI com poucas opções, `argparse` da stdlib já resolve:

```python
import argparse

def main() -> None:
    parser = argparse.ArgumentParser(description="Processa vendas mensais")
    parser.add_argument("entrada", type=Path)
    parser.add_argument("--saida", type=Path, default=Path("out"))
    args = parser.parse_args()
    ...

if __name__ == "__main__":
    main()
```

Só sugira **typer** (mais ergonômico, usa os type hints direto) se a CLI tiver
muitos subcomandos/opções e o usuário não tiver restrição de dependências.

## Concorrência — quando usar o quê

| Situação | Ferramenta |
| --- | --- |
| Muitas chamadas de rede/IO esperando resposta | `asyncio` + `httpx`/`aiohttp` |
| Muito processamento de CPU (cálculo pesado) | `multiprocessing` (contorna o GIL) |
| Poucas tarefas, simples, IO-bound | `concurrent.futures.ThreadPoolExecutor` |

Não sugira `threading` puro pra CPU-bound — o GIL não ajuda nesse caso (a
menos que o usuário já esteja num build free-threading experimental do 3.13+,
o que vale mencionar como nota, não como recomendação padrão ainda).

## Packaging básico (quando o script virou uma lib reaproveitável)

```toml
# pyproject.toml
[project]
name = "meu-pacote"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = ["pandas>=2.2"]
```

`pip install -e .` pra desenvolvimento local editável.

## Armadilhas comuns que vale avisar

- Mutável como valor default de argumento (`def f(lista=[])`) — usar `None` +
  criar dentro da função.
- Abrir arquivo sem `with` (`open(...)` sem context manager) — vaza handle.
- Ignorar `encoding="utf-8"` explícito ao abrir arquivo — em Windows o default
  pode não ser UTF-8 e quebrar acento.
