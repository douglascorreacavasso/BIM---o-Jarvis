"""Scoped conversation routing and progress observation for BIM R4 native host.

The production manager and authorization policy are unchanged. A handoff is a
consultive task message, not a command, approval, new ring or proof of execution.
"""
from __future__ import annotations
import json
import math
import os
import re
import subprocess
import threading
import time
from pathlib import Path

from bim_ccs_chat_host import Chat, TASK_NAMES
from bim_ccs_conversation import TASK_ALIASES, normalize, D29_GOAL, UNSAFE

ACTIVE_STATES = {"running","active","processing","inventory_in_progress","extracting","waiting_resources"}
PROJECT_ID = "bim-supervisor"
MANAGER = "manager"

class ThreadJournal:
    """One durable metadata-only history, separate from existing R4 history.
    Raw composer text, replies, audio and credentials are never written.
    """
    def __init__(self, path):
        self.path = Path(path)
        self.lock = threading.RLock()

    def _load(self):
        if self.path.is_symlink():
            raise ValueError("histórico simbólico não autorizado")
        if not self.path.exists():
            return {}
        if not self.path.is_file() or self.path.stat().st_size > 262144:
            raise ValueError("histórico inválido")
        if getattr(self.path.stat(), "st_file_attributes", 0) & 0x400:
            raise ValueError("histórico reparse não autorizado")
        raw = json.loads(self.path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or raw.get("schema") != "bim-task-metadata/1":
            raise ValueError("schema inválido")
        data = raw.get("threads")
        if not isinstance(data, dict) or set(data) - set(TASK_NAMES):
            raise ValueError("escopo inválido")
        for task, rows in data.items():
            if not isinstance(rows, list) or len(rows) > 100:
                raise ValueError("histórico excedido")
            for row in rows:
                if (not isinstance(row, dict) or set(row) != {"at", "task_id", "intent", "proposal_state"}
                    or row.get("task_id") != task or not isinstance(row.get("intent"), str)
                    or not re.fullmatch(r"[a-z_]{1,39}", row["intent"])
                    or type(row.get("at")) not in (float,int) or not math.isfinite(row["at"])
                    or row.get("proposal_state") not in (None,"pending","review_only")):
                    raise ValueError("evento inválido")
        return data

    def rows(self, task):
        try:
            with self.lock:
                return self._load().get(task, [])[:]
        except (OSError, ValueError, TypeError):
            return []

    def append(self, task, intent, state=None):
        if task not in TASK_NAMES or not isinstance(intent,str) or not re.fullmatch(r"[a-z_]{1,39}",intent):
            return
        with self.lock:
            data = self._load()  # invalid data is held, not silently overwritten
            data[task] = (data.get(task,[]) + [{"at":time.time(),"task_id":task,"intent":intent,
                                                 "proposal_state": state if state in ("pending","review_only") else None}])[-100:]
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temp = self.path.with_suffix(".tmp")
            if temp.exists() or temp.is_symlink():
                raise OSError("arquivo temporário inesperado; revisar antes de gravar")
            created=False
            try:
                with temp.open("x", encoding="utf-8") as f:
                    created=True
                    json.dump({"schema":"bim-task-metadata/1","threads":data},f,ensure_ascii=True)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(temp,self.path)
            finally:
                if created and temp.exists() and not temp.is_symlink():
                    temp.unlink()

class ScopedHistory:
    def __init__(self, journal, task): self.journal=journal; self.task=task
    def rows(self): return self.journal.rows(self.task)
    def append(self,intent,task_id,proposal_state=None):
        if task_id not in (None,self.task): return
        try: self.journal.append(self.task,intent,proposal_state)
        except (OSError, ValueError, TypeError): pass

class ScopedSource:
    def __init__(self, source, task): self.source=source; self.task=task
    def __call__(self): return [t for t in self.source() if t.id == self.task]
    def resources(self): return self.source.resources()

class ConversationRouter:
    def __init__(self, manager, journal):
        self.manager=manager
        self.journal=journal
        self.chats={}
        self.lock=threading.RLock()
    def current_tasks(self):
        try:return self.manager._tasks()
        except (ValueError,TypeError,OSError):return {}
    def _chat(self, task):
        if task not in self.chats:
            child=Chat(self.manager.ccs,ScopedSource(self.manager.source,task),
                       ScopedHistory(self.journal,task),model=None,manager=None)
            # Fixed task context; no project_manager, D29 admission or inference provider.
            child.aliases.update(self.manager.aliases)
            child.last_task=task
            self.chats[task]=child
        return self.chats[task]
    @staticmethod
    def refusal(reason):
        return {"intent":"blocked","message":reason,"source":"BIM · escopo","activity":None}
    def turn(self,scope,text,origin="user"):
        # Serialize the native backend, preserving its original guard and single pending scope.
        with self.lock:
            if scope==MANAGER:
                if origin!="user":return self.refusal("Encaminhar não pode acionar o gerente.")
                return self.manager.turn(text)
            if scope not in TASK_NAMES:
                return self.refusal("Tarefa não reconhecida.")
            if scope not in self.current_tasks():
                return self.refusal("Fonte atual da tarefa indisponível; sem encaminhamento.")
            if not isinstance(text,str) or not text.strip() or len(text)>500:
                return self.refusal("Escreva uma solicitação curta.")
            n=normalize(text)
            hits={k for k, aliases in TASK_ALIASES.items()
                    if any(re.search(r"\b"+re.escape(a)+r"\b",n) for a in aliases)}
            if hits-{scope} or D29_GOAL.fullmatch(n):
                return self.refusal("Esta conversa pertence só à tarefa selecionada. Use o gerente para outro projeto.")
            if origin!="user" and (UNSAFE.search(n) or re.search(r"\b(?:confirm\w*|autoriz\w*|liber\w*)\b",n)):
                return self.refusal("Encaminhamento não transmite autorização. Confirme diretamente na conversa permitida.")
            child=self._chat(scope)
            child.last_task=scope
            result=child.turn(text)
            if result.get("activity") is not None or result.get("source")=="D29":
                return self.refusal("Nenhuma admissão ou execução é permitida pela sub-conversa.")
            return result

class ProgressObserver:
    """Observe ONLY the supervisor's sampled telemetry; never restart or unlock worker.
    Requires at least three distinct fresh samples, 60 seconds with guards open,
    unchanged validated file counters and an existing worker. Repeated reads of a
    single JSON heartbeat never satisfy the warning threshold.
    """
    def __init__(self):self.last_seen=None;self.last_signature=None;self.open_since=None;self.open_count=0;self.last_progress=None
    def observe(self, status, now=None):
        now=time.time() if now is None else now
        unavailable="Progresso não confirmado: telemetria recente indisponível."
        def held():
            self.open_since=None;self.open_count=0
            return unavailable
        if not isinstance(status,dict) or status.get("schema")!="bim-motriz-supervisor/1":
            self.open_since=None;self.open_count=0
            return unavailable
        updated=status.get("updated")
        if type(updated) not in (int,float) or not math.isfinite(updated) or not -5<=now-updated<=95:
            self.open_since=None;self.open_count=0
            return unavailable
        m=status.get("mining");r=status.get("resources")
        if not isinstance(m,dict) or not isinstance(r,dict):
            self.open_since=None;self.open_count=0
            return unavailable
        counts={}
        rows=m.get("file_status")
        if not isinstance(rows,list):return held()
        for row in rows:
            if isinstance(row,(list,tuple)) and len(row)>1 and row[0] in ("pending","extracted","duplicate_extracted_reference"):
                if type(row[1])!=int or row[1]<0 or row[0] in counts:return held()
                counts[row[0]]=row[1]
        if not {"pending","extracted","duplicate_extracted_reference"}<=set(counts):
            return held()
        fields=("cpu_pct","ram_gib","e_free_gib")
        if not all(type(r.get(k)) in (float,int) and math.isfinite(r[k]) and r[k]>=0 for k in fields):
            self.open_since=None;self.open_count=0
            return unavailable
        guard=(r["cpu_pct"]<=55 and r["ram_gib"]>=6.5 and r["e_free_gib"]>=30)
        worker=m.get("pid")
        active=m.get("worker_state") in ACTIVE_STATES and type(worker) is int and worker>0
        sig=(worker,counts["pending"],counts["extracted"],counts["duplicate_extracted_reference"])
        if self.last_seen is not None and updated-self.last_seen>65:
            self.open_since=None;self.open_count=0
        if self.last_seen is not None and updated<self.last_seen:
            self.last_signature=None;self.open_since=None;self.open_count=0;self.last_progress=None
        fresh_sample=self.last_seen is None or updated>self.last_seen
        if fresh_sample:
            self.last_seen=updated
            if sig!=self.last_signature:
                if self.last_signature and sig[0]==self.last_signature[0]:
                    self.last_progress=updated
                else:self.last_progress=None
                self.last_signature=sig
                self.open_since=updated if guard and active and counts["pending"]>0 else None
                self.open_count=1 if self.open_since is not None else 0
            elif guard and active and counts["pending"]>0:
                if self.open_since is None:self.open_since=updated;self.open_count=0
                self.open_count+=1
            else:self.open_since=None;self.open_count=0
        metrics=f'{counts["pending"]:,} pendentes · {counts["extracted"]:,} extraídos · {counts["duplicate_extracted_reference"]:,} referências'.replace(",",".")
        if not active:return metrics+" | Sem trabalhador ativo confirmado."
        if counts["pending"]==0:return metrics+" | Fila pendente zerada; não prova absorção integral."
        if not guard:return metrics+f' | Guarda amostrada fechada: CPU {r["cpu_pct"]:.1f}%; RAM {r["ram_gib"]:.1f} GiB; E {r["e_free_gib"]:.1f} GiB.'
        if self.open_since is not None and self.open_count>=3 and updated-self.open_since>=60:
            return metrics+" | Atenção: amostras da guarda abertas e contadores sem avanço por ≥60 s. Investigar o trabalhador; amostra não prova a guarda interna."
        suffix=" | Guarda amostrada aberta; aguardando evidência de avanço."
        if self.last_progress is not None:suffix+=f" Última mudança observada há {max(0,int(now-self.last_progress))} s."
        return metrics+suffix

class LocalWindowsDictation:
    """On explicit button only, one local pt-BR recognizer, no audio files/network.
    No fallback to remote recognition. If unavailable, ordinary text still works.
    """
    SCRIPT = r"""
$ErrorActionPreference='Stop'
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding($false)
Add-Type -AssemblyName System.Speech
$installed = [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Where-Object {$_.Culture.Name -eq 'pt-BR'} | Select-Object -First 1
if ($null -eq $installed) {exit 3}
$rec=New-Object System.Speech.Recognition.SpeechRecognitionEngine($installed)
try {
  $rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
  $rec.SetInputToDefaultAudioDevice()
  $rec.InitialSilenceTimeout=[TimeSpan]::FromSeconds(6)
  $rec.EndSilenceTimeout=[TimeSpan]::FromSeconds(1)
  $result=$rec.Recognize([TimeSpan]::FromSeconds(8))
  if($null -ne $result){[Console]::Write($result.Text)}
} finally {$rec.Dispose()}
"""
    def __call__(self):
        if os.name!="nt":return None,"Ditado local disponível somente no Windows."
        root=os.environ.get("SystemRoot", r"C:\Windows")
        path=Path(root)/"System32"/"WindowsPowerShell"/"v1.0"/"powershell.exe"
        try:
            result=subprocess.run([str(path),"-NoProfile","-NonInteractive","-Command",self.SCRIPT],
                shell=False,capture_output=True,encoding="utf-8",errors="replace",timeout=15,
                creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        except (OSError,subprocess.SubprocessError):
            return None,"Ditado indisponível ou limite de tempo atingido."
        if result.returncode==3:return None,"Reconhecimento local pt-BR não instalado. Use texto."
        if result.returncode!=0:return None,"Não foi possível ativar o reconhecimento local."
        text=result.stdout.strip()
        if not text:return None,"Nenhum texto reconhecido."
        return text[:500],None
