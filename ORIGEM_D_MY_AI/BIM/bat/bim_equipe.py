"""Conselho técnico sob demanda para tarefas complexas do BIM."""
from __future__ import annotations

import concurrent.futures
import bim_provedores


PAPEIS = {
    "planejador": "Quebre o objetivo em etapas verificáveis e preserve o que já funciona.",
    "seguranca": "Procure riscos, ações destrutivas, segredos e permissões. Proponha limites seguros.",
    "qualidade": "Defina testes objetivos, critérios de aceite e maneiras de detectar regressões.",
    "revisor": "Procure lacunas e inconsistências na solução. Seja direto e prático.",
}


def consultar(objetivo: str, contexto: str = "") -> dict:
    if not str(objetivo or "").strip():
        return {"ok": False, "erro": "objetivo vazio"}
    base = "Objetivo do usuário:\n%s\n\nContexto disponível:\n%s" % (objetivo.strip(), contexto[-12000:])

    def um(item):
        papel, instrucao = item
        try:
            texto = bim_provedores.conversar([
                {"role": "system", "content": "Você é o agente %s da equipe BIM. %s Não execute ações; produza parecer." % (papel, instrucao)},
                {"role": "user", "content": base},
            ], num_predict=500)
            return {"papel": papel, "ok": True, "parecer": texto.strip()}
        except Exception as e:
            return {"papel": papel, "ok": False, "erro": str(e)[:240]}

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        pareceres = list(ex.map(um, PAPEIS.items()))
    return {"ok": any(x["ok"] for x in pareceres), "objetivo": objetivo, "pareceres": pareceres}
