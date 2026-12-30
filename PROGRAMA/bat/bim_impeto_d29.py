"""D29 — local, opt-in, conversation around a single pre-approved D28 mission.

This adapter adds clarification/review/status, not new authority. The trusted
host supplies a configured GerenteHost; text cannot select a path or grant.
No supervisor, job scheduler, shell, automatic start or model is created here.
"""
import re
import threading
import unicodedata
from impeto.gerente import GerenteHost

_SCOPE = {"files.list", "files.line_count"}

def _normal(text):
    return " ".join("".join(c for c in unicodedata.normalize("NFD", text.lower())
                            if unicodedata.category(c) != "Mn").split())

class ManagerConversation:
    """One trusted host session; use the existing D26 Gerente confirmation."""
    def __init__(self, gerente, host, *, approved=False):
        if approved is not True or not isinstance(host, GerenteHost):
            raise PermissionError("Provisionamento local explícito necessário.")
        review = host.review()
        mission = review["mission"]
        criteria = mission["criteria"]
        if (mission["allowed_effects"] != ["read_only"]
                or set(mission["allowed_capabilities"]) != _SCOPE
                or len(criteria) != 1
                or criteria[0]["predicate_id"] != "files.locate_lines"
                or not review["service_config"].get("cain")
                or host.status()["event"]["status"] != "not_admitted"):
            raise PermissionError("Perfil D29 restrito: busca por linhas, sessão nova e CAIN configurado.")
        if getattr(gerente, "_IMPETO", None) is not None or gerente.aguardando():
            raise PermissionError("Gerente ocupado, não substituir sessão.")
        self._g, self._host = gerente, host
        self._lock = threading.RLock()
        self._review = review
        self._minimum = criteria[0]["arguments"]["min_lines"]
        self._phase = "objective"
        gerente.configurar_impeto(host, aprovado=True)

    def close(self, *, approved=False):
        """Detach only; never stops or resumes any work."""
        if approved is not True:
            raise PermissionError("Desvínculo exige autorização.")
        with self._lock:
            if getattr(self._g, "_IMPETO", None) is self._host:
                self._g.configurar_impeto(None, aprovado=True)
            self._phase = "closed"

    def _status(self):
        state = self._host.status()
        event = state["event"]
        if event["status"] == "not_admitted":
            return {"status": "not_admitted", "activity": None}
        report = event["mission"]["report"]
        receipts = [task["receipt"] for task in report["tasks"]
                    if task.get("receipt") and task.get("state") == "succeeded"]
        status = report["status"]
        # Never equate a started event or exhausted batch with objective success.
        completed = status == "completed" and bool(receipts)
        ring = ("pulse_green" if completed else "red" if status in ("failed", "cancelled")
                else "amber" if state["service"]["state"] in ("stopped", "faulted")
                else "cyan")
        return {"status": status, "activity": {
            "id": event["event_id"], "label": "Busca por linhas",
            "state": status, "ring": ring, "receipts": len(receipts),
            "replans": [p["source"] for p in report.get("discovery", {}).get("replans", [])],
            "objective_verified": completed}}

    def route(self, payload):
        if type(payload) is not dict or set(payload) != {"text"}:
            raise ValueError("A rota aceita somente texto de conversa.")
        raw = payload["text"]
        if type(raw) is not str or not raw.strip() or len(raw) > 800:
            raise ValueError("Texto inválido.")
        text = _normal(raw)
        with self._lock:
            if self._phase == "closed" or getattr(self._g, "_IMPETO", None) is not self._host:
                raise PermissionError("Sessão não vinculada.")
            if text in ("status", "impeto status", "como esta a tarefa"):
                return {"message": "Estado observado no ÍMPETO.", **self._status()}
            if text in ("nao", "cancelar"):
                if self._phase == "review":
                    self._g.tratar("não")
                state = self._status()
                if state["status"] == "not_admitted":
                    self._phase = "objective"
                    return {"message": "Proposta cancelada.", **state}
                return {"message": "A missão já foi admitida; cancelamento operacional exige o controle existente.", **state}
            if self._phase == "review":
                if text != "confirmo impeto" or "?" in raw:
                    return {"message": "Confirme especificamente a proposta, ou diga não.", **self._status()}
                # D26 owns the minimum wait, expiration, revision and single consumption.
                result = self._g.tratar(raw)
                state = self._status()
                if state["status"] != "not_admitted":
                    self._phase = "admitted"
                elif not self._g.aguardando():
                    self._phase = "objective"
                return {"message": ("Admissão registrada; acompanhe a atividade." if state["activity"]
                                    else "Não houve admissão. Confira a proposta antes de confirmar."),
                        "gerente": result, **state}
            if self._phase == "admitted":
                return {"message": "Esta sessão tem uma única missão; nova tarefa exige provisionamento.", **self._status()}
            if self._phase == "objective":
                # A bounded grammar, not a general intent classifier or command executor.
                if not re.fullmatch(r"(?:quero |preciso |por favor )?(?:localizar|encontrar|procurar|ache|encontre|localize) (?:um |o )?arquivo(?: com (?:pelo menos |no minimo )?[0-9]+ linhas)?[.!?]?", text):
                    return {"message": "Neste perfil posso localizar um arquivo por número de linhas, apenas no escopo já aprovado. Qual é o objetivo?", "phase": self._phase, **self._status()}
                n = re.search(r"([0-9]+) linhas", text)
                if n is None:
                    self._phase = "clarify"
                    return {"message": "Qual é o mínimo de linhas?", "phase": self._phase, **self._status()}
                requested = int(n.group(1))
            else:
                n = re.fullmatch(r"([0-9]+)(?: linhas)?[.!]?", text)
                if n is None:
                    return {"message": "Informe somente o número mínimo de linhas, ou cancele.", "phase": self._phase, **self._status()}
                requested = int(n.group(1))
            if requested != self._minimum:
                self._phase = "clarify"
                return {"message": f"O critério {requested} não está autorizado nesta sessão; o critério provisionado é {self._minimum}. Não alterei a missão.", "phase": self._phase, **self._status()}
            current = self._host.review()
            if current != self._review:
                raise PermissionError("Revisão mudou.")
            plan = self._g.tratar("impeto iniciar")
            if not isinstance(plan, dict) or (plan.get("feito") or {}).get("revisao") != current:
                raise PermissionError("Gerente não apresentou revisão íntegra.")
            self._phase = "review"
            return {"message": "Proposta: listar candidatos no escopo autorizado, verificar linhas, consultar CAIN se necessário para reordenar alternativas, comprovar resultado e replanejar se couber no orçamento. Somente leitura. Confirme especificamente após revisar.",
                    "phase": self._phase, "review": current, **self._status()}
