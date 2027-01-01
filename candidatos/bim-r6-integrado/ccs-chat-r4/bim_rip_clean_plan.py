"""Evidence-gated native RIP clean-source planner. Never launches or grants development."""
import hashlib,json,os,re,subprocess,time,stat
from pathlib import Path
NODE_SHA="c6335d08331c23d68b9f2b18adb102002d76ef150b47248e954c507e0d033664"
HELPER_SHA="95f2c2cff7fb19e0f5de7ef6d9e6269d782365705934345b26bfa48936eb26e8"
SCHEMA="bim.rip-clean-evidence/1"
FLAGS={"legacyApproval":False,"executionAuthorized":False,"executionConfirmed":False,"objectiveComplete":False,"sourceChanges":0}
PID=re.compile(r"local-[a-f0-9]{64}\Z")
HEX=re.compile(r"[a-f0-9]{64}\Z")
JOB=re.compile(r"[a-z][a-z0-9-]{2,63}\Z")
STATES={
 "native_review_missing","historical_review_only","capability_scope_missing","capability_unverified","evidence_unverified",
 "not_attested","base_attestation_stale","base_attestation_unverified","base_attested_review_only","clean_objective_prepared",
 "pending_native_operation","candidate_review_only"
}
CLEAN={"capability_scope_missing","not_attested","base_attestation_stale","base_attestation_unverified","base_attested_review_only","clean_objective_prepared","pending_native_operation","candidate_review_only"}
ATTESTED={"base_attested_review_only","clean_objective_prepared","pending_native_operation","candidate_review_only"}
PENDING={"clean_objective_prepared","pending_native_operation","candidate_review_only"}
def unavailable(state="capability_unverified"):return {"schema":SCHEMA,"state":state,**FLAGS}
def _match(rx,v):return isinstance(v,str) and rx.fullmatch(v) is not None
def _receipt(prefix,v):return isinstance(v,str) and re.fullmatch(prefix+r"-[a-f0-9]{64}",v) is not None
def validate(v):
    """Reject unexpected fields/types rather than letting provider text become an instruction."""
    common={"schema","state",*FLAGS}
    identity={"capabilityCurrent","legacyHold","securityDetection","legacyId","admissionReceipt"}
    clean={"cleanId","reviewReceipt","sourceReceipt","sourceManifest"}
    att={"baseReceipt","baseManifest"};request={"requestId","objectiveSha","requestPhase"};candidate={"candidateReceipt","candidateManifest"}
    if not isinstance(v,dict) or v.get("schema")!=SCHEMA or v.get("state") not in STATES or any(type(v.get(k))!=type(x) or v.get(k)!=x for k,x in FLAGS.items()):return unavailable("evidence_unverified")
    state=v["state"];expect=common.copy()
    if state=="native_review_missing":expect.add("capabilityCurrent")
    if state=="historical_review_only" or state in CLEAN:
        expect.update(identity)
        if v.get("legacyHold") is not True or v.get("capabilityCurrent") is not True or type(v.get("securityDetection"))!=bool or not _match(PID,v.get("legacyId")) or not isinstance(v.get("admissionReceipt"),str) or not re.fullmatch(r"[a-f0-9-]{36}",v["admissionReceipt"]):return unavailable("evidence_unverified")
    if state in CLEAN:
        expect.update(clean)
        if not _match(PID,v.get("cleanId")) or v["cleanId"]==v["legacyId"] or not _receipt("review-source",v.get("reviewReceipt")) or not _receipt("source",v.get("sourceReceipt")) or not _match(HEX,v.get("sourceManifest")):return unavailable("evidence_unverified")
    if state in ATTESTED:
        expect.update(att)
        if not _receipt("attested",v.get("baseReceipt")) or not _match(HEX,v.get("baseManifest")):return unavailable("evidence_unverified")
    if state in PENDING:
        expect.update(request)
        if not isinstance(v.get("requestId"),str) or not re.fullmatch(r"[a-zA-Z0-9:_-]{1,128}",v["requestId"]) or not _match(HEX,v.get("objectiveSha")) or not isinstance(v.get("requestPhase"),str) or not re.fullmatch(r"[a-z_]{1,40}",v["requestPhase"]):return unavailable("evidence_unverified")
    if state=="candidate_review_only":
        expect.update(candidate)
        if not _receipt("candidate",v.get("candidateReceipt")) or not _match(HEX,v.get("candidateManifest")):return unavailable("evidence_unverified")
    if set(v)!=expect or ("capabilityCurrent" in v and v["capabilityCurrent"] is not True):return unavailable("evidence_unverified")
    return dict(v)
def _digest(path):
    a=path.lstat()
    if not stat.S_ISREG(a.st_mode) or path.is_symlink() or getattr(a,"st_file_attributes",0)&0x400 or not 0<a.st_size<=100_000_000:return None
    return hashlib.sha256(path.read_bytes()).hexdigest()
def observe_installed(job):
    if os.name!="nt" or not _match(JOB,job):return unavailable()
    try:
        node=Path(os.environ["ProgramFiles"])/"nodejs"/"node.exe"
        helper=Path(__file__).resolve().with_name("bim_rip_clean_observer.cjs")
        if _digest(node)!=NODE_SHA or _digest(helper)!=HELPER_SHA:return unavailable()
        env={k:v for k,v in os.environ.items() if k.upper() in {"SYSTEMROOT","WINDIR","LOCALAPPDATA","APPDATA","PROGRAMFILES","PATH","TEMP","TMP"}}
        proc=subprocess.run([str(node),str(helper)],input=json.dumps({"job":job}),text=True,encoding="utf8",capture_output=True,timeout=15,
              env=env,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0),shell=False)
        if proc.returncode or len(proc.stdout)>8192 or _digest(node)!=NODE_SHA or _digest(helper)!=HELPER_SHA:return unavailable()
        return validate(json.loads(proc.stdout))
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError):return unavailable()
ACTIONS={
 "historical_review_only":("source_evidence_missing","inspect_authorized_independent_source","Somente ficha histórica de revisão comprovada; localizar vínculo independente autorizado."),
 "not_attested":("authorization_required","request_native_base_attestation","Fonte limpa tem identidade própria; falta confirmar no RIP a atestação somente de fontes. Não executar o legado."),
 "base_attestation_stale":("reconcile_required","reconcile_current_base","Atestação anterior divergiu da fonte atual; reconciliar revisão e pedir confirmação nova apenas após verificar escopo."),
 "base_attestation_unverified":("reconcile_required","reconcile_native_evidence","RIP não confirmou a base atual; preservar fonte e HOLD, não executar."),
 "base_attested_review_only":("objective_required","prepare_native_objective","Atestação confirmada para revisão. Selecionar pedido de melhoria nativo no RIP; nenhuma execução liberada."),
 "clean_objective_prepared":("authorization_required","request_native_candidate_admission","Pedido preparado; falta admitir candidato de fonte independente pela confirmação nativa, não executar."),
 "candidate_review_only":("proof_capability_required","request_native_acceptance_provider","Candidato admitido para revisão; faltam critérios/possibilidade nativa de prova funcional independente. Não declarar concluído."),
 "pending_native_operation":("native_reconcile_required","reconcile_native_operation","Pedido nativo existente; verificar recibos do mesmo pedido antes de qualquer nova tentativa. Não duplicar."),
 "capability_scope_missing":("capability_missing","request_scoped_native_adapter","Vínculo independente existe, mas o adaptador nativo não cobre esta identidade."),
 "capability_unverified":("capability_missing","reconcile_native_capability","Capacidade atual do RIP não pôde ser confirmada; não chamar módulo divergente."),
 "evidence_unverified":("reconcile_required","reconcile_native_evidence","Recibos ou vínculo não comprovados. Preservar bloqueio e reconciliar."),
 "native_review_missing":("review_required","inspect_review_admission","Cadastro nativo de revisão ainda não confirmado.")
}
def uses_clean_lane(admission,evidence,previous=None):
    v=validate(evidence)
    # Existing native admission flow stays available when no review was registered yet.
    sticky=isinstance(previous,dict) and previous.get("schema")=="bim.rip-clean-plan/1" and isinstance(previous.get("facts"),dict) and previous["facts"].get("legacy_hold") is True
    return sticky or v["state"] in CLEAN or v["state"]=="historical_review_only" or (admission.get("security_detection_confirmed") is True and v["state"] not in {"native_review_missing"})
def plan(job,admission,evidence,previous=None,now=None):
    v=validate(evidence);state,action,message=ACTIONS[v["state"]]
    # Separate hold and positive identity; never use a legacy receipt as clean proof.
    prior=previous if isinstance(previous,dict) and previous.get("schema")=="bim.rip-clean-plan/1" and previous.get("job_id")==job and isinstance(previous.get("facts"),dict) else {}
    legacy=admission.get("security_detection_confirmed") is True or v.get("legacyHold") is True or prior.get("facts",{}).get("legacy_hold") is True
    facts={"legacy_hold":legacy,"clean_identity":v.get("cleanId"),"native_state":v["state"],
           "source_receipt":v.get("sourceReceipt"),"base_receipt":v.get("baseReceipt"),"request":v.get("requestId"),
           "request_phase":v.get("requestPhase"),"candidate_receipt":v.get("candidateReceipt")}
    key=hashlib.sha256(json.dumps([job,v,facts],sort_keys=True,separators=(",",":")).encode()).hexdigest()
    prev=prior
    same=prev.get("fingerprint")==key
    cycles=min(3,max(0,prev.get("same_cycles",0))+1) if same and type(prev.get("same_cycles"))==int else 1
    # Deterministic wait for user/proof capability. Only one manager review per unchanged evidence.
    retryable=state in {"reconcile_required","native_reconcile_required","capability_missing","source_evidence_missing","proof_capability_required"}
    invoked=bool(same and prev.get("manager_reviewed") is True)
    now=time.time() if now is None else now
    attempts=min(2,max(0,prev.get("manager_attempts",0))) if same and type(prev.get("manager_attempts")) is int else 0
    cooldown=prev.get("manager_retry_after",0) if same and type(prev.get("manager_retry_after")) in (int,float) else 0
    return {"schema":"bim.rip-clean-plan/1","job_id":job,"fingerprint":key,"same_cycles":cycles,"state":state,
          "next_action":action,"notice":not same,"invoke_manager":retryable and cycles>=3 and not invoked and attempts<2 and now>=cooldown,
          "manager_reviewed":invoked,"manager_attempts":attempts,"manager_retry_after":cooldown,"manager_result":prev.get("manager_result") if same and prev.get("manager_result") in {"advisory_checked","manager_unavailable"} else None,"facts":facts,"message":message,
          "objective_complete":False,"legacyApproval":False,"execution_authorized":False,"proposal_only":True}
def advance(job,admission,evidence,previous=None,manager=None,now=None):
    """Bounded planner / specialist / verifier loop; manager is advisory, never dispatch."""
    now=time.time() if now is None else now
    v=plan(job,admission,evidence,previous,now=now)
    if v["invoke_manager"] and manager is not None:
        proposal,error=None,"manager_unavailable"
        try:proposal,error=manager({"job":{"id":job},"question":"Avalie somente a próxima observação nativa segura; nenhuma execução.",
               "evidence":{"state":v["state"],"next_action":v["next_action"],"facts":v["facts"]},
               "capabilities":["inspect_native_clean_review","wait_for_evidence"],"limits":{"proposal_only":True,"legacy_hold_unchanged":True}})
        except Exception:pass
        v["manager_attempts"]+=1;v["manager_retry_after"]=now+300
        verified=isinstance(proposal,dict) and proposal.get("action") in {"inspect_native_clean_review","wait_for_evidence"} and error is None
        v["manager_reviewed"]=verified
        v["manager_result"]="advisory_checked" if verified else "manager_unavailable"
        v["invoke_manager"]=False
        # Never trust model-generated prose or authorization; deterministic evidence plan stays authoritative.
    return v
def summary(plan):
    return ("Legado: HOLD preservado. " if plan["facts"]["legacy_hold"] else "")+"Fonte independente: "+plan["message"]
def project_summary(watch,job,now=None,supervisor_pid=None):
    if not isinstance(watch,dict) or watch.get("schema")!="bim-project-manager-watch/1" or (supervisor_pid is not None and watch.get("supervisor_pid")!=supervisor_pid):return None
    now=time.time() if now is None else now;updated=watch.get("updated")
    if type(updated) not in (float,int) or not -5<=now-updated<=400:return None
    j=watch.get("jobs",{});r=j.get(job,{}) if isinstance(j,dict) else {}
    v=validate(r.get("clean_evidence"));plan0=r.get("clean_review")
    if not isinstance(plan0,dict) or plan0.get("job_id")!=job or plan0.get("schema")!="bim.rip-clean-plan/1" or not isinstance(plan0.get("facts"),dict):return None
    expected=plan(job,{"security_detection_confirmed":plan0.get("facts",{}).get("legacy_hold") is True},v)
    if expected["state"]!=plan0.get("state") or expected["next_action"]!=plan0.get("next_action") or expected["facts"]!=plan0.get("facts"):return None
    return summary(expected)
