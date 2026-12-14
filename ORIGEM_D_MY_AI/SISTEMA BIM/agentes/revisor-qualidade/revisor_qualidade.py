"""
revisor_qualidade.py — leitura de logs e geração do relatório semanal +
desafios pro Agente-Self-Trainer.

Lê o histórico já registrado pelo Orquestrador-Geral (/feedback/) e pelos
"padrões aprovados" (/padroes_aprovados/), aplica os critérios de
identificacao_de_padrao.md, e monta o relatório no formato da seção 6 do
system_prompt.md. A geração de TEXTO do desafio (linguagem natural,
seguindo formulacao_de_desafio.md) é feita pelo LLM orientado pelo
system_prompt.md — este script prepara os dados agregados que o LLM usa
como insumo, e estrutura o resultado final.
"""

import json
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

PASTA_FEEDBACK = Path("/feedback")
PASTA_PADROES_APROVADOS = Path("/padroes_aprovados")
PASTA_RELATORIOS = Path("/relatorios_semanais")

LIMITE_VOLUME_PADRAO = 3  # ocorrências na mesma semana pra contar como padrão
LIMITE_SEMANAS_RECORRENCIA = 2  # semanas consecutivas pra contar como recorrência


@dataclass
class MetricaAgente:
    agente: str
    semana: str
    total_outputs: int = 0
    aprovados: int = 0
    iteracoes_totais: int = 0

    @property
    def taxa_aprovacao(self) -> float:
        if self.total_outputs == 0:
            return 0.0
        return round(100 * self.aprovados / self.total_outputs, 1)

    @property
    def iteracoes_medias(self) -> float:
        if self.aprovados == 0:
            return 0.0
        return round(self.iteracoes_totais / self.aprovados, 2)


@dataclass
class CandidatoFraqueza:
    agente: str
    descricao_problema: str
    ocorrencias: int = 0
    semanas_observadas: list = field(default_factory=list)

    def eh_padrao_sistematico(self) -> bool:
        if self.ocorrencias >= LIMITE_VOLUME_PADRAO:
            return True
        if len(set(self.semanas_observadas)) >= LIMITE_SEMANAS_RECORRENCIA:
            return True
        return False


def _semana_iso(timestamp: datetime) -> str:
    ano, semana, _ = timestamp.isocalendar()
    return f"{ano}-W{semana:02d}"


def carregar_logs_feedback(desde: datetime) -> list[dict]:
    """Carrega todos os arquivos de feedback do Orquestrador-Geral desde a
    data informada (ex. início da semana atual ou das últimas 2 semanas,
    pra checagem de recorrência)."""
    logs = []
    if not PASTA_FEEDBACK.exists():
        return logs
    for caminho in PASTA_FEEDBACK.glob("*.json"):
        with open(caminho, encoding="utf-8") as f:
            dado = json.load(f)
        # assume nome de arquivo com timestamp embutido: <agente>_feedback_<timestamp>_iterN.json
        partes = caminho.stem.split("_feedback_")
        if len(partes) == 2:
            dado["agente"] = partes[0]
            try:
                selo = partes[1].split("_iter")[0]
                dado["timestamp"] = datetime.strptime(selo, "%Y%m%d_%H%M%S")
            except ValueError:
                dado["timestamp"] = None
        if dado.get("timestamp") and dado["timestamp"] >= desde:
            logs.append(dado)
    return logs


def calcular_metricas_por_agente(logs: list[dict], semana: str) -> dict[str, MetricaAgente]:
    """Agrupa logs por agente e calcula taxa de aprovação + iterações médias
    da semana especificada. Conta por TAREFA (cena/script), não por log de
    iteração individual — uma tarefa com 3 iterações até aprovar conta
    como 1 output aprovado com 3 iterações, não 3 outputs (ver armadilha
    em identificacao_de_padrao.md)."""
    tarefas_por_agente = defaultdict(dict)  # agente -> {id_tarefa: [logs]}

    for log in logs:
        if _semana_iso(log["timestamp"]) != semana:
            continue
        agente = log["agente"]
        # id_tarefa aproximado: usa o timestamp truncado por minuto como
        # proxy de "mesma tarefa" — numa integração real, o
        # Orquestrador-Geral deveria gravar um id_tarefa explícito no log
        id_tarefa = log["timestamp"].strftime("%Y%m%d_%H%M")
        tarefas_por_agente[agente].setdefault(id_tarefa, []).append(log)

    metricas = {}
    for agente, tarefas in tarefas_por_agente.items():
        metrica = MetricaAgente(agente=agente, semana=semana)
        metrica.total_outputs = len(tarefas)
        for id_tarefa, logs_da_tarefa in tarefas.items():
            logs_ordenados = sorted(logs_da_tarefa, key=lambda x: x.get("iteracao", 0))
            ultima = logs_ordenados[-1]
            if ultima.get("aprovado"):
                metrica.aprovados += 1
                metrica.iteracoes_totais += ultima.get("iteracao", 1)
        metricas[agente] = metrica

    return metricas


def comparar_com_semana_anterior(
    metricas_atual: dict[str, MetricaAgente], metricas_anterior: dict[str, MetricaAgente]
) -> dict[str, dict]:
    """Monta a comparação lado a lado pro formato da seção 6 do system_prompt.md."""
    comparacao = {}
    for agente, atual in metricas_atual.items():
        anterior = metricas_anterior.get(agente)
        if anterior:
            delta = round(atual.taxa_aprovacao - anterior.taxa_aprovacao, 1)
        else:
            delta = None  # sem dado da semana anterior pra comparar

        comparacao[agente] = {
            "semana_atual": {
                "total": atual.total_outputs,
                "aprovados": atual.aprovados,
                "taxa": atual.taxa_aprovacao,
                "iteracoes_medias": atual.iteracoes_medias,
            },
            "semana_anterior": {
                "total": anterior.total_outputs if anterior else None,
                "taxa": anterior.taxa_aprovacao if anterior else None,
            },
            "delta_pontos_percentuais": delta,
            "platô_ou_regressao": _classificar_tendencia(delta),
        }
    return comparacao


def _classificar_tendencia(delta: float | None) -> str | None:
    if delta is None:
        return None
    if delta <= -5:
        return "REGRESSÃO"
    if -3 <= delta <= 3:
        return "PLATÔ"
    return None


def identificar_candidatos_fraqueza(
    logs_duas_semanas: list[dict],
) -> list[CandidatoFraqueza]:
    """Agrupa críticas reprovadas por descrição similar (aproximação simples
    por palavra-chave — numa integração real, valeria usar o próprio LLM
    do Revisor-Qualidade pra agrupar por causa raiz, conforme
    identificacao_de_padrao.md, seção 'como classificar mesmo tipo de
    problema')."""
    candidatos: dict[tuple[str, str], CandidatoFraqueza] = {}

    for log in logs_duas_semanas:
        if log.get("aprovado"):
            continue
        agente = log["agente"]
        critica = log.get("critica", "")
        semana = _semana_iso(log["timestamp"])

        # chave de agrupamento simplificada — substituir por classificação
        # mais robusta (LLM-assistida) numa integração real
        chave = (agente, critica[:50])

        if chave not in candidatos:
            candidatos[chave] = CandidatoFraqueza(agente=agente, descricao_problema=critica)
        candidatos[chave].ocorrencias += 1
        candidatos[chave].semanas_observadas.append(semana)

    return [c for c in candidatos.values() if c.eh_padrao_sistematico()]


def gerar_relatorio_semanal(semana: str) -> dict:
    """Monta o pacote de dados agregados que o LLM (orientado pelo
    system_prompt.md) usa pra escrever o relatório em linguagem natural e
    formular os desafios finais (seção 6 do system prompt)."""
    inicio_semana = datetime.now() - timedelta(weeks=1)
    inicio_duas_semanas = datetime.now() - timedelta(weeks=2)

    logs_semana_atual = carregar_logs_feedback(desde=inicio_semana)
    logs_duas_semanas = carregar_logs_feedback(desde=inicio_duas_semanas)

    metricas_atual = calcular_metricas_por_agente(logs_semana_atual, semana)
    # semana anterior calculada a partir do mesmo conjunto de 2 semanas de logs
    semana_anterior = _semana_iso(inicio_duas_semanas)
    metricas_anterior = calcular_metricas_por_agente(logs_duas_semanas, semana_anterior)

    comparacao = comparar_com_semana_anterior(metricas_atual, metricas_anterior)
    candidatos_fraqueza = identificar_candidatos_fraqueza(logs_duas_semanas)

    return {
        "semana": semana,
        "comparacao_por_agente": comparacao,
        "candidatos_fraqueza": [
            {
                "agente": c.agente,
                "descricao": c.descricao_problema,
                "ocorrencias": c.ocorrencias,
                "semanas": list(set(c.semanas_observadas)),
            }
            for c in candidatos_fraqueza
        ],
    }


def salvar_relatorio(dados_relatorio: dict) -> Path:
    PASTA_RELATORIOS.mkdir(parents=True, exist_ok=True)
    caminho = PASTA_RELATORIOS / f"relatorio_{dados_relatorio['semana']}.json"
    with open(caminho, "w", encoding="utf-8") as f:
        json.dump(dados_relatorio, f, ensure_ascii=False, indent=2, default=str)
    return caminho


if __name__ == "__main__":
    semana_atual = _semana_iso(datetime.now())
    dados = gerar_relatorio_semanal(semana_atual)
    caminho_salvo = salvar_relatorio(dados)
    print(f"Relatório agregado salvo em {caminho_salvo}")
    print(f"Candidatos a fraqueza sistemática identificados: {len(dados['candidatos_fraqueza'])}")
    print("Próximo passo: o LLM orientado por system_prompt.md usa este JSON como")
    print("insumo para escrever o relatório em linguagem natural e formular os")
    print("desafios finais, seguindo documentos/formulacao_de_desafio.md.")
