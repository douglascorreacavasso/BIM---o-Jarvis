"""MOTRIZ proactivity: bounded observation and accountable next step.
Never dispatches a command, reads a source artifact, writes a queue/DB,
authorizes a campaign, or promotes inferred metadata to genuine motors.
"""
import argparse
from contextlib import closing
import json
import hashlib
import math
import os
from pathlib import Path
import sqlite3
import time
from motriz_intake import PROTECTED_PATH
from motriz_contract_reader import REQUIRED, OPTIONAL

SCHEMA = "bim-motriz-proactivity/1"
MAX_STATUS = 262144
MAX_AGE = 95
RECEIPT = "motriz-proactivity.json"
QUEUE_STATES = {"descoberto", "selecionado", "melhorado", "testado", "aprovado",
                "registrado", "publicado", "hold"}


def read_json(path):
    if path.stat().st_size > MAX_STATUS:
        raise ValueError("status exceeds bound")
    return json.loads(path.read_text(encoding="utf-8-sig"))


def number(v):
    return type(v) in (int, float) and math.isfinite(v)


def fresh(status, now):
    return (isinstance(status, dict) and status.get("schema") == "bim-motriz-supervisor/1"
            and number(status.get("updated")) and -5 <= now-status["updated"] <= MAX_AGE
            and type(status.get("pid")) is int and status["pid"] > 0
            and status.get("enabled") is True)


def resource_ok(status):
    r = status.get("resources")
    return (isinstance(r, dict) and all(number(r.get(k)) for k in
            ("cpu_pct", "ram_gib", "e_free_gib")) and 0 <= r["cpu_pct"] < 55
            and r["ram_gib"] >= 6.5 and r["e_free_gib"] >= 30)


def inventory_contracts(db, seconds=12):
    """Read only index metadata from extracted candidates. Never open artifacts.
    LOTE50 classifies JSON by directory terms, so cat.1 alone would miss
    genuine declarations. Neither matching shape nor path proves rights.
    """
    start = time.monotonic()
    with closing(sqlite3.connect(Path(db).resolve(strict=True).as_uri()+"?mode=ro", uri=True,
                         timeout=1.0)) as connection:
        connection.execute("PRAGMA query_only=ON")
        connection.create_function("unprotected", 1, lambda p: int(isinstance(p,str)
                      and not PROTECTED_PATH.search(p)), deterministic=True)
        connection.set_progress_handler(lambda: int(time.monotonic()-start>seconds), 2000)
        rows = connection.execute("""
            SELECT category,size,sha,result FROM files
            WHERE category BETWEEN 1 AND 7 AND state='extracted'
              AND replace(lower(path),char(92),'/') LIKE '%/motor.json'
              AND unprotected(path)=1 LIMIT 101
        """).fetchall()
    if len(rows)>100:raise ValueError("candidate review exceeds bound")
    compatible=0; hashes=set(); cat1=0
    for cat,size,sha,result in rows:
        cat1 += int(cat==1)
        if type(size) is not int or not 0<size<=256000 or not isinstance(sha,str) or len(sha)!=64:
            continue
        try:
            if not isinstance(result,str) or len(result)>MAX_STATUS:continue
            fields=json.loads(result).get("field_shapes")
            if not isinstance(fields,dict) or not REQUIRED<=set(fields)<=REQUIRED|OPTIONAL:continue
        except (TypeError,ValueError,AttributeError):continue
        compatible+=1;hashes.add(sha)
    return {"extracted_cat1":cat1, "indexed_candidates":len(rows), "shape_compatible":compatible,
            "unique_shape_compatible":len(hashes), "scan_state":"completed"}

def diagnose(status, index=None, *, now=None):
    now = time.time() if now is None else now
    base = {"schema": SCHEMA, "updated": now, "supervisor_pid": None,
            "source_updated": None, "state": "waiting_evidence",
            "detail": "Estado do supervisor ainda nao comprovado.",
            "next_step": "Verificar status recente do supervisor.",
            "dispatch_authorized": False, "publication_authorized": False,
            "verified_contracts": 0, "native_actions": 0, "scan_state": "not_attempted",
            "extracted_cat1": None, "indexed_candidates": None, "shape_compatible": None,
            "unique_shape_compatible": None}
    if not fresh(status, now):
        return base
    base.update(supervisor_pid=status["pid"], source_updated=status["updated"])
    mining = status.get("mining")
    m = status.get("motriz")
    if not isinstance(m,dict) or not isinstance(mining,dict):
        return base
    q=m.get("queue_counts")
    c=m.get("campaign")
    if (not isinstance(q,dict) or set(q)!=QUEUE_STATES or
        any(type(x) is not int or x<0 for x in q.values()) or
        type(m.get("queue_total")) is not int or sum(q.values())!=m["queue_total"] or
        not isinstance(c,dict)):
        base.update(detail="Contabilidade da fila nativa nao comprovada.")
        return base
    base.update(queue_total=m["queue_total"], pending_review=q["descoberto"]+q["hold"],
                audited_pending=m.get("audited_pending"), campaign_remaining=c.get("remaining"),
                campaign_status=c.get("status"))
    if m.get("phase") in ("running","starting","request_sent","pause_requested"):
        base.update(state="observing_native", detail="Rodada nativa em curso.",
                    next_step="Acompanhar recibos sem disparar outra rodada.")
        return base
    if m.get("uncertain_action") is not None or c.get("manual_paused") is True:
        base.update(state="waiting_native_review",detail="Pausa ou acao incerta preservada.",
                    next_step="Aguardar reconciliacao do processo nativo.")
        return base
    if not resource_ok(status):
        base.update(state="waiting_resources",detail="Guardas de recursos nao atendidas.",
                    next_step="Reavaliar CPU, RAM e espaco, sem reduzir guardas.")
        return base
    if isinstance(index,dict) and index.get("scan_state")=="completed" and all(
            type(index.get(k)) is int and index[k]>=0 for k in ("extracted_cat1","indexed_candidates","shape_compatible","unique_shape_compatible")):
        base.update({k:index[k] for k in ("extracted_cat1","indexed_candidates","shape_compatible","unique_shape_compatible","scan_state")})
    else:
        base.update(scan_state="unavailable", next_step="Rever o indice LOTE50 somente leitura.")
    if base["scan_state"]=="unavailable":
        base.update(state="waiting_index_review", detail="Leitura do indice indisponivel; nenhuma acao nativa disparada.",
                    next_step="Repetir leitura no proximo ciclo com guardas; se persistir, revisar indice LOTE50.")
        return base
    if (c.get("status") in ("completed","expired") or
            (type(c.get("remaining")) is int and c["remaining"]==0)):
        base.update(state="waiting_campaign_decision",
                    detail="Campanha anterior esgotada; %s pendencias de revisao." % base["pending_review"],
                    next_step="Solicitar nova campanha limitada somente apos contrato, proveniencia, direitos e deduplicacao confirmados.")
        if base["indexed_candidates"] is not None and base["shape_compatible"]==0:
            base.update(state="waiting_contract",
                        detail="Campanha esgotada; %s declaracoes indexadas, zero com os campos nativos requeridos." % base["indexed_candidates"],
                        next_step="Revisar as declaracoes indexadas por proveniencia, direitos e schema; acompanhar novas extracoes e propor campanha limitada.")
        elif base["indexed_candidates"] is not None:
            base.update(detail="Campanha esgotada; %s declaracoes com forma compativel, ainda sem prova de admissao." % base["shape_compatible"])
        return base
    base.update(state="waiting_native_review",detail="Autonomia nativa observada, nao ampliada.",
                next_step="Validar declaracoes e reconciliar comprovantes antes de nova acao.")
    return base


def project_receipt(receipt, status, now=None):
    """Display only a fresh, same-process read-only receipt; never overrides a live phase."""
    now=time.time() if now is None else now
    if not fresh(status,now) or not isinstance(receipt,dict) or receipt.get("schema")!=SCHEMA:
        return None
    if (receipt.get("supervisor_pid")!=status["pid"] or not number(receipt.get("updated"))
            or not -5<=now-receipt["updated"]<=370
            or not number(receipt.get("source_updated"))
            or receipt["source_updated"]>status["updated"]+5
            or receipt.get("dispatch_authorized") is not False
            or receipt.get("publication_authorized") is not False
            or receipt.get("native_actions")!=0):
        return None
    # Reject stale decision if native work/campaign progress changed.
    m=status.get("motriz") or {}; c=m.get("campaign") or {}
    if (receipt.get("campaign_remaining")!=c.get("remaining") or
        receipt.get("campaign_status")!=c.get("status") or
        m.get("phase") in ("running","starting","request_sent","pause_requested")):
        return None
    keys=("state","detail","next_step")
    if any(not isinstance(receipt.get(k),str) or len(receipt[k])>300 for k in keys):
        return None
    return {k:receipt[k] for k in keys}


def run(stage, db, *, now=None):
    status=read_json(stage/"status.json")
    current=time.time() if now is None else now
    index=None
    if fresh(status,current) and resource_ok(status):
        try:index=inventory_contracts(db)
        except (OSError,sqlite3.Error,ValueError):pass
    receipt=diagnose(status,index,now=current)
    digest=lambda v: hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    receipt["check_id"]=digest([receipt["supervisor_pid"],receipt["updated"],receipt["source_updated"]])
    receipt["decision_id"]=digest([receipt[k] for k in ("state","detail","next_step","indexed_candidates","shape_compatible")])
    out=stage/RECEIPT
    temp=stage/(RECEIPT+".tmp-"+str(os.getpid()))
    # Only own output; no production database/status/inbox changes.
    temp.write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
    os.replace(temp,out)
    return receipt


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",type=Path,required=True)
    p.add_argument("--db",type=Path,required=True)
    p.add_argument("--rounds",type=int,default=1,choices=range(1,13))
    p.add_argument("--interval",type=int,default=180)
    a=p.parse_args()
    if not 180<=a.interval<=300:p.error("interval 180..300 seconds required")
    for i in range(a.rounds):
        try:
            receipt=run(a.stage.resolve(strict=True),a.db)
            print(json.dumps(receipt,ensure_ascii=True),flush=True)
        except (OSError,ValueError,json.JSONDecodeError):
            break
        if i+1<a.rounds:time.sleep(a.interval)

if __name__=="__main__":
    main()
