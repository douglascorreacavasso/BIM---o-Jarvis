"""BIM LOTE50 progress watchdog (observational only).

No dispatcher, process termination, lock probing, source traversal, DB writes
or resource-policy changes. Observe the already validated worker receipt and
cumulative counters at the supervisor's existing 30 s cadence.
"""
from __future__ import annotations
from collections import deque
from datetime import datetime, timezone
import math
import re

SCHEMA = "bim-mining-progress-watchdog/1"
MAX_SAMPLES = 8
POLL_MIN = 15.0
POLL_MAX = 75.0
STALE_SECONDS = 150.0
FRESH_SECONDS = 90.0
OPEN_SECONDS = 90.0
IDLE_STALE_SECONDS = 180.0
COUNTERS = ("cpu_seconds", "read_count", "write_count", "read_bytes", "write_bytes")
CHECKPOINTS = {"inventory_checkpoint", "processing_checkpoint"}
TERMINAL = "extraction_pass_terminal"
ACTIVE = {"inventory_in_progress", "processing", "waiting_resources"}

def number(x, lower=0, upper=None):
    if type(x) not in (int, float):
        return False
    try:
        return math.isfinite(x) and x >= lower and (upper is None or x <= upper)
    except (OverflowError, ValueError, TypeError):
        return False

def resource_sample(value, cpu_key):
    if not isinstance(value, dict):
        return None
    cpu, ram, disk = (value.get(cpu_key), value.get("ram_gib"), value.get("e_free_gib"))
    if not (number(cpu, upper=100) and number(ram) and number(disk)):
        return None
    return {"cpu_pct": cpu, "ram_gib": ram, "e_free_gib": disk}

def resource_open(r):
    return None if r is None else r["cpu_pct"] <= 55 and r["ram_gib"] >= 6.5 and r["e_free_gib"] >= 30

def receipt_time(utc):
    if not isinstance(utc, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", utc):
        return None
    try:
        return datetime.strptime(utc, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
    except (ValueError, OverflowError, OSError):
        return None

def counts(receipt, key, width):
    raw = receipt.get(key)
    if not isinstance(raw, list) or len(raw) > 64:
        return None
    out = {}
    for row in raw:
        if not isinstance(row, (tuple, list)) or len(row) != width:
            return None
        state = row[0]
        if not isinstance(state, str) or not re.fullmatch(r"[a-z_]{1,64}", state) or state in out:
            return None
        if any(type(i) is not int or not 0 <= i <= 2**63-1 for i in row[1:]):
            return None
        out[state] = tuple(row[1:])
    return out

def counter_signature(dirs, files):
    if dirs is None or files is None:
        return None
    return (
        tuple(sorted(dirs.items())),
        tuple(sorted(files.items())),
    )

def progress_kind(previous, current):
    """Counts only. Holds or inventory discovery are not claims of extraction."""
    if previous is None:
        return "baseline"
    if previous == current:
        return "unchanged"
    pd, pf = map(dict, previous)
    cd, cf = map(dict, current)
    if (sum(v[0] for v in cd.values()) < sum(v[0] for v in pd.values())
            or sum(v[0] for v in cf.values()) < sum(v[0] for v in pf.values())
            or any(cf.get(k, (0, 0))[0] < pf.get(k, (0, 0))[0] for k in ("extracted", "duplicate_extracted_reference"))):
        return "counter_regression"
    for k in ("extracted", "duplicate_extracted_reference"):
        if cf.get(k, (0, 0))[0] > pf.get(k, (0, 0))[0]:
            return "extraction_or_reference_advanced"
    if cd.get("complete", (0,))[0] > pd.get("complete", (0,))[0]:
        return "inventory_advanced"
    if cf.get("pending", (0, 0))[0] < pf.get("pending", (0, 0))[0]:
        return "queue_reclassified"
    return "counters_changed"

def neutral(now, state, reason):
    return {"schema": SCHEMA, "state": state, "reason": reason, "observed_at": now,
            "worker_receipt_utc": None, "receipt_age_s": None, "open_window_s": 0,
            "distinct_receipts": 0, "observations": 0, "activity": "unknown",
            "progress_kind": "unverified", "guards": {},
            "recommended_action": "observe", "actual_action": "none",
            "approved_for_restart": False}

def observe_process(pid, exe, script):
    """Read-only cumulative counters from an exact process identity, no command persisted."""
    import psutil
    from pathlib import Path
    if type(pid) is not int or pid <= 0:
        return None
    try:
        p = psutil.Process(pid)
        with p.oneshot():
            started = p.create_time()
            args = p.cmdline()
            if Path(p.exe()).resolve() != exe or len(args) != 3 or args[1] != "-B" or Path(args[2]).resolve() != script:
                return None
            cpu = p.cpu_times()
            status = p.status()
            try:
                io = p.io_counters()
            except (psutil.Error, OSError, AttributeError):
                return {"pid": pid, "created": started, "status": status, "cpu_seconds": cpu.user + cpu.system}
            out = {"pid": pid, "created": started, "status": status, "cpu_seconds": cpu.user + cpu.system}
            out.update({k: getattr(io, k, None) for k in COUNTERS if k != "cpu_seconds"})
        # A reuse during sampling invalidates the observation.
        if psutil.Process(pid).create_time() != started:
            return None
        return out
    except (psutil.Error, OSError, ValueError, TypeError):
        return None

def valid_process(process, pid):
    return isinstance(process, dict) and process.get("pid") == pid and number(process.get("created"), 0) and isinstance(process.get("status"), str)

def process_activity(before, current):
    if before is None or not valid_process(current, before.get("pid")):
        return "unknown"
    if before.get("created") != current.get("created") or before.get("pid") != current.get("pid"):
        return "unknown"
    deltas = {}
    invalid = False
    for k in COUNTERS:
        a, b = before.get(k), current.get(k)
        if not (number(a) and number(b)) or b < a:
            invalid = True
            continue
        deltas[k] = b - a
    if deltas.get("cpu_seconds", 0) >= 0.05 or any(deltas.get(k, 0) > 0 for k in COUNTERS if k != "cpu_seconds"):
        return "active"
    if invalid:
        return "unknown"
    # Very tiny CPU changes alone are not proof of quiescence.
    if deltas["cpu_seconds"] > 0:
        return "unknown"
    return "idle"

class ProgressWatchdog:
    """Bounded in-memory window; restarts/gaps/PID changes require fresh evidence."""
    def __init__(self):
        self.reset()

    def reset(self):
        self.samples = deque(maxlen=MAX_SAMPLES)
        self.identity = None
        self.last_signature = None
        self.last_receipt = None

    def observe(self, receipt, supervisor_resource, process, now):
        if not number(now) or not isinstance(receipt, dict):
            self.reset()
            return neutral(now if number(now) else None, "telemetry_invalid", "Telemetria inválida; não é prova de bloqueio.")
        pid, state, utc = receipt.get("pid"), receipt.get("state"), receipt.get("utc")
        t = receipt_time(utc)
        if t is None or t > now + 5:
            self.reset()
            return neutral(now, "receipt_time_invalid", "Horário do recibo ausente/inválido; progresso não verificável.")
        age = max(0.0, now - t)
        dirs, files = counts(receipt, "directory_progress", 2), counts(receipt, "file_status", 3)
        signature = counter_signature(dirs, files)
        if signature is None:
            self.reset()
            return neutral(now, "counter_invalid", "Contadores inválidos; não inferir avanço ou paralisação.")
        super_r = resource_sample(supervisor_resource, "cpu_pct")
        worker_r = resource_sample(receipt.get("resources"), "cpu")
        extra = receipt.get("extra")
        trigger_r = resource_sample(extra.get("trigger"), "cpu") if isinstance(extra, dict) and state == "waiting_resources" else None
        worker_fresh = age <= FRESH_SECONDS
        super_open, worker_open, trigger_open = map(resource_open, (super_r, worker_r, trigger_r))
        guard = {"supervisor_open": super_open, "worker_report_open": worker_open,
                 "worker_trigger_open": trigger_open, "worker_report_fresh": worker_fresh,
                 "supervisor_sample": super_r, "worker_report_sample": worker_r,
                 "worker_trigger_sample": trigger_r}
        # Only the worker trigger is the actual reason for a waiting_resources report.
        actual_worker_closed = worker_fresh and (trigger_open is False if state == "waiting_resources" else worker_open is False)
        # Fresh waiting with missing trigger is ambiguous, not evidence of safe waiting or of a stall.
        guard_sample_open = super_open is True and not actual_worker_closed and (
            (trigger_open is True and worker_open is True) if worker_fresh and state == "waiting_resources"
            else (worker_open is True) if worker_fresh else True
        )
        good_process = valid_process(process, pid)
        if good_process and (process["created"] > now + 5 or t + 5 < process["created"]):
            self.reset()
            return neutral(now, "receipt_predates_process", "Recibo não corresponde ao início da identidade atual; aguardar novo recibo.")
        ident = (pid, process["created"]) if good_process else None
        last = self.samples[-1] if self.samples else None
        # Strict identity and chronological cadence: no duplicate or long gap contributes evidence.
        if ident is not None and self.identity != ident:
            self.reset()
            last = None
            self.identity = ident
        if last and (now < last["now"] or now - last["now"] > POLL_MAX or t < last["receipt"]):
            self.reset()
            last = None
            self.identity = ident
        if not good_process:
            self.reset()
            last = None
        # Identical source timestamp cannot be interpreted as a second independent receipt.
        if self.last_receipt == t and self.last_signature is not None and self.last_signature != signature:
            self.reset()
            return neutral(now, "receipt_conflict", "Mesmo horário com contadores diferentes; recibo inconsistente.")
        kind = progress_kind(self.last_signature, signature)
        previous = last["process"] if last else None
        interval_activity = process_activity(previous, process) if good_process else "unknown"
        # Only one observation per normal interval; quick duplicate reads remain diagnostics alone.
        if good_process and (not last or now - last["now"] >= POLL_MIN):
            self.samples.append({"now": now, "receipt": t, "signature": signature, "guard_open": guard_sample_open,
                                 "activity": interval_activity, "process": dict(process)})
            self.last_receipt, self.last_signature = t, signature
        # Build a contiguous recent no-advance run; guard closures or activity reset its usable streak.
        stable = []
        for sample in reversed(self.samples):
            if sample["signature"] != signature or not sample["guard_open"]:
                break
            stable.append(sample)
        stable.reverse()
        samples = len(stable)
        open_window = stable[-1]["now"] - stable[0]["now"] if samples > 1 else 0
        distinct = len({sample["receipt"] for sample in stable})
        idle_window = samples >= 2 and all(s["activity"] == "idle" for s in stable[1:])
        activity = interval_activity
        active_window = any(s["activity"] == "active" for s in stable[1:])
        result = neutral(now, "observing", "Aguardando novas amostras do processo e do recibo.")
        result.update(worker_receipt_utc=utc, receipt_age_s=round(age, 3), open_window_s=round(open_window, 3),
                      distinct_receipts=distinct, observations=samples, activity=activity, progress_kind=kind,
                      guards=guard)

        def done(code, reason, recommendation="observe"):
            result.update(state=code, reason=reason, recommended_action=recommendation)
            return result

        if state == TERMINAL:
            return done("terminal_reported", "Recibo terminal; aguardar saída do processo. Retidos não equivalem a absorção.")
        if state in CHECKPOINTS:
            return done("checkpoint_reported", "Checkpoint declarado; aguardar saída natural e revalidar o recibo.")
        if state not in ACTIVE:
            return done("worker_state_unknown", "Estado do trabalhador fora do fluxo observável; revisar.", "review")
        if not good_process:
            return done("process_telemetry_unavailable", "Identidade/contadores do processo indisponíveis; não presumir trava.")
        if process["status"] in ("stopped", "tracing-stop", "zombie", "dead"):
            return done("process_blocked_reported", "SO informa processo suspenso/finalizando; revisar sem reiniciar.", "review")
        if kind == "counter_regression":
            return done("counter_regression", "Contadores regrediram na mesma identidade; não atribuir progresso, revisar recibo.", "review")
        if kind not in ("baseline", "unchanged"):
            if not worker_fresh:
                return done("stale_counter_change", "Contadores alterados em recibo antigo; aguardar confirmação atual.")
            return done("progress_observed", "Contadores mudaram; avanço registrado sem confundir retenção com extração.")
        if actual_worker_closed:
            return done("waiting_resource_guard", "A guarda medida pelo trabalhador bloqueou; observar nova medição.")
        if super_open is False:
            return done("resource_pressure", "Amostra do supervisor ainda fora da guarda; não presumir travamento.")
        if super_open is None:
            return done("resource_unknown", "Amostra da guarda do supervisor inválida; revisar telemetria.")
        if worker_fresh and state == "waiting_resources" and trigger_open is None:
            return done("worker_trigger_missing", "Recibo de espera sem a medição que a motivou; não presumir trava.")
        if worker_fresh and state == "waiting_resources" and worker_open is False:
            return done("worker_resource_disagreement", "Medições do trabalhador divergem; aguardar novas amostras.")
        if age >= STALE_SECONDS:
            if active_window or activity == "active":
                if age >= 300 and open_window >= IDLE_STALE_SECONDS and samples >= 7:
                    return done("review_stale_active", "Recibo sem atualizar há pelo menos 300s e há atividade de CPU/E/S; revisar etapa pesada ou emissor de recibos, sem afirmar trava.", "review")
                return done("stale_with_activity", "Recibo atrasado, mas há atividade de CPU/E/S; fase intermediária possível.")
            if idle_window and open_window >= IDLE_STALE_SECONDS and samples >= 7:
                return done("review_stale_idle", "Recibo atrasado, ausência de avanço e inatividade amostrada por pelo menos 180s; revisão necessária.", "review")
            return done("stale_receipt_observing", "Recibo atrasado; ainda sem janela e evidência suficientes para concluir trava.")
        if state == "waiting_resources":
            if distinct >= 4 and samples >= 4 and open_window >= OPEN_SECONDS:
                return done("review_waiting_open", "Quatro recibos novos de espera com gatilho e guardas amostradas abertas, sem avanço; estado contraditório, revisar retomada.", "review")
            return done("waiting_recheck", "Guarda do supervisor aberta; aguardar medição do trabalhador e progresso real.")
        if open_window >= OPEN_SECONDS and distinct >= 4:
            if active_window or activity == "active":
                if open_window >= IDLE_STALE_SECONDS and distinct >= 7:
                    return done("review_active_no_progress", "Há atividade de CPU/E/S, mas sete recibos novos sem mudança de contadores por 180s; revisar etapa pesada ou ciclo, sem afirmar trava.", "review")
                return done("active_without_progress", "Há atividade de CPU/E/S sem mudança de contadores; não é prova de trava.")
            if idle_window and samples >= 4:
                return done("review_no_progress", "Quatro recibos recentes, guardas amostradas abertas e sem avanço/atividade; revisar antes de qualquer recuperação.", "review")
            if open_window >= IDLE_STALE_SECONDS and distinct >= 7:
                return done("review_telemetry", "Sete recibos novos sem avanço e atividade não demonstrável; revisar telemetria, sem concluir bloqueio.", "review")
            return done("progress_unverified", "Sem avanço em contadores, mas atividade incompleta; revisar telemetria.")
        return done("observing", "Processo presente; aguardar evidência de avanço, guarda e atividade.")
