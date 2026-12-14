# BIM LOCAL — Guia de Arquitetura e Implementação (v2)

> Gerente + DeepSeek + Mistral (sem censura) + Imagem + Vídeo + Voz
> Agentes especializados · Memória permanente · Treino semanal
> 100% local (com os trechos de nuvem marcados explicitamente)
> Alvo: Windows · GPU 16 GB de VRAM · Junho/2026

> **Nota:** no produto/site a marca é **BIM**. O doc original veio chamado "JARVIS"; é a mesma coisa — "BIM" é o nome para você, usuário.

## 1. Resumo executivo
Um único sistema de IA local com cara de assistente: interface que fala com você, um **Gestor** que decide o que fazer, **dois modelos de linguagem** (DeepSeek + Mistral) que conversam/debatem, geradores de **imagem e vídeo** locais, **voz** (ouvir/falar), visão de tela/webcam, agentes especializados por assunto, **memória permanente que nunca esquece** e um **treino semanal** controlado por você.

**Mensagem central:** quase tudo é viável hoje, grátis e open-source, na sua GPU de 16 GB. Mas há duas metades com confiabilidade diferente:
- **Cérebro (vai bem local):** conversar, lembrar, falar, programar, gerar imagem/vídeo.
- **Mãos (frágil local):** o Gestor orquestrar várias ferramentas em sequência sozinho e controlar tela/mouse com segurança.

## 1.3 Os dois tipos de "aprender" — não confundir
| Tipo | O que é | Velocidade | Muda os pesos? |
|---|---|---|---|
| Memória / RAG | Salva a correção num banco e reinjeta no próximo prompt | Instantâneo | Não |
| Fine-tuning (LoRA/QLoRA) | Re-treina uma fatia da rede com exemplos acumulados | Minutos–horas, em lote | Sim |

Tudo que parece "lembrou na hora" é **memória**. O que muda comportamento de forma permanente é **treino**, e só roda quando **você** decide — nunca a cada frase, nunca por causa de um debate.

## 1.4 "Memória sem limite" — a verdade
Não existe contexto infinito. O truque é separar **o banco** (vetorial, ilimitado, nunca apaga) da **busca** (RAG: recupera só os pedaços relevantes e injeta no contexto). Isso bate exatamente com a filosofia do ARCH-NEURAL: "nunca esquecer, só acumular".

## 2. Arquitetura (camadas)
```
VOCE (voz / texto / webcam / tela)
            |
            v
   INTERFACE — Open WebUI
            |
            v
   GESTOR / ORQUESTRADOR        decide o que fazer
   +-----------+-----------+
   v           v           v
 DeepSeek   Mistral    AGENTES + TOOLS
(raciocínio)(s/ cens.) imagem · vídeo · voz
   ^___debate__^        Excel · web · arquivo · computer-use
            |
            v
   MEMÓRIA PERMANENTE (RAG / banco)  nunca esquece
            |
            v
   FILA DE CORREÇÕES (você valida)
            |
            v   (1x por semana, em lote)
   TREINO (LoRA)
```

## 3. Gestor e Agentes
Um **agente NÃO é uma LLM nova**. É o mesmo modelo recebendo: um **system prompt** especializado + memória própria + documentos próprios + ferramentas próprias. Na prática é uma pasta:
```
/agentes/meta4/
    system_prompt.txt
    documentos/
    memoria.json
    exemplos_treino.jsonl
```
**Criação sob demanda:** o Gestor pode **propor** um agente quando vê um padrão repetido; **você aprova** antes de ativar (criar 100% sozinho vira bagunça).

**Verdade sobre orquestração local (o ponto mais importante):** modelos pequenos locais erram em cadeias longas de chamadas de ferramenta (JSON malformado, perda de estado). Para 16 GB: use o maior modelo que couber no dia a dia; mantenha as cadeias **curtas e supervisionadas**; reserve um modelo de fronteira só para os passos críticos.

**1 modelo + N contextos > 17 LLMs:** rodar 17 modelos é inviável em PC. Um modelo + 17 contextos especializados entrega o mesmo resultado prático.

## 4. Ferramentas por camada
| Ferramenta | Função | Custo |
|---|---|---|
| Ollama | Roda os modelos localmente | Grátis |
| Open WebUI | Painel: chat, memória, agentes, voz, ferramentas, debate | Grátis |
| Docker Desktop | Ambiente isolado do Open WebUI | Grátis |
| ChromaDB (no Open WebUI) | Banco vetorial (RAG) | Grátis |
| ComfyUI | Motor de imagem e vídeo | Grátis |
| Whisper / Piper | Voz: ouvir / falar | Grátis |
| UI-TARS / Browser-Use | Computer-use (tela / navegador) | Grátis |
| Unsloth + llama.cpp | Fine-tuning LoRA → GGUF (Ollama) | Grátis |

## 5. Painel + voz (Fase 2 — "o BIM que fala")
1. Instale o **Docker Desktop** e abra uma vez.
2. Confirme os modelos: `ollama list` (suba o serviço com `ollama serve`).
3. Suba o Open WebUI com GPU:
```
docker run -d -p 3000:8080 --gpus all \
  --add-host=host.docker.internal:host-gateway \
  -v open-webui:/app/backend/data \
  --name open-webui --restart always \
  ghcr.io/open-webui/open-webui:cuda
```
4. Abra `http://localhost:3000`, crie conta local.
5. **Voz:** Settings → Audio. Para 100% local: Whisper (fala→texto) + Piper (texto→fala).

## 6. Memória (RAG) — Fase 3
Workspace → Knowledge → crie uma base (ex.: `Memoria_Meta4`), suba documentos, e use `#nome_da_base` na conversa. **Correções aprovadas** vão para um JSONL por agente — serve à memória (agora) e ao treino (depois):
```json
{"pergunta":"Qual tabela controla movimentacoes?","resposta_errada":"CBR_MOV_GERAL","resposta_correta":"CBR_DRS_MOV","aprovado":true,"data":"2026-06-20"}
```

## 7. Debate entre modelos — Fase 4
Uma Function/Pipeline em Python chama os modelos em sequência via API local:
```
1. Pergunta → DeepSeek      → Resposta A
2. A        → Mistral       → Crítica de A
3. Crítica+pergunta→DeepSeek → A2 (corrigida)
4. (opcional) 3º modelo sintetiza
5. Gestor entrega a final
```
**Duas verdades:** (1) cada rodada dobra/triplica o tempo — ligue só para decisões importantes; (2) **debate NÃO ensina** os modelos, só melhora a resposta na hora. Quem ensina é o treino (Fase 8).

## 8–9. Imagem e vídeo locais — Fase 6 (ComfyUI)
**Imagem (16 GB):** SDXL para iterar, FLUX.1 [dev] (FP8) para foto, Qwen-Image para texto legível na imagem.
**Vídeo (16 GB):** LTX-Video (rápido, protótipo) · HunyuanVideo 1.5 (rostos) · Wan 2.2 FP8 (qualidade geral). Clipes curtos (~5s), minutos cada. Fica abaixo de Sora/Veo/Runway, mas serve para redes sociais/b-roll.

## 10. Voz, visão e controle do PC — Fase 7
- **Ver tela/webcam:** modelo multimodal lê os frames como contexto (e gera registro pro treino).
- **Computer-use:** por **acessibilidade/DOM** (nomear o botão) é confiável em 7B; por **imagem** (chutar pixel) é frágil. Windows → **UI-TARS**; navegador → **Browser-Use**.
- **Jogar tempo real:** não, por ora (latência ver→pensar→agir é grande). Turno a turno, talvez.
- **Shopee:** Browser-Use logado; cuidado com anti-bot; pesquisar descrição tira do offline naquele momento.

## 11. Excel massivo + probabilidade
Motor real é **Python** (pandas/numpy/scipy/openpyxl); Excel é só a superfície. Monte Carlo com milhares de iterações roda em Python e só o resultado entra na planilha.

## 12. Ajudar no ARCH-NEURAL 2
O BIM é **assistente de desenvolvimento** do ARCH-NEURAL — não vira nem substitui o motor simbólico. Ajuda a ler/navegar o grafo, gerar diagramas, escrever/revisar `motor_logico.js` e patches (mecânica pura no motor, cognição como dados). Para cirurgias no grafo de 73 MB, um modelo de fronteira (ex.: Claude Code) é mais confiável que um 7B local.

## 13. Treino semanal (LoRA/QLoRA) — Fase 8
- 16 GB → **QLoRA 4-bit** cabe. LoRA cheio quer ~24 GB (ou alugar GPU por hora).
- **Gatilho por volume**, não calendário cego: treinar quando juntar ~200–300 exemplos novos aprovados.
- **Unsloth** treina e exporta pro formato Ollama; converta com **llama.cpp** (GGUF); `ollama create agente-v2 -f Modelfile`.
- **Avalie antes de promover:** held-out test fixo (10–20 perguntas) na v1 e na v2; um modelo corrige a prova do outro; **só promove se acertar mais**. Isso evita *model collapse*.

## 14. Roteiro recomendado
| Ordem | Fase | Por quê primeiro |
|---|---|---|
| 1 | Painel + voz | Sensação de "funcionou" mais rápido |
| 2 | Memória permanente | Sem isso, esquece tudo entre conversas |
| 3 | Agentes + tools básicas | Onde o modelo local já é forte |
| 4 | Imagem (ComfyUI) | Útil e mais leve que vídeo |
| 5 | Debate | Só para decisões importantes |
| 6 | Vídeo | Mais pesado; depois do resto |
| 7 | Visão + controle do PC | Parte frágil; teste isolado |
| 8 | Treino semanal | Só após acumular exemplos de verdade |

---
*Reconstruído a partir do `JARVIS_Local_Guia_Arquitetura_v2.docx` enviado por Douglas. Marca do produto: BIM.*
