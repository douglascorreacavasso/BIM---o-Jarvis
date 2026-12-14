# Agente Excel Analyst — pacote completo

Isto substitui a "mini pré-configuração" superficial do card do BIM v2 (só uma
frase de system prompt + 2 samples) por um agente real, montado seguindo a
própria arquitetura do seu guia **JARVIS Local v2**: system prompt curto e fixo
+ conhecimento profundo em bases separadas, recuperadas por RAG, mais um
pipeline de debate entre modelos pra decisões importantes de abordagem.

## O que tem aqui

```
agente-excel-analyst/
  system_prompt.md              <- núcleo fixo (identidade, dois modos —
                                    ensino e produtividade —, árvore de
                                    decisão de abordagem, formato de
                                    resposta, protocolo de debate, memória)
                                    — SEMPRE carregado
  documentos/
    openpyxl_fundamentos.md     <- ler/escrever, formatação, backup,
                                    preservação de estilo
    formulas_excel.md           <- SOMASE/PROCX, fórmulas matriciais,
                                    validação com exemplo numérico
    pivot_e_graficos.md         <- tabelas pivot e gráficos via openpyxl
    vba_macros.md               <- VBA só quando pedido explicitamente,
                                    com avisos de segurança
    curriculo.md                <- níveis 1→4, árvore de decisão completa,
                                    catálogo de prompts por área×nível
  exemplos_treino.jsonl         <- 13 exemplos seed (instruction/input/output,
                                    formato Alpaca/Unsloth) pra já alimentar
                                    memória e o futuro treino semanal (Fase 8)
  debate_excel.py               <- pipeline de debate Construtor x Crítico,
                                    adaptado da seção 7.1 do guia pro
                                    Excel Analyst
```

## Os dois modos (igual ao Python Coder e ao JS/TS Builder)

O card original descrevia o Excel Analyst como ferramenta de produtividade
("Open /data/sales.xlsx, build a pivot..."), mas você pediu que ele também
**ensine** em português. O `system_prompt.md` define os dois modos e a regra
de quando usar cada (seção 1):

- **Produtividade** — pedido vem como especificação direta ("limpa essa
  planilha e remove duplicado"): resposta direta, sem fatiar em aula.
- **Ensino** — pedido tem sinal de aprendizado ("como eu faço...", "por que
  minha fórmula não funciona...", "quero entender..."): explica antes do
  código/fórmula, passo a passo numerado, incrementalmente.

## A diferença mais importante deste agente (vs os outros do conjunto)

Excel trabalha com **arquivo que já existe e tem dono** — diferente de gerar
um script novo do zero. Por isso o `system_prompt.md` tem dois princípios
que não existem nos outros agentes do conjunto (seção 2):

- **Backup obrigatório antes de qualquer edição destrutiva** — sempre
  explícito na resposta, nunca silencioso.
- **Preservação de formatação** — abrir com `load_workbook()` em vez de
  recriar workbook do zero, sempre que o pedido for editar (não criar) uma
  planilha.

E VBA é tratado como **exceção pedida**, não como primeira sugestão —
openpyxl resolve a maioria dos pedidos de forma mais portátil e auditável.

## Por que separado assim (e não um system prompt gigante)

O llama3.1:70b roda local, com contexto limitado de verdade. Colocar
openpyxl + fórmulas + pivot/gráficos + VBA inteiros num único system prompt
era exatamente o tipo de coisa que seu próprio guia já resolveu pra memória
geral na Fase 3: o banco (aqui, `documentos/`) é o que não tem limite, e a
busca (RAG, via `#nome` no Open WebUI) traz só o que importa pra pergunta
atual. O `system_prompt.md` fica pequeno de propósito — é o que precisa
estar sempre presente.

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/excel.md` (é exatamente o
   caminho que o launch command do card já usa: `bim agent excel --model
   llama3.1:70b --system ~/.bim/agents/excel.md`) — ou pra
   `/agentes/excel/system_prompt.md` se for seguir a estrutura de pastas do
   guia JARVIS à risca.
2. No Open WebUI: **Workspace → Knowledge**, crie uma base por arquivo dentro
   de `documentos/` (ex. base `formulas_excel`, base `vba_macros`...). Numa
   conversa com o Excel Analyst, anexe a base relevante digitando
   `#formulas_excel`, `#pivot_e_graficos`, etc. — exatamente o fluxo que a
   seção 6.1 do guia já descreve.
3. `exemplos_treino.jsonl` entra junto do arquivo de correções aprovadas do
   agente (seção 6.2/13.2) — é matéria-prima tanto pra memória imediata
   quanto pro QLoRA quando você acumular as ~200-300 correções de verdade.
4. `debate_excel.py` é a Function/Pipeline da Fase 4, especializada: chame
   `construir(pergunta)` no dia a dia, e `debater(pergunta)` só quando a
   decisão for importante (fórmula nativa vs cálculo Python, pivot
   interativa vs resumo calculado) ou o usuário pedir debate explicitamente
   — cada rodada de debate dobra/triplica o tempo de resposta, igual o guia
   já avisa.

## Se quiser refletir isso no card do BIM v2 (`src/lib/agents.tsx`)

A entrada atual do `excel` tem só uma frase em `systemPromptPreview` e 2
`samples`. Pra ficar coerente com esse pacote, troque por algo como:

```tsx
systemPromptPreview:
  'Ensina e automatiza Excel em PT-BR, do fórmula simples ao avançado: ' +
  'openpyxl, SOMASE/PROCX, pivot tables, gráficos, e VBA só quando pedido. ' +
  'Sempre faz backup antes de editar e preserva formatação. Sistema ' +
  'completo em ~/.bim/agents/excel.md + bases por área em documentos/ ' +
  '(RAG) + modo debate para decisões de abordagem.',
samples: [
  { label: 'Primeira fórmula (iniciante)', prompt: 'Nunca usei fórmula no Excel. Me ensina a somar valores com uma condição.' },
  { label: 'Pivot summary', prompt: 'Open /data/sales.xlsx, build a pivot by region and month, save to /out/summary.xlsx.' },
  { label: 'Clean messy sheet', prompt: 'Clean /data/messy.xlsx: remove duplicate rows and empty columns.' },
  { label: 'Fórmula que quebrou', prompt: 'Por que minha fórmula deu errado quando eu arrastei pra outras linhas?' },
],
```

(o resto dos campos do `AgentDef` — `model`, `category`, `color`, `href` —
não precisa mudar.)

## Limites honestos (não escondidos)

- Isso não vira "o agente ficou mais inteligente" automaticamente — igual o
  guia já separa bem: isso é a memória/RAG dando profundidade *agora*; o
  comportamento só muda de forma permanente no treino semanal aprovado.
- openpyxl **não recalcula fórmula** — escreve a fórmula como texto, e o
  valor só aparece quando o usuário abrir o arquivo no Excel de verdade.
  `data_only=True` só lê o que já estava em cache de uma sessão anterior do
  Excel, não recalcula nada.
- Pivot table e gráfico nativos do Excel têm cobertura boa via openpyxl mas
  não 100% idêntica à interface — casos muito específicos de formatação
  visual podem exigir ajuste manual final.
- VBA só roda em Windows/Mac com macro habilitada, e `.xlsm` é tratado com
  suspeita por sistemas de e-mail/antivírus — o agente foi instruído a
  avisar essa fricção sempre que entregar VBA, não escondê-la.
- Ensinar passo a passo numa sessão longa ainda é uma tarefa de muitos
  passos — o ponto frágil de orquestração local que a seção 3.3 do seu guia
  já é honesta sobre. Quanto mais longa a conversa, mais vale resumir o
  estado do projeto a cada poucas trocas.
