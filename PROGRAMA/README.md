# BIM — núcleo operacional local

> Estado atual (13/12/2026): a interface oficial é a Conversa Orbital e o início é feito por `INICIAR_BIM.bat`. O Ollama local é o padrão; OpenAI, Gemini e Anthropic são opcionais no botão **⚙** e usam chaves protegidas fora do projeto. Consulte `LEIA_PRIMEIRO.md` e `INTERFACE.md`.

O conteúdo abaixo preserva o histórico do antigo console v2. Referências a várias páginas e ao `index.html` antigo não descrevem mais a interface oficial.

# Histórico: BIM v2 — Console (site estático)

Suíte de IA local estilo "JARVIS", marca **BIM**. Este pacote é o **site completo**, multi-página,
em HTML/CSS/JS puro — **sem build, sem dependência**. Abre com **duplo-clique no `index.html`**
(funciona em `file://` e em qualquer servidor estático).

## Como abrir
1. Extraia a pasta.
2. Dê duplo-clique em **`index.html`**.
3. Navegue pela sidebar. Tudo é arquivo real e linkado (sem SPA travada).

## Estrutura
```
bim-v2-console/
├── index.html            Console (home)
├── agents.html           Registro dos 9 agentes (filtro reasoning/specialists)
├── agent-*.html          Página rica de cada agente (9): prompt, samples, capabilities, boot log
├── launcher.html         Baixar/ver/copiar os .bat (funciona OFFLINE, conteúdo embutido)
├── telemetry.html        Métricas live (gráficos animados)
├── gpu.html              VRAM/temp live + tabela de modelos alocados
├── pipeline.html         7 etapas + execution log
├── bim.html              ★ Falar com a BIM (chat local — texto e voz)
├── css/styles.css        Design system completo
├── js/app.js             Navegação, gráficos, modal, abas, chat helpers
├── assets/               favicon + ícones
├── bat/                  Os 11 scripts .bat (Windows, CRLF)
└── docs/                 Guia de Arquitetura (.docx)
```

## Os .bat (ordem de uso no Windows)
1. **`BIM_Setup.bat`** — *como Administrador, 1x*. Instala Winget, PowerShell 7, Ollama, Docker, Node, Git.
2. Reinicie o PC e abra o Docker Desktop uma vez.
3. **`BIM_v2_start.bat`** — sobe Ollama + Docker + Open WebUI. Abre `http://localhost:3000`.
   - Tem **fallback GPU→CPU** e **relatório de erro**: se algo falha, grava `BIM_error_report.txt` ao lado do .bat.
4. **`BIM_pull_models.bat`** — baixa os modelos (30+ GB). Continua mesmo se um falhar e registra no relatório.
5. **`BIM_v2_stop.bat`** — desliga tudo em ordem inversa.

## A página "Falar com a BIM" (bim.html)
É o **front** da ideia do "gerente": pra você é **uma IA só, a BIM**; por baixo o conceito é
2 modelos (Orion 70B + Echo 8B) debatendo/revisando + agentes especialistas.
- Ela faz um **check de conexão** em `localhost:11434` (Ollama) e `:3000` (Open WebUI).
- **Só destrava o chat quando detecta o stack rodando.** Senão, mostra "BIM em espera" + botão Verificar.
- Online: conversa via API local do Ollama (`/api/chat`), com **voz** (microfone + leitura em voz alta, nativos do navegador).

### Honestidade técnica (importante)
- Este site é o **console/launcher**. A orquestração real (debate 2 LLM, agentes, treino semanal LoRA,
  imagem/vídeo local via ComfyUI) é o **stack local separado**, descrito em `docs/`.
- No `file://`, o navegador pode bloquear a chamada ao Ollama por CORS (origin `null`). Se travar,
  rode o site por um servidor local simples (`python -m http.server` na pasta) **ou** use o botão
  "Abrir Open WebUI". O chat embutido é um atalho, não substitui o Open WebUI.


## 07/12/2026: uma tela só
A única tela do BIM é `conversa_orbital/index.html` (abre pelo `bat\BIM_abrir.bat` ou pelo `app\bim_programa.py`). As telas antigas citadas acima saíram do programa e estão guardadas em `E:\BACKUPS_CLAUDE\BIM_telas_antigas_07dez`.
