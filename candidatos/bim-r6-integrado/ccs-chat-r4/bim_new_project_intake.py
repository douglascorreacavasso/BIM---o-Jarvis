"""Explicit handoff of a NEW project's metadata from BIM chat to native RIP intake.

This lane is deterministic and independent of model inference or the supervisor registry.
The only effect after a scoped, fresh confirmation is a pending native review entry.
No execution, program files, dispatch, credentials, browser/account operations or permissions.
"""
from dataclasses import dataclass
from pathlib import Path
import hashlib,json,os,re,secrets,subprocess,time,uuid

INTAKE_SHA = "c7e2a8e7cb1f0ae0cbb5c789f086ce8cc23da2e0917c610db2a34bd41230d6f3"
WINDOWS_NODE_SHA = "c6335d08331c23d68b9f2b18adb102002d76ef150b47248e954c507e0d033664"
SCHEMA = "rip.bim-task-admission/1"
LABEL = re.compile(r"[A-Za-z][A-Za-z0-9 -]{1,59}\Z")
RESERVED = re.compile(r"(?:con|prn|aux|nul|com[1-9]|lpt[1-9])\Z",re.I)
COMMAND = re.compile(r"^\s*(?:BIM\s*,?\s+)?(?:novo projeto (?:no )?RIP|encaminhe ao RIP o novo projeto|cadastre (?:um )?novo projeto no RIP)\s+([^:]+):\s*(.*)$",re.I)
CONFIRM = re.compile(r"^\s*confirmo novo projeto ([a-f0-9]{12})\s*$",re.I)
INTENT = re.compile(r"^\s*(?:BIM\s*,?\s+)?(?:novo projeto (?:no )?RIP|encaminhe ao RIP o novo projeto|cadastre (?:um )?novo projeto no RIP)\b",re.I)
SECRET = re.compile(r"(?:\b(?:senha|password|secret|api[_ -]?key|access[_ -]?token|token|cookie|credencial)\b\s*[:=]\s*\S+|\b(?:sk-[a-zA-Z0-9_-]{16,}|gh[pousr]_[A-Za-z0-9_]{12,})\b|https?://[^/\s:@]+:[^/\s@]+@)",re.I)

class IntakeError(Exception): pass

def protected_path(path):
    s=path.lstat()
    if path.is_symlink() or getattr(s, "st_file_attributes",0)&0x400:
        raise IntakeError("caminho de recibo não confiável")
    return s

def read_json(path,limit=65536):
    s=protected_path(path)
    if not path.is_file() or not 0<s.st_size<=limit:raise IntakeError("recibo inválido")
    def pairs(xs):
        out={}
        for k,v in xs:
            if k in out:raise IntakeError("chave duplicada")
            out[k]=v
        return out
    raw=path.read_bytes()
    if len(raw)>limit:raise IntakeError("recibo excedeu limite")
    return json.loads(raw,object_pairs_hook=pairs)

def require_plain_dir(path):
    protected_path(path)
    if not path.is_dir() or path.resolve()!=path.absolute():
        raise IntakeError("diretório nativo não confirmado")

def digest(path):
    protected_path(path)
    if not path.is_file():raise IntakeError("módulo ausente")
    return hashlib.sha256(path.read_bytes()).hexdigest()

def validate(label,objective):
    if not LABEL.fullmatch(label) or label.endswith(" ") or RESERVED.fullmatch(label):
        raise IntakeError("Use um nome de 2–60 caracteres (letras sem acento, números, espaço ou hífen).")
    if not 6<=len(objective)<=500 or any(ord(c)<32 or ord(c)==127 for c in objective):
        raise IntakeError("Descreva o objetivo em uma linha, de 6 a 500 caracteres.")
    if SECRET.search(objective):raise IntakeError("Remova chaves, senhas, tokens e credenciais do objetivo.")
    return label,objective

def task_id(label):
    key=label.casefold()
    slug=re.sub(r"[^a-z0-9]+","-",key).strip("-")[:35].rstrip("-")
    return "bim-novo-"+slug+"-"+hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]

class NativeRIP:
    """Pinned native CLI. Parameters are injected by the trusted host, never chat."""
    def __init__(self,node,module,profile,node_sha,runner=None):
        self.node=Path(node);self.module=Path(module);self.profile=Path(profile)
        self.node_sha=node_sha;self.runner=runner or subprocess.run
    @classmethod
    def installed(cls):
        # On Windows only; in the absence of this exact local capability, fail closed.
        if os.name!="nt":return None
        try:
            local=Path(os.environ["LOCALAPPDATA"]);roaming=Path(os.environ["APPDATA"])
            return cls(Path(os.environ["ProgramFiles"])/"nodejs"/"node.exe",
                local/"Programs"/"RIP Studio Alpha10 Piloto"/"resources"/"app"/"src"/"admissao-bim.cjs",
                roaming/"RIP Studio Alpha10 Piloto",WINDOWS_NODE_SHA)
        except KeyError:return None
    def _verify(self,request,response):
        for parent in (self.profile,self.profile/"Projetos",self.profile/"admissoes-bim-v1",self.profile/"Projetos"/request["label"],self.profile/"Projetos"/request["label"]/"RIP-ESTUDO"):
            require_plain_dir(parent)
        root=self.profile/"Projetos"/request["label"]/"RIP-ESTUDO"
        native=read_json(self.profile/"admissoes-bim-v1"/(request["id"]+".json"))
        fiche=read_json(root/"01-FICHA-BIM.json")
        inventory=read_json(root/"02-INVENTARIO-BIM.json")
        if native!=response or native.get("schema")!=SCHEMA or native.get("request")!=request or native.get("status")!="pending_review" or native.get("registered_in_rip") is not True or native.get("admitted_for_development") is not False or type(native.get("files_received")) is not int or native["files_received"]!=0 or native.get("executed") is not False:
            raise IntakeError("recibo nativo divergente")
        rid=native.get("receipt_id")
        if not isinstance(rid,str) or str(uuid.UUID(rid))!=rid or not re.fullmatch(r"local-[a-f0-9]{64}",native.get("project_id","")):
            raise IntakeError("identidade do recibo inválida")
        entries=fiche.get("entries")
        if not isinstance(entries,list) or len(entries)!=1 or any(entries[0].get(k)!=v for k,v in {"id":request["id"],"programa":request["label"],"objetivo":request["objective"],"origem":"BIM"}.items()) or entries[0].get("admitted_for_development") is not False or inventory!={"metadata_only":True,"files_received":0,"executed":False}:
            raise IntakeError("ficha ou inventário divergente")
        return native
    def admit(self,request):
        label,objective=validate(request["label"],request["objective"])
        if request!={"id":task_id(label),"label":label,"objective":objective,"security_hold":False}:
            raise IntakeError("pedido fora do contrato")
        if digest(self.node)!=self.node_sha or digest(self.module)!=INTAKE_SHA:
            raise IntakeError("identidade do módulo nativo mudou")
        require_plain_dir(self.profile)
        require_plain_dir(self.profile/"Projetos")
        env=dict(os.environ)
        env["APPDATA"]=str(self.profile.parent)
        result=self.runner([str(self.node),str(self.module)],input=json.dumps(request,ensure_ascii=False),
            text=True,encoding="utf-8",capture_output=True,timeout=15,env=env,
            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        if result.returncode or len(result.stdout)>65536:
            raise IntakeError("RIP recusou a admissão")
        response=json.loads(result.stdout)
        # Re-pin after the subprocess as well. Refuse uncertainty, never fabricate a receipt.
        if digest(self.module)!=INTAKE_SHA:raise IntakeError("módulo mudou durante admissão")
        return self._verify(request,response)

@dataclass(frozen=True)
class Pending:
    request:dict
    code:str
    expires_at:float

class NewProjectIntake:
    def __init__(self,native,now=time.monotonic,code_factory=None):
        self.native=native;self.now=now;self.pending=None
        self.code_factory=code_factory or (lambda:secrets.token_hex(6))
    def _reply(self,intent,message,**kw):
        return {"intent":intent,"message":message,"source":"BIM • admissão nativa RIP","activity":None,"task_id":None,**kw}
    def turn(self,raw):
        if not isinstance(raw,str):return None
        if self.pending and self.now()>=self.pending.expires_at:self.pending=None
        m=CONFIRM.fullmatch(raw)
        if m:
            if self.pending is None or not secrets.compare_digest(m[1].lower(),self.pending.code):
                return self._reply("rip_intake_unconfirmed","Confirmação inexistente, expirada ou divergente. Nada foi enviado.")
            p=self.pending;self.pending=None
            if self.native is None:
                return self._reply("rip_intake_unavailable","A admissão nativa do RIP não está disponível. Nada foi registrado pelo BIM.")
            try:r=self.native.admit(p.request)
            except (OSError,ValueError,KeyError,AttributeError,TypeError,subprocess.SubprocessError,IntakeError):
                return self._reply("rip_intake_unverified","Não consegui confirmar a admissão nativa. Não vou afirmar sucesso; verifique a lista/recibo antes de repetir.")
            return self._reply("rip_intake_confirmed",f"Projeto {p.request['label']} registrado pelo RIP para revisão técnica. Recibo: {r['receipt_id']}. Aparece na lista nativa ao atualizar. Desenvolvimento, execução e aprovação permanecem pendentes.",receipt_id=r["receipt_id"],project_id=r["project_id"],registered_in_rip=True,admitted_for_development=False,executed=False)
        if raw.strip().casefold()=="cancelar novo projeto rip":
            self.pending=None;return self._reply("rip_intake_cancelled","Proposta de novo projeto descartada. Nenhum envio realizado.")
        m=COMMAND.fullmatch(raw)
        if m:
            if self.pending:
                return self._reply("rip_intake_unconfirmed","Já existe uma proposta aguardando confirmação. Confirme o código exibido ou diga: cancelar novo projeto RIP.")
            try:label,objective=validate(m[1].strip(),m[2].strip())
            except IntakeError as e:return self._reply("rip_intake_invalid",str(e)+" Nada foi enviado.")
            code=self.code_factory()
            request={"id":task_id(label),"label":label,"objective":objective,"security_hold":False}
            self.pending=Pending(request,code,self.now()+600)
            return self._reply("rip_intake_preview",f"Proposta de cadastro para revisão técnica no RIP.\nProjeto: {label}\nObjetivo: {objective}\nNenhuma execução ou liberação. Para enviar exatamente este pedido, diga: confirmo novo projeto {code}.")
        if INTENT.match(raw):return self._reply("rip_intake_invalid","Use: novo projeto RIP Nome: objetivo em uma linha. Nenhuma ação foi iniciada.")
        if self.pending and raw.strip().casefold() in ("sim","ok","pode","confirmo","beleza"):
            return self._reply("rip_intake_unconfirmed","Para enviar apenas a proposta exibida, diga: confirmo novo projeto "+self.pending.code+".")
        return None
