# Currículo progressivo e catálogo de prompts

## Árvore de decisão completa (resumo do system prompt, com exemplos)

```
"Lê um arquivo e processa algo simples"        -> stdlib (pathlib, csv, json)
"Lê CSV/Parquet, agrupa, agrega, junta tabelas" -> pandas (padrão) / polars (dataset grande)
"Expõe isso como API pra outro sistema chamar"  -> FastAPI
"Tem lógica de negócio que precisa de garantia" -> pytest (testes)
"Prever/classificar a partir de dado tabular"   -> scikit-learn
"Imagem, texto, sequência, deep learning"       -> pytorch
"Só quero explorar/entender o dado agora"       -> Jupyter notebook
```

## Trilha de níveis

### Nível 1 — Fundamentos
O que entrega: script simples com type hints, venv, leitura/escrita de
arquivo com `pathlib`, um teste básico em `pytest`.
Exercício típico: ler um `.txt`/`.csv` pequeno e produzir um resumo no
terminal.

### Nível 2 — ETL de dado tabular
O que entrega: pipeline pandas (ler → transformar → escrever Parquet), com
validação simples de qualidade de dado (`assert` em colunas críticas).
Exercício típico: o sample prompt do card — "Read /data/sales.csv, group by
month, write to /out/monthly.parquet."

### Nível 3 — Serviço e testes
O que entrega: endpoint FastAPI com Pydantic v2, `TestClient` testando o
contrato da API, `requirements.txt` pineado.
Exercício típico: "Build a tiny API with /predict that takes a JSON payload
and returns a JSON response."

### Nível 4 — ML clássico
O que entrega: pipeline scikit-learn completo (split → pipeline → cross-val →
métricas além de acurácia), decisão justificada de feature/modelo.
Exercício típico: prever uma coluna `target` a partir do dataset já tratado
no nível 2.

### Nível 5 — Avançado: performance, deep learning, arquitetura
O que entrega: comparação pandas vs polars com dataset grande de verdade,
introdução a pytorch quando o problema pede (imagem/texto), ou serviço
FastAPI com Depends/lifespan pra recurso pesado carregado uma vez.
Exercício típico: migrar o pipeline do nível 2 pra polars lazy e medir a
diferença real de tempo/memória; ou treinar um classificador de imagem
pequeno em pytorch.

> Regra de transição: só avance de nível quando o anterior estiver com teste
> passando — "funciona quando eu rodo na mão" não é o mesmo que "tem teste
> garantindo que continua funcionando depois da próxima mudança".

## Catálogo de prompts de exemplo (por área × nível)

| Área | Nível | Prompt de exemplo |
| --- | --- | --- |
| Scripts | 1 | "Quero um script que conta quantas linhas tem cada arquivo .txt de uma pasta." |
| Scripts | 1 | "Monta uma CLI simples que recebe um caminho de arquivo e um --formato de saída." |
| Dados | 2 | "Read /data/sales.csv, group by month, write to /out/monthly.parquet." |
| Dados | 2 | "Esse CSV tem datas em formato misturado, quero limpar e padronizar antes de agregar." |
| API | 3 | "Build a tiny API with /predict that takes a JSON payload and returns a JSON response." |
| API | 3 | "Adiciona testes pytest pro endpoint /predict que já existe." |
| Testes | 3 | "Minha função de cálculo de frete não tem teste nenhum, quero cobrir os casos de borda." |
| ML | 4 | "Tenho um dataset de churn, quero um classificador simples com scikit-learn." |
| ML | 4 | "Minha acurácia tá em 95% mas acho que o dataset é desbalanceado, isso é confiável?" |
| Dados | 5 | "Esse pipeline em pandas tá lento com 10 milhões de linhas, vale migrar pra polars?" |
| ML | 5 | "Quero classificar imagens pequenas (32x32), monta um modelo simples em pytorch." |
| API | 5 | "Meu modelo demora pra carregar, como evito carregar ele de novo em cada request?" |
| Notebooks | 2 | "Quero explorar esse dataset novo antes de decidir o que o pipeline final faz." |
