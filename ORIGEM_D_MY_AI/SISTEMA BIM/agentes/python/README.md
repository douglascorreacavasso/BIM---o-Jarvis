# Agente Python Coder — pacote completo

Mesmo formato do **Game Forge**: em vez de inflar a única frase de
`systemPromptPreview` do card, montei um agente real, seguindo a arquitetura
do guia JARVIS Local v2 (núcleo fixo curto + conhecimento profundo por área em
`documentos/`, recuperado por RAG, mais um pipeline de debate pra decisões
importantes).

## O que tem aqui

```
agente-python-coder/
  system_prompt.md            <- núcleo fixo (princípios do card: venv, type
                                  hints, testes, stdlib antes de dependência
                                  nova; árvore de decisão de ferramenta;
                                  formato de resposta; modo debate; memória)
  documentos/
    scripts_stdlib.md         <- venv, type hints, pathlib, CLI, packaging
    dados_pandas_polars.md    <- ETL, pandas, polars, leitura/escrita
    fastapi.md                <- serviços HTTP, Pydantic v2, testes de API
    testes_pytest.md          <- fixtures, parametrize, mocking, coverage
    ml_sklearn_pytorch.md     <- scikit-learn, pytorch, quando usar GPU
    jupyter.md                <- quando notebook é a ferramenta certa
    curriculo.md              <- árvore de decisão + catálogo de prompts
  exemplos_treino.jsonl       <- 11 exemplos seed (instruction/output)
  debate_python.py            <- pipeline Construtor x Crítico
```

## Por que separado assim

codellama:34b local também tem contexto limitado de verdade — empilhar pandas
+ polars + FastAPI + pytest + scikit-learn + pytorch + Jupyter inteiros num
único system prompt seria o mesmo erro que já evitei no Game Forge. O núcleo
fica pequeno; cada área entra só quando a pergunta precisa dela, via `#nome`
no Open WebUI.

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/python.md` (o caminho que o
   launch command do card já usa: `bim agent python --model codellama:34b
   --system ~/.bim/agents/python.md`) — ou pra
   `/agentes/python/system_prompt.md` se for seguir a estrutura de pastas do
   guia JARVIS.
2. No Open WebUI: **Workspace → Knowledge**, uma base por arquivo de
   `documentos/` (base `fastapi`, base `pandas-polars`...). Anexe com
   `#fastapi`, `#testes-pytest`, etc. na conversa.
3. `exemplos_treino.jsonl` entra junto da memória/correções aprovadas do
   agente (seção 6.2/13.2 do guia) — matéria-prima pro QLoRA semanal.
4. `debate_python.py`: `construir(pergunta)` no dia a dia, `debater(pergunta)`
   só pra decisão importante (pandas vs polars num pipeline grande,
   arquitetura de serviço novo) ou pedido explícito do usuário.

## Se quiser refletir isso no card do BIM v2 (`src/lib/agents.tsx`)

```tsx
systemPromptPreview:
  'Especialista no ecossistema Python completo: stdlib, pandas/polars, ' +
  'FastAPI, pytest, scikit-learn/pytorch, Jupyter. Sistema completo em ' +
  '~/.bim/agents/python.md + bases por área em documentos/ (RAG) + modo ' +
  'debate para decisões de arquitetura/performance.',
samples: [
  { label: 'ETL pipeline', prompt: 'Read /data/sales.csv, group by month, write to /out/monthly.parquet.' },
  { label: 'FastAPI service', prompt: 'Build a tiny API with /predict that takes a JSON payload and returns a JSON response.' },
  { label: 'Testes pytest', prompt: 'Minha função de cálculo de frete não tem teste nenhum, quero cobrir os casos de borda.' },
  { label: 'ML clássico', prompt: 'Tenho um dataset de churn, quero um classificador simples com scikit-learn.' },
],
```

## Limites honestos

- O card diz Python 3.11; o ecossistema em 2026 já roda confortável em
  3.12/3.13, com 3.14 sendo o mais recente — `documentos/scripts_stdlib.md`
  já reflete isso, não fica preso no 3.11 do card original.
- Pydantic v2 é o padrão assumido — se o projeto do usuário ainda está em v1,
  isso muda boa parte da sintaxe de `fastapi.md`.
- Treino de deep learning pesado em GPU local de ~16GB tem limite real —
  `ml_sklearn_pytorch.md` é direto sobre isso, sem prometer o que o hardware
  não entrega.
- Pin de versão em `requirements.txt` é regra do system prompt, mas ainda
  assim vale revisar de tempos em tempos — `pandas`, `polars`, `pydantic` e
  `scikit-learn` lançam versão nova com frequência.
