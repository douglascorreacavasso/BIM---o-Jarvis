# BIM: qual modelo fala e qual pensa fundo (26/11/2026)

*Escrito pelo Claude (thread lateral do coordenador), a pedido do doug.*

## A decisão do doug

- **Fala (voz e conversa normal):** gemma4, rápido.
- **Modo profundo:** o modelo de 27B sem censura (`mridiot918/qwen3.6-27b-uncensored:latest`, 17 GB, no Ollama). Só entra quando você pede.

## Como usar (falando)

| Você diz | O BIM faz |
|---|---|
| "modo profundo", "pensa fundo", "entra no modo profundo" | liga o profundo e avisa: "cada resposta pode levar uns dois minutos. Para voltar, diga: sair do modo profundo" |
| "sair do modo profundo", "modo normal", "volta ao normal" | volta para o gemma4 e avisa |
| "em que modo você está?" | diz o modo e como trocar |
| "modo profundo, me explica por que..." (frase longa) | liga o profundo e já responde com o 27B |

- O letreiro no alto da tela mostra o modo o tempo todo: azul = normal (gemma4); **laranja = MODO PROFUNDO (27B)**. Enquanto pensa no profundo aparece "pensando fundo (27B, pode levar ~2 min)".
- O BIM sempre abre no modo normal.
- Ações (criar arquivo, anotar, rodar script, sempre com o seu "sim"), ajuste de tela e conselho continuam no gemma4, mesmo no modo profundo. Só a conversa usa o 27B.
- Trocar de modo nunca vale como "sim": se havia uma ação esperando confirmação, ela é cancelada.

## O que mudou (com backup)

Backup dos 4 arquivos antes da mudança: `D:\PROGRAMAS\MY_AI\07_APLICATIVOS_PROTOTIPOS_E_TESTES\BIM\bat\_backup_26nov_modelos\`

- `bat\bim_config.json`: `modelo` = gemma4:latest (antes era o 27B em tudo); novo `modelo_profundo` = o 27B.
- `bat\bim_maestro.py`: o modo profundo (as palavras de comando são conferidas pelo código, nunca pelo modelo).
- `bat\bim_conversa.py`: troca de modo pela voz; conversa usa o 27B só no profundo (espera até 8 min em vez de 4).
- `js\bim_vivo.js`: o modo no letreiro de cima.
- Teste novo: `testes\teste_modos_26nov.py`.

## Teste de hoje

A placa estava ocupada pela trava pesada (Orfeu, motor de música, 10 de 12 GB). O executor não foi parado e nada foi tirado do Orfeu:

- 14 frases de comando: todas entendidas certo (inclusive "de que modo eu faço um bolo?" e "o oceano é profundo", que NÃO trocam de modo).
- Fala curta no modo normal ("Bom dia, BIM. Tudo bem com você?"): chamou o **gemma4** e respondeu "Bom dia, Douglas. Estou funcionando perfeitamente." em **30,7 s**, mas **só no processador** (por causa da placa ocupada). Com a placa livre o gemma4 já tinha dado ~2 s por resposta (teste de 22/11).
- Modo profundo: o BIM trocou, disse como sair, e a fala seguinte **chamou o 27B** (a chamada foi segurada de propósito antes de chegar à placa, só para confirmar).
- "sair do modo profundo": voltou para o gemma4.

## Falta

- Medir a fala do gemma4 com a placa livre e uma resposta inteira do 27B no modo profundo (o trabalho `bim_medir_modelos_25nov` já está na fila do executor). Pelo teste de 25/11, o 27B leva 132–152 s por resposta.
- Como voltar ao jeito antigo (27B em tudo): copiar `bat\_backup_26nov_modelos\bim_config.json` de volta.
