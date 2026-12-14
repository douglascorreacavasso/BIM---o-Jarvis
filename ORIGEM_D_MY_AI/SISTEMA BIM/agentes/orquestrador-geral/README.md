# Orquestrador-Geral — pacote completo

Componente de coordenação central do conjunto BIM v2 / ARCH-NEURAL. Mescla
o que apareciam como duas entidades separadas no material original
("Orquestrador-Blender" e "Gestor de Tarefas") — são o mesmo papel em
escopos diferentes, unificados aqui pra cobrir **todos** os domínios do
sistema, não só Blender.

## O que tem aqui

```
orquestrador-geral/
  system_prompt_orquestrador.md  <- núcleo fixo (identidade, princípios,
                                     mapa de domínio completo, lógica de
                                     orquestração passo a passo, quando
                                     encaminhar pro Agente-Criador)
  orquestrador_geral.py          <- camada de execução: fila de tarefas,
                                     dispatch, carregamento/descarregamento
                                     sequencial de modelo via Ollama, loop
                                     de feedback gerador<->validador
```

Sem `documentos/` de domínio técnico e sem `exemplos_treino.jsonl` — assim
como o Validador-Visual, este é um componente de coordenação, não um
especialista. O conhecimento dele é só o **mapa de quem-faz-o-quê** (seção
3 do system prompt) e a **lógica de quando chamar quem** (seção 4) — não
conhecimento de Blender, código, ou impressão 3D em si.

## Por que script + system prompt, não só um ou outro

O `system_prompt_orquestrador.md` é o que o LLM (orientado a decidir) usa
pra **decidir** a cadeia de etapas certa pra um pedido (ex. "filme tipo
Backrooms" precisa de Diretor → Storyboard → Blender → Editor, nessa
ordem). O `orquestrador_geral.py` é quem **executa** essa cadeia depois de
decidida — carrega/descarrega modelo, roda o loop de feedback, loga tudo.
Separar os dois é o que permite trocar a lógica de decisão (ex. ensinar o
LLM um novo padrão de cadeia) sem precisar reescrever a parte de execução
que já funciona.

## O mapa de domínio (seção 3 do system prompt)

É a peça central deste pacote — toda decisão de dispatch passa por ele.
Ele já está sincronizado com os outros 18 agentes da lista completa
(`agentes_completo_lista.md`), incluindo os 3 agentes do conjunto BIM v2
que **já existem** (Python Coder, JS/TS Builder, Excel Analyst) — o
Orquestrador-Geral trata esses três como qualquer outro agente do mapa,
não como algo separado.

Se você criar um agente novo (manualmente ou via Agente-Criador), a única
mudança necessária neste pacote é adicionar uma linha no mapa — tanto na
seção 3 do system prompt (texto, pro LLM decidir) quanto em
`MAPA_AGENTES` no `orquestrador_geral.py` (dict, pro script saber qual
modelo carregar).

## Como instalar no seu setup

1. Copie `system_prompt_orquestrador.md` pra
   `~/.bim/agents/orquestrador_geral.md`, ou
   `/agentes/orquestrador-geral/system_prompt_orquestrador.md` se seguir a
   estrutura do guia JARVIS Local v2.
2. Copie `orquestrador_geral.py` pra onde seu setup roda scripts/Functions
   (mesmo local dos `debate_*.py` dos outros agentes).
3. Ajuste `MAPA_AGENTES` no script conforme os modelos que você de fato
   tem baixados no Ollama — os valores no arquivo são sugestões
   consistentes com o resto da lista, não um requisito rígido.
4. Crie as pastas `/feedback/` e `/padroes_aprovados/` (ou ajuste os
   caminhos no script pra onde preferir) — é onde o histórico de cada
   rodada e os resultados aprovados ficam registrados.
5. Pra um pedido multi-domínio, o LLM orientado pelo system prompt monta a
   lista de etapas (ver formato esperado por `executar_cadeia()`) e chama
   o script — em modo manual/debug, você pode chamar `executar_cadeia()`
   direto com uma lista fixa, como no bloco `if __name__ == "__main__"`.

## Limites honestos

- A troca de modelo (`ollama unload`/`run`) adiciona ~5-10 segundos de
  latência por troca — em cadeias longas isso soma de forma perceptível;
  o tempo total reportado ao usuário (princípio 3 do system prompt) já
  inclui esse custo, não só o tempo de geração em si.
- O parsing de aprovação/reprovação em `chamar_validador()` neste script é
  simplificado (procura a palavra "aprovado" na resposta) — numa
  integração real, vale instruir o Validador-Visual a devolver JSON
  estruturado (`{"aprovado": true/false, "score": 8, "critica": "..."}`)
  em vez de texto livre, pra um parsing mais confiável.
- O loop de feedback tem limite de iteração por design — o sistema vai às
  vezes entregar um resultado que não atingiu aprovação plena. O script já
  reporta isso (`aprovado: False` no `ResultadoEtapa` final), e o system
  prompt instrui a comunicar isso com honestidade ao usuário.
- Este componente não sabe nada de domínio técnico — se o LLM orientado
  por este system prompt for questionado sobre detalhe de implementação,
  a instrução (seção 7) é redirecionar pro agente especialista, não
  inventar resposta.
