# Agente-Revisor-Qualidade — pacote completo

Componente transversal do conjunto BIM v2 / ARCH-NEURAL. Segundo o próprio
material que originou esta lista, é "o coração do sistema" — a única peça
que garante evolução contínua em vez de cada agente gerador ficar
estagnado na mesma qualidade semana após semana.

## O que tem aqui

```
agente-revisor-qualidade/
  system_prompt.md                       <- núcleo fixo (identidade,
                                             princípios, modo híbrido por
                                             padrão, formato de relatório)
  documentos/
    identificacao_de_padrao.md           <- critério de volume OU
                                             recorrência pra distinguir
                                             fraqueza sistemática de ruído
    formulacao_de_desafio.md             <- os 4 componentes obrigatórios
                                             de um desafio executável, com
                                             exemplos vago vs aceitável
    metricas_semanais.md                 <- taxa de aprovação, iterações
                                             médias, como declarar platô/
                                             regressão sem suavizar
  exemplos_treino.jsonl                  <- 5 exemplos seed (formato
                                             decisão/justificativa, já que
                                             este agente não gera conteúdo
                                             técnico como os outros)
  revisor_qualidade.py                   <- leitura dos logs do
                                             Orquestrador-Geral, cálculo
                                             agregado de métrica, montagem
                                             do JSON que alimenta o
                                             relatório em linguagem natural
```

Sem `debate_*.py` neste pacote — assim como o Validador-Visual e o
Orquestrador-Geral, este componente não tem um "Construtor" próprio pra
debater (sua saída já é uma forma de análise/crítica). A seção 7 do
`system_prompt.md` descreve quando vale buscar uma segunda opinião
(Agente-Arquiteto/Orion), mas isso não é um pipeline de debate formal.

## Por que o formato de `exemplos_treino.jsonl` é diferente aqui

Os agentes geradores do conjunto (Python Coder, Agente-Produto-Blender
etc.) têm exemplos no formato `instruction/input/output` puro, porque a
saída deles é conteúdo técnico direto. Este agente produz **decisão com
justificativa** — por isso os exemplos aqui têm um campo extra
`tipo_decisao` que categoriza se é uma decisão de identificação de padrão,
formulação de desafio, ou leitura de métrica, facilitando calibrar cada
tipo de julgamento separadamente no treino futuro.

## Como este componente se encaixa no ciclo completo

```
Orquestrador-Geral executa tarefas durante a semana
        │
        v
Loga feedback em /feedback/ a cada iteração (aprovado ou não, com crítica)
        │
        v
Agente-Revisor-Qualidade (este pacote) roda na sexta-feira:
  1. revisor_qualidade.py lê os logs, calcula métricas, identifica
     candidatos a fraqueza sistemática (critério de volume/recorrência)
  2. O LLM (orientado por system_prompt.md) usa esse JSON agregado pra
     escrever o relatório em linguagem natural e formular 3-5 desafios
     executáveis
  3. Usuário revisa/aprova no modo híbrido (padrão) — ou os desafios vão
     direto se configurado pro modo totalmente automático
        │
        v
Agente-Self-Trainer (próximo pacote da lista) executa os desafios
aprovados, valida o resultado, e dispara fine-tune quando há volume
suficiente de exemplo aprovado
```

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/revisor_qualidade.md`, ou
   `/agentes/revisor-qualidade/system_prompt.md` se seguir a estrutura do
   guia JARVIS Local v2.
2. Copie a pasta `documentos/` pro mesmo diretório — são os critérios que
   o LLM consulta via RAG antes de classificar padrão/formular desafio.
3. Copie `revisor_qualidade.py` pra onde seu setup roda scripts/Functions
   agendados. Configure pra rodar automaticamente toda sexta-feira (cron,
   ou o agendador que seu setup BIM v2 já usa).
4. Confirme que os caminhos `/feedback/`, `/padroes_aprovados/` batem com
   o que o Orquestrador-Geral está de fato gravando — este componente
   depende inteiramente da qualidade desses logs (ver limites honestos).
5. Ajuste `LIMITE_VOLUME_PADRAO` e `LIMITE_SEMANAS_RECORRENCIA` no script
   se 3 ocorrências/2 semanas não fizer sentido pro seu volume real de
   uso (ex. se você produz poucas cenas por semana, talvez precise baixar
   o limite de volume e confiar mais em recorrência).

## Limites honestos

- A qualidade da análise deste agente depende inteiramente da qualidade
  do log produzido pelo Orquestrador-Geral e pelo Validador-Visual — se
  uma informação relevante não foi logada, não há como recuperar depois.
- O agrupamento de "mesmo tipo de problema" em `revisor_qualidade.py` está
  simplificado (corte de string) — numa integração real, vale usar o
  próprio LLM do Revisor-Qualidade pra agrupar por causa raiz de forma
  mais robusta, conforme a seção de agrupamento em
  `identificacao_de_padrao.md`.
- Com volume baixo de outputs na semana, qualquer métrica calculada tem
  confiança estatística menor — o agente foi instruído a mencionar isso
  explicitamente, não a apresentar todo número com a mesma confiança.
- Este agente não sabe se um desafio vai funcionar até o Agente-Self-
  Trainer executar e o ciclo de validação confirmar — trate cada desafio
  como hipótese, não solução garantida.
