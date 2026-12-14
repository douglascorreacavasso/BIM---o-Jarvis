"""
self_trainer.py — execução de desafios, validação, e fine-tune QLoRA
automático pro conjunto BIM v2 / ARCH-NEURAL.

Hiperparâmetros e práticas abaixo refletem o consenso de fine-tuning local
em 2026 (Unsloth + QLoRA): rank=16, alpha=16 (escala 1.0, "consenso 2026"),
target_modules="all-linear", DoRA habilitado por padrão, 1-3 épocas,
learning rate 2e-4 como ponto de partida. Dataset: 200-500 exemplos
limpos supera volume maior e ruidoso — o limiar mínimo deste script
(LIMIAR_MINIMO_TREINO) reflete isso.

Dependências:
    pip install unsloth torch transformers peft trl bitsandbytes --break-system-packages

Hardware: 7B com QLoRA cabe em 8-12GB VRAM; 70B com QLoRA cabe em até
~46GB numa única GPU (ex. RTX 4090/A100). Ajuste o modelo base conforme o
agente sendo treinado (ver MAPA_MODELO_BASE).
"""

import json
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

PASTA_DATASETS_INCREMENTAIS = Path("/datasets_incrementais")
PASTA_CHECKPOINTS = Path("/checkpoints")
PASTA_DESAFIOS_PENDENTES = Path("/desafios_pendentes")
PASTA_RELATORIOS_TREINO = Path("/relatorios_treino")

LIMIAR_MINIMO_TREINO = 200  # exemplos aprovados acumulados, consenso 2026: 200-500 limpos > 5000 ruidosos
TAXA_MAXIMA_REPROVACAO_ACEITAVEL = 0.5  # acima disso, não segue pro treino sem revisão

# Hiperparâmetros padrão — consenso Unsloth 2026 (ver docstring do módulo)
HIPERPARAMETROS_PADRAO = {
    "r": 16,
    "lora_alpha": 16,
    "lora_dropout": 0,
    "target_modules": "all-linear",
    "use_dora": True,
    "learning_rate": 2e-4,
    "num_train_epochs": 2,  # dentro da faixa recomendada de 1-3
    "load_in_4bit": True,  # QLoRA
}

# Modelo base por agente — espelha MAPA_AGENTES do orquestrador_geral.py
MAPA_MODELO_BASE = {
    "produto_blender": "unsloth/mistral-7b-instruct-v0.3-bnb-4bit",
    "animacao_blender": "unsloth/mistral-7b-instruct-v0.3-bnb-4bit",
    "objeto_blender": "unsloth/deepseek-coder-7b-instruct-bnb-4bit",
    "python_coder": "unsloth/codellama-34b-bnb-4bit",
    "js_ts_builder": "unsloth/qwen2.5-coder-32b-bnb-4bit",
    # demais agentes seguem o mesmo padrão conforme o modelo base de cada um
}


@dataclass
class ResultadoDesafio:
    agente: str
    desafio_id: str
    aprovado: bool
    exemplo_dataset: dict | None  # formato Alpaca, só presente se aprovado


def executar_desafios(desafios: list[dict]) -> list[ResultadoDesafio]:
    """Executa cada desafio chamando o agente gerador via Orquestrador-Geral
    e valida o resultado. Depende de orquestrador_geral.py já estar
    configurado (mesma integração usada no uso normal do sistema)."""
    from orquestrador_geral import executar_etapa_com_validacao  # type: ignore

    resultados = []
    for desafio in desafios:
        resultado_etapa = executar_etapa_com_validacao(
            agente=desafio["agente"],
            prompt=desafio["instrucao_desafio"],
            system_prompt=desafio.get("system_prompt", ""),
            pedido_original=desafio["instrucao_desafio"],
        )

        exemplo = None
        if resultado_etapa.aprovado:
            exemplo = {
                "instruction": desafio["instrucao_desafio"],
                "input": "",
                "output": resultado_etapa.saida,
            }

        resultados.append(
            ResultadoDesafio(
                agente=desafio["agente"],
                desafio_id=desafio.get("id", desafio["instrucao_desafio"][:30]),
                aprovado=resultado_etapa.aprovado,
                exemplo_dataset=exemplo,
            )
        )
    return resultados


def agrupar_dataset_incremental(resultados: list[ResultadoDesafio]) -> dict[str, int]:
    """Adiciona os exemplos aprovados ao dataset incremental de cada agente
    (formato Alpaca, .jsonl, append). Retorna o volume total acumulado por
    agente depois da adição."""
    PASTA_DATASETS_INCREMENTAIS.mkdir(parents=True, exist_ok=True)
    volume_por_agente: dict[str, int] = {}

    por_agente: dict[str, list[dict]] = {}
    for r in resultados:
        if r.aprovado and r.exemplo_dataset:
            por_agente.setdefault(r.agente, []).append(r.exemplo_dataset)

    for agente, novos_exemplos in por_agente.items():
        caminho = PASTA_DATASETS_INCREMENTAIS / f"{agente}.jsonl"
        with open(caminho, "a", encoding="utf-8") as f:
            for exemplo in novos_exemplos:
                f.write(json.dumps(exemplo, ensure_ascii=False) + "\n")

        # conta volume total acumulado (histórico + novo)
        with open(caminho, encoding="utf-8") as f:
            volume_por_agente[agente] = sum(1 for _ in f)

    return volume_por_agente


def versionar_checkpoint_atual(agente: str) -> Path:
    """Copia o checkpoint/adapter atual pra uma pasta versionada por data,
    ANTES de treinar — permite rollback se o novo fine-tune piorar
    (princípio 2 do system_prompt_self_trainer.md)."""
    PASTA_CHECKPOINTS.mkdir(parents=True, exist_ok=True)
    caminho_atual = PASTA_CHECKPOINTS / agente / "atual"
    if not caminho_atual.exists():
        return caminho_atual  # primeiro treino, nada pra versionar ainda

    selo = datetime.now().strftime("%Y%m%d_%H%M%S")
    caminho_backup = PASTA_CHECKPOINTS / agente / f"backup_{selo}"
    shutil.copytree(caminho_atual, caminho_backup)
    return caminho_backup


def disparar_fine_tune(agente: str, caminho_dataset: Path) -> dict:
    """Dispara o fine-tune QLoRA via Unsloth com os hiperparâmetros padrão.

    Esta função assume que o pacote `unsloth` está instalado e que o
    dataset em `caminho_dataset` está no formato Alpaca (.jsonl com
    instruction/input/output por linha) — mesmo formato usado em todo
    exemplos_treino.jsonl do conjunto.
    """
    from unsloth import FastLanguageModel  # type: ignore
    from datasets import load_dataset  # type: ignore
    from trl import SFTTrainer  # type: ignore
    from transformers import TrainingArguments  # type: ignore

    modelo_base = MAPA_MODELO_BASE.get(agente)
    if not modelo_base:
        raise ValueError(
            f"Modelo base não configurado para o agente '{agente}' em MAPA_MODELO_BASE. "
            "Adicione a entrada antes de disparar o fine-tune."
        )

    modelo, tokenizer = FastLanguageModel.from_pretrained(
        model_name=modelo_base,
        max_seq_length=2048,
        load_in_4bit=HIPERPARAMETROS_PADRAO["load_in_4bit"],
    )

    modelo = FastLanguageModel.get_peft_model(
        modelo,
        r=HIPERPARAMETROS_PADRAO["r"],
        target_modules=HIPERPARAMETROS_PADRAO["target_modules"],
        lora_alpha=HIPERPARAMETROS_PADRAO["lora_alpha"],
        lora_dropout=HIPERPARAMETROS_PADRAO["lora_dropout"],
        use_dora=HIPERPARAMETROS_PADRAO["use_dora"],
        use_gradient_checkpointing="unsloth",
    )

    dataset = load_dataset("json", data_files=str(caminho_dataset), split="train")

    def formatar_prompt(exemplo):
        texto = (
            f"### Instrução:\n{exemplo['instruction']}\n\n"
            f"### Entrada:\n{exemplo.get('input', '')}\n\n"
            f"### Resposta:\n{exemplo['output']}"
        )
        return {"text": texto}

    dataset = dataset.map(formatar_prompt)

    trainer = SFTTrainer(
        model=modelo,
        tokenizer=tokenizer,
        train_dataset=dataset,
        dataset_text_field="text",
        max_seq_length=2048,
        args=TrainingArguments(
            per_device_train_batch_size=2,
            gradient_accumulation_steps=8,  # batch efetivo 16, alvo estável recomendado
            learning_rate=HIPERPARAMETROS_PADRAO["learning_rate"],
            num_train_epochs=HIPERPARAMETROS_PADRAO["num_train_epochs"],
            optim="paged_adamw_8bit",
            output_dir=str(PASTA_CHECKPOINTS / agente / "treino_em_andamento"),
            logging_steps=10,
        ),
    )

    resultado_treino = trainer.train()

    caminho_final = PASTA_CHECKPOINTS / agente / "atual"
    modelo.save_pretrained(str(caminho_final))
    tokenizer.save_pretrained(str(caminho_final))

    return {
        "agente": agente,
        "modelo_base": modelo_base,
        "hiperparametros": HIPERPARAMETROS_PADRAO,
        "loss_final": resultado_treino.training_loss,
        "caminho_checkpoint": str(caminho_final),
        "data": datetime.now().isoformat(),
    }


def ciclo_completo_fim_de_semana(desafios_aprovados: list[dict]) -> dict:
    """Orquestra o fluxo completo: executa desafios -> valida -> agrupa
    dataset -> verifica limiar -> versiona checkpoint -> treina (se
    aplicável). Espelha a seção 3 do system_prompt_self_trainer.md."""
    resultados = executar_desafios(desafios_aprovados)

    total = len(resultados)
    aprovados = sum(1 for r in resultados if r.aprovado)
    taxa_reprovacao = 1 - (aprovados / total) if total else 0

    relatorio: dict = {
        "total_desafios": total,
        "aprovados": aprovados,
        "taxa_reprovacao": round(taxa_reprovacao, 2),
        "fine_tunes_disparados": [],
        "fine_tunes_adiados": [],
    }

    if taxa_reprovacao > TAXA_MAXIMA_REPROVACAO_ACEITAVEL:
        relatorio["aviso"] = (
            f"Taxa de reprovação de {taxa_reprovacao:.0%} acima do limite aceitável "
            f"({TAXA_MAXIMA_REPROVACAO_ACEITAVEL:.0%}). Revise a formulação dos "
            "desafios antes de confiar no pouco que passou."
        )

    volume_por_agente = agrupar_dataset_incremental(resultados)

    for agente, volume in volume_por_agente.items():
        if volume < LIMIAR_MINIMO_TREINO:
            relatorio["fine_tunes_adiados"].append(
                {
                    "agente": agente,
                    "volume_atual": volume,
                    "limiar_minimo": LIMIAR_MINIMO_TREINO,
                    "motivo": "Volume insuficiente — continuar acumulando exemplo aprovado.",
                }
            )
            continue

        caminho_backup = versionar_checkpoint_atual(agente)
        caminho_dataset = PASTA_DATASETS_INCREMENTAIS / f"{agente}.jsonl"
        resultado_treino = disparar_fine_tune(agente, caminho_dataset)
        resultado_treino["checkpoint_anterior_versionado_em"] = str(caminho_backup)
        relatorio["fine_tunes_disparados"].append(resultado_treino)

    PASTA_RELATORIOS_TREINO.mkdir(parents=True, exist_ok=True)
    selo = datetime.now().strftime("%Y%m%d_%H%M%S")
    with open(PASTA_RELATORIOS_TREINO / f"relatorio_{selo}.json", "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2, default=str)

    return relatorio


if __name__ == "__main__":
    # exemplo mínimo — na prática, os desafios vêm aprovados do
    # Agente-Revisor-Qualidade (modo híbrido, com checagem do usuário)
    desafios_exemplo = [
        {
            "id": "desafio_vidro_fosco_01",
            "agente": "produto_blender",
            "instrucao_desafio": (
                "Analise 5 referências de reflexo especular bem-feito em "
                "vidro fosco e ajuste a receita de roughness/intensidade de luz."
            ),
        },
    ]
    relatorio_final = ciclo_completo_fim_de_semana(desafios_exemplo)
    print(json.dumps(relatorio_final, ensure_ascii=False, indent=2, default=str))
