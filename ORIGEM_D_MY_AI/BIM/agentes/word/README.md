# Agente Word Writer — pacote completo

Isto substitui a "mini pré-configuração" superficial do card do BIM v2 (só uma
frase de system prompt + 2 exemplos) por um agente real, montado seguindo a
própria arquitetura do seu guia **JARVIS Local v2** — exatamente o mesmo padrão
usado no pacote Game Forge: system prompt curto e fixo + conhecimento profundo
em bases separadas, recuperadas por RAG, mais um pipeline de debate entre
modelos pra decisões importantes de estrutura de documento.

## O que tem aqui

```
agente-word-writer/
  system_prompt.md          <- núcleo fixo (identidade, método de construção,
                                árvore de decisão, formato de resposta,
                                protocolo de debate, memória) — SEMPRE carregado
  documentos/
    relatorios_memorandos.md     <- relatório de status, memorando interno,
                                     sumário automático, estilos nativos do Word
    academico_cientifico.md      <- ABNT (NBR 14724/6023/10520), TCC, artigo,
                                     citação, referência, formatação física
    escolar.md                    <- trabalho de escola, redação, resumo de
                                     livro — sem norma rígida
    contratos_juridico.md        <- cláusulas, partes, recibo, aviso de
                                     revisão jurídica obrigatório
    templates_dotx.md             <- campos variáveis, mala direta, reuso
    cartas_oficios.md             <- ofício, carta de apresentação, carta de
                                     recomendação, formas de tratamento
    curriculo_documentos.md       <- níveis 1→5, árvore de decisão de formato,
                                     catálogo de prompts de exemplo por
                                     formato×nível
  exemplos_treino.jsonl      <- 15 exemplos seed (instruction/output, formato
                                Alpaca/Unsloth) pra já alimentar memória e o
                                futuro treino semanal (Fase 8 do guia)
  debate_word.py             <- pipeline de debate Construtor x Crítico,
                                adaptado da seção 7.1 do guia pro Word Writer
```

## Por que separado assim (e não um system prompt gigante)

O llama3.1:70b roda local, com contexto limitado de verdade. Jogar ABNT
completo + estrutura de contrato + template + carta formal dentro de um único
system prompt era exatamente o tipo de coisa que seu próprio guia já resolveu
pra memória geral na Fase 3: o banco (aqui, `documentos/`) é o que não tem
limite, e a busca (RAG, via `#nome` no Open WebUI) traz só o que importa pra
pergunta atual. O `system_prompt.md` fica pequeno de propósito — é o que
precisa estar sempre presente.

## Como instalar no seu setup

1. Copie `system_prompt.md` pra `~/.bim/agents/word.md` (é exatamente o
   caminho que o launch command do card já usa: `bim agent word --model
   llama3.1:70b --system ~/.bim/agents/word.md`) — ou pra
   `/agentes/word/system_prompt.md` se for seguir a estrutura de pastas do
   guia JARVIS à risca.
2. No Open WebUI: **Workspace → Knowledge**, crie uma base por arquivo dentro
   de `documentos/` (ex. base `academico`, base `contratos`...). Numa
   conversa com o Word Writer, anexe a base relevante digitando `#academico`,
   `#contratos`, etc. — exatamente o fluxo que a seção 6.1 do guia já
   descreve.
3. `exemplos_treino.jsonl` entra junto do arquivo de correções aprovadas do
   agente (seção 6.2/13.2) — é matéria-prima tanto pra memória imediata
   quanto pro QLoRA quando você acumular as ~200-300 correções de verdade.
4. `debate_word.py` é a Function/Pipeline da Fase 4, especializada: chame
   `construir(pergunta)` no dia a dia, e `debater(pergunta)` só quando a
   decisão for importante (estrutura de TCC, contrato, proposta comercial) ou
   o usuário pedir debate explicitamente — cada rodada de debate dobra/
   triplica o tempo de resposta, igual o guia já avisa.
5. Pra geração real do `.docx`, o agente precisa de acesso a um ambiente
   Python com `python-docx` instalado e permissão de escrever arquivo — no
   seu setup local isso normalmente é uma tool/function chamada pelo Open
   WebUI (ex. `bim tool docx-writer`) que executa o código e devolve o
   caminho do arquivo gerado. Os exemplos de código em cada arquivo de
   `documentos/` assumem esse ambiente disponível.

## Se quiser refletir isso no card do BIM v2 (`src/lib/agents.tsx`)

A entrada atual do `word` tem só uma frase em `systemPromptPreview`("Uses
python-docx to read and rewrite documents...") e 2 `samples`. Pra ficar
coerente com esse pacote, troque por algo como:

```tsx
systemPromptPreview:
  'Cria, edita e revisa documentos Word do simples ao formal, em PT-BR — ' +
  'relatório, acadêmico (ABNT), escolar, contrato, carta/ofício e template. ' +
  'Sistema completo em ~/.bim/agents/word.md + bases por formato em ' +
  'documentos/ (RAG) + modo debate para decisões de estrutura.',
samples: [
  { label: 'Relatório trimestral', prompt: 'Draft a 5-page quarterly report with executive summary and 3 sections.' },
  { label: 'Contrato de serviço', prompt: 'Contrato de prestação de serviço de consultoria, com cláusula de rescisão.' },
  { label: 'TCC em ABNT', prompt: 'Estrutura do meu TCC sobre redes neurais, já formatado em ABNT, com sumário automático.' },
  { label: 'Carta de apresentação', prompt: 'Carta de apresentação pra vaga de desenvolvedor backend.' },
],
```

(o resto dos campos do `AgentDef` — `model`, `category`, `color`, `href` —
não precisa mudar.)

## Limites honestos (não escondidos)

- Isso não vira "o agente ficou mais inteligente" automaticamente — igual o
  guia já separa bem: isso é a memória/RAG dando profundidade *agora*; o
  comportamento só muda de forma permanente no treino semanal aprovado.
- ABNT e normas institucionais variam por faculdade; revise
  `documentos/academico_cientifico.md` se a instituição do usuário tiver
  exigência muito específica fora do padrão genérico.
- Documento jurídico/contrato gerado é sempre rascunho — o agente já é
  instruído a avisar isso, mas vale reforçar pro usuário final que revisão
  por advogado é necessária antes de qualquer assinatura com efeito real.
- Construir documento longo (TCC, relatório anual) numa sessão longa ainda é
  uma tarefa de muitos passos — o ponto frágil de orquestração local que a
  seção 3.3 do seu guia já é honesta sobre. Quanto mais longa a conversa,
  mais vale resumir o estado do documento (seções já prontas, seções
  faltando) a cada poucas trocas.
