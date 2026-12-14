# Agente-Self-Trainer — pacote completo

Componente que fecha o ciclo de aprendizado contínuo do conjunto BIM v2 /
ARCH-NEURAL. Executa os desafios aprovados pelo Agente-Revisor-Qualidade,
valida cada resultado, agrupa num dataset incremental, e dispara o
fine-tune QLoRA real (via Unsloth) quando há volume suficiente.

## O que tem aqui

```
agente-self-trainer/
  system_prompt_self_trainer.md   <- núcleo fixo (identidade, princípios,
                                      fluxo de execução, quando NÃO
                                      disparar treino, limites honestos)
  self_trainer.py                 <- script real: executa desafios via
                                      Orquestrador-Geral, valida, agrupa
                                      dataset, versiona checkpoint, dispara
                                      fine-tune QLoRA com Unsloth
```

Sem `documentos/` de domínio técnico (mesmo motivo do Orquestrador-Geral e
do Validador-Visual) e sem `exemplos_treino.jsonl` próprio — este
componente **consome** os datasets incrementais dos outros agentes, não
produz exemplo de si mesmo.

## Hiperparâmetros — de onde vieram

Os valores em `HIPERPARAMETROS_PADRAO` (`self_trainer.py`) refletem o
consenso de fine-tuning local em 2026, não um palpite:

| Parâmetro | Valor | Por quê |
| --- | --- | --- |
| rank (r) | 16 | Ponto de partida padrão; 32-64 só se precisar de mais capacidade pra domínio muito complexo |
| alpha | 16 (= r) | Escala efetiva 1.0 — "consenso 2026" da documentação Unsloth, mais estável que o antigo α=2r |
| target_modules | all-linear | Cobre todas as camadas lineares (q/k/v/o/gate/up/down) — benchmark atual mostra resultado melhor que limitar só a q_proj/v_proj |
| DoRA | habilitado | ~1% melhor qualidade que QLoRA puro no mesmo rank, com overhead mínimo |
| learning rate | 2e-4 | Ponto de partida padrão pra LoRA/QLoRA |
| épocas | 2 | Dentro da faixa recomendada (1-3); acima de 3 tende a overfitar em dataset pequeno |
| quantização | 4-bit (QLoRA) | Permite treinar modelo de até 70B numa única GPU de 24-46GB; ~75% menos VRAM que LoRA puro |

**Limiar mínimo de exemplo pra treinar:** 200 (constante
`LIMIAR_MINIMO_TREINO`). Isso reflete o achado consistente em 2026 de que
**200-500 exemplos limpos superam 2.000-5.000 exemplos de qualidade
mista** — o material original que gerou esta lista de agentes mencionava
"~200-300 correções", e a confirmação atual bate com essa faixa, então o
valor foi mantido como estava, só com a fonte agora explícita.

## Por que script real, não só descrição

Diferente de muitos dos outros pacotes do conjunto, este componente
**precisa** ser código que de fato roda — "fine-tune" não é algo que um
LLM de chat decide e descreve, é um processo de treino real com
biblioteca real (Unsloth, PEFT, TRL). O `system_prompt_self_trainer.md`
orienta o LLM que decide *quando* disparar cada etapa e que escreve o
relatório final, mas a profundidade real do pacote está em
`self_trainer.py`.

## Como instalar no seu setup

1. Copie `system_prompt_self_trainer.md` pra
   `~/.bim/agents/self_trainer.md`, ou
   `/agentes/self-trainer/system_prompt_self_trainer.md`.
2. Instale as dependências de treino:
   ```bash
   pip install unsloth torch transformers peft trl bitsandbytes datasets --break-system-packages
   ```
3. Copie `self_trainer.py` pro mesmo diretório de execução do
   `orquestrador_geral.py` — ele importa `executar_etapa_com_validacao`
   de lá diretamente.
4. Ajuste `MAPA_MODELO_BASE` com os modelos base reais de cada agente do
   seu setup (os valores no arquivo já espelham o `MAPA_AGENTES` do
   Orquestrador-Geral, mas confirme os nomes exatos no Hugging Face/
   Unsloth antes do primeiro treino real).
5. Crie as pastas `/datasets_incrementais/`, `/checkpoints/`,
   `/relatorios_treino/` (ou ajuste os caminhos no script).
6. Agende `ciclo_completo_fim_de_semana()` pra rodar no sábado/domingo —
   mesmo agendamento (cron ou equivalente) sugerido pro
   `revisor_qualidade.py`.

## Hardware — o que esperar

Conforme confirmado na pesquisa de 2026: um modelo 7B com QLoRA cabe em
8-12GB de VRAM (viável em GPU de consumidor como RTX 4070 Ti); um modelo
70B com QLoRA cabe em até ~46GB numa única GPU (RTX 4090/A100). Treinar e
servir os agentes em uso normal **na mesma GPU ao mesmo tempo** não é
recomendado — daí a sugestão de rodar o treino no fim de semana/madrugada,
quando o uso normal está pausado.

## Limites honestos

- Fine-tune com menos de ~100-200 exemplos tende a não generalizar bem —
  o script já recusa disparar treino abaixo do limiar configurado, mas
  vale lembrar que o limiar é uma heurística, não uma garantia exata.
- Você não sabe se o fine-tune melhorou ou piorou até a semana seguinte,
  quando o Agente-Revisor-Qualidade compara a métrica de antes/depois —
  o relatório deste componente reporta que o treino foi disparado, não
  que funcionou.
- Versionamento de checkpoint (`versionar_checkpoint_atual`) protege
  contra regressão, mas só funciona se o espaço em disco suportar manter
  múltiplas versões — defina uma política de limpeza de backups antigos
  se isso acumular demais ao longo de meses.
- O agrupamento de exemplo aprovado em `agrupar_dataset_incremental` é só
  apêndice simples (append no `.jsonl`) — não há deduplicação automática;
  se o mesmo desafio for executado mais de uma vez por engano, considere
  checar duplicidade antes de acumular volume artificialmente inflado.
