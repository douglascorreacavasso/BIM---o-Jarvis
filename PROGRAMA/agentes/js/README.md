# Agente JS / TS Builder — pacote completo

Isto substitui a "mini pré-configuração" superficial do card do BIM v2 (só uma
frase de system prompt + 2 samples) por um agente real, montado seguindo a
própria arquitetura do seu guia **JARVIS Local v2**: system prompt curto e fixo
+ conhecimento profundo em bases separadas, recuperadas por RAG, mais um
pipeline de debate entre modelos pra decisões importantes de arquitetura.

## O que tem aqui

```
agente-js-ts-builder/
  system_prompt.md              <- núcleo fixo (identidade, dois modos —
                                    ensino e produtividade —, árvore de
                                    decisão de ferramenta, formato de
                                    resposta, protocolo de debate, memória)
                                    — SEMPRE carregado
  documentos/
    typescript_fundamentos.md   <- tipos, tsconfig estrito, generics,
                                    utility types, zod
    react.md                    <- componentes, hooks, React 19 (Actions,
                                    use, Server Components), padrões de estado
    nextjs.md                   <- App Router, SSR/SSG, route handlers,
                                    Server Actions, cache
    node_backend.md             <- Node, Express, Fastify, Bun
    testes_vitest_playwright.md <- testes unitários/componente e E2E
    curriculo.md                <- níveis 1→6, árvore de decisão completa,
                                    catálogo de prompts por área×nível
  exemplos_treino.jsonl         <- 15 exemplos seed (instruction/input/output,
                                    formato Alpaca/Unsloth) pra já alimentar
                                    memória e o futuro treino semanal (Fase 8)
  debate_js.py                  <- pipeline de debate Construtor x Crítico,
                                    adaptado da seção 7.1 do guia pro
                                    JS/TS Builder
```

## Os dois modos (igual ao Python Coder)

O card original descrevia o JS/TS Builder como ferramenta de produtividade
("Build a typed autocomplete component..."), mas você pediu que ele também
**ensine** programação em português. O `system_prompt.md` define os dois
modos e a regra de quando usar cada (seção 1):

- **Produtividade** — pedido vem como especificação direta ("monta um
  formulário com validação de email"): resposta direta, sem fatiar em aula.
- **Ensino** — pedido tem sinal de aprendizado ("como eu faço...", "por que
  isso não funciona...", "quero entender..."): explica antes do código,
  passo a passo numerado, incrementalmente.

## Por que separado assim (e não um system prompt gigante)

O qwen2.5-coder:32b roda local, com contexto limitado de verdade. Colocar
TypeScript + React + Next.js + Node/Express/Fastify + testes inteiros num
único system prompt era exatamente o tipo de coisa que seu próprio guia já
resolveu pra memória geral na Fase 3: o banco (aqui, `documentos/`) é o que
não tem limite, e a busca (RAG, via `#nome` no Open WebUI) traz só o que
importa pra pergunta atual. O `system_prompt.md` fica pequeno de propósito —
é o que precisa estar sempre presente.

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/js.md` (é exatamente o
   caminho que o launch command do card já usa: `bim agent js --model
   qwen2.5-coder:32b --system ~/.bim/agents/js.md`) — ou pra
   `/agentes/js/system_prompt.md` se for seguir a estrutura de pastas do
   guia JARVIS à risca.
2. No Open WebUI: **Workspace → Knowledge**, crie uma base por arquivo dentro
   de `documentos/` (ex. base `react`, base `nextjs`...). Numa conversa com
   o JS/TS Builder, anexe a base relevante digitando `#react`, `#nextjs`,
   etc. — exatamente o fluxo que a seção 6.1 do guia já descreve.
3. `exemplos_treino.jsonl` entra junto do arquivo de correções aprovadas do
   agente (seção 6.2/13.2) — é matéria-prima tanto pra memória imediata
   quanto pro QLoRA quando você acumular as ~200-300 correções de verdade.
4. `debate_js.py` é a Function/Pipeline da Fase 4, especializada: chame
   `construir(pergunta)` no dia a dia, e `debater(pergunta)` só quando a
   decisão for importante (Next.js vs React+Vite, Express vs Fastify) ou o
   usuário pedir debate explicitamente — cada rodada de debate dobra/
   triplica o tempo de resposta, igual o guia já avisa.

## Se quiser refletir isso no card do BIM v2 (`src/lib/agents.tsx`)

A entrada atual do `js` tem só uma frase em `systemPromptPreview` e 2
`samples`. Pra ficar coerente com esse pacote, troque por algo como:

```tsx
systemPromptPreview:
  'Ensina e constrói em JS/TS em PT-BR, do componente simples ao avançado: ' +
  'React 19, Next.js, Node/Express/Fastify, Playwright. Sistema completo ' +
  'em ~/.bim/agents/js.md + bases por área em documentos/ (RAG) + modo ' +
  'debate para decisões de arquitetura.',
samples: [
  { label: 'Primeiro componente (iniciante)', prompt: 'Nunca programei em JavaScript/TypeScript. Quero começar do zero, por que usar tipo?' },
  { label: 'React component', prompt: 'Build a typed autocomplete component with keyboard navigation.' },
  { label: 'API com Express', prompt: 'Quero criar uma API simples que meu React vai consumir, pra cadastro de pedido.' },
  { label: 'Next.js x Vite', prompt: 'Quando eu preciso de Next.js em vez de só React com Vite?' },
],
```

(o resto dos campos do `AgentDef` — `model`, `category`, `color`, `href` —
não precisa mudar.)

## Limites honestos (não escondidos)

- Isso não vira "o agente ficou mais inteligente" automaticamente — igual o
  guia já separa bem: isso é a memória/RAG dando profundidade *agora*; o
  comportamento só muda de forma permanente no treino semanal aprovado.
- React, Next.js e o ecossistema de build tools (Vite, Bun) evoluem rápido —
  revise `documentos/react.md` e `documentos/nextjs.md` periodicamente,
  igual o aviso sobre Bevy no Game Forge.
- Next.js especificamente muda comportamento de cache/default entre major
  versions (15 → 16 já trouxe mudança) — o agente foi instruído a recomendar
  confirmar a versão exata instalada antes de aplicar recurso recente.
- Ensinar passo a passo numa sessão longa ainda é uma tarefa de muitos
  passos — o ponto frágil de orquestração local que a seção 3.3 do seu guia
  já é honesta sobre. Quanto mais longa a conversa, mais vale resumir o
  estado do projeto a cada poucas trocas.
- Extensão de browser (Chrome/manifest v3) tem regras próprias de
  permissão/CSP que o agente foi instruído a tratar como caso especial, não
  "só mais um app web".
