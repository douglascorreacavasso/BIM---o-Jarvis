"""Actual Win32/Tk layout and callbacks using disposable synthetic projects.
No mic, real CCS, user data, supervisor startup, or production writes.
"""
from pathlib import Path
import json,os,sys,time,tempfile,subprocess,shutil
from unittest.mock import patch
import tkinter as tk
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"tests"))
sys.path.insert(0,str(ROOT/"ccs-chat-r4"))
from test_bim_workspace_r6 import native_registration_fixture,entrypoint_qa
from test_integrated_entry import synthetic_stage
from bim_ccs_chat_host import ActivitySource,History
from bim_ccs_workspace import ROOT_PROJECT,TranscriptStore
from bim_ccs_three_pane import ThreePaneWindow
from bim_ccs_threads import MANAGER
import bim_ccs_chat_native as native
checks=[]
def ck(name,condition):
    assert condition,name;checks.append(name)
def spin(root,predicate=lambda:True,timeout=5):
    until=time.monotonic()+timeout
    while time.monotonic()<until:
        root.update_idletasks();root.update()
        if predicate():return
        time.sleep(.015)
    raise AssertionError("Tk callback timeout")
def select_project(w,pid):
    w.projects.selection_clear(0,"end");w.projects.selection_set(w.project_ids.index(pid));w.choose_project();spin(w.root)
def put(entry,text):
    entry.delete(0,"end");entry.insert(0,text)
def wait_result(w,key):spin(w.root,lambda:key not in w.pending)
def geometry(w):
    spin(w.root)
    cols=[w.left,w.center,w.right]
    ck("três painéis Tk mapeados",len(w.pane.panes())==3 and all(c.winfo_ismapped() for c in cols))
    ck("painéis lado a lado sem sobreposição",all(cols[i].winfo_rootx()+cols[i].winfo_width()<=cols[i+1].winfo_rootx()+2 for i in (0,1)))
    widgets=(w.entry,w.task_entry,w.button,w.task_button,w.manager_mic,w.task_mic,w.forward_btn)
    dims=[(str(x),x.winfo_ismapped(),x.winfo_width(),x.winfo_height()) for x in widgets]
    print("synthetic Tk geometry",w.root.geometry(),dims,flush=True)
    ck("compositores reais visíveis",all(mapped and width>70 and height>20 for name,mapped,width,height in dims[:2]) and all(mapped and width>=25 and height>=25 for name,mapped,width,height in dims[2:]))
    ck("caixas integradas com ícones alinhados",w.entry.master is w.manager_composer and w.task_entry.master is w.task_composer and all(b.master.master is parent for b,parent in ((w.button,w.manager_composer),(w.manager_mic,w.manager_composer),(w.forward_btn,w.manager_composer),(w.task_button,w.task_composer),(w.task_mic,w.task_composer))))
    ck("áreas de diálogo úteis",w.log.winfo_height()>60 and w.task_log.winfo_height()>60)
def capture(root,out):
    try:
        from PIL import ImageGrab
        root.update();x,y=root.winfo_rootx(),root.winfo_rooty()
        img=ImageGrab.grab(bbox=(x,y,x+root.winfo_width(),y+root.winfo_height()))
        ext=img.convert("RGB").getextrema()
        if max(b-a for a,b in ext)<25:return False,"captura sem variação"
        img.save(out);return True,"captura do display sintético"
    except Exception as e:return False,type(e).__name__
def lock_probe(window,stage,history):
    import msvcrt
    lock=history.with_suffix(".lock");history.parent.mkdir(parents=True,exist_ok=True)
    with lock.open("a+b") as f:
        if f.tell()==0:f.write(b"0");f.flush()
        f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        try:
            ck("PID anotado além do byte de trava",native.record_chat_pid(f) is True)
            payload=("import sys,bim_ccs_chat_native as n\n"
                     "def fail(*a,**k): raise RuntimeError('SECOND_WINDOW_FORBIDDEN')\n"
                     "n.make_chat=fail\n"
                     "base=n.focus_existing_chat\n"
                     "def observed(f):\n"
                     " r=base(f);print('FOCUS_OWNER_FOUND='+str(r));return r\n"
                     "n.focus_existing_chat=observed\n"
                     "sys.argv=['bim_ccs_chat_native.py','--stage',"+repr(str(stage))+",'--history',"+repr(str(history))+",'--loaded-model']\n"
                     "n.main();print('LOCK_RETURNED_NO_SECOND_WINDOW')\n")
            env=dict(os.environ);env["PYTHONPATH"]=str(ROOT/"ccs-chat-r4")
            p=subprocess.run([sys.executable,"-B","-c",payload],env=env,capture_output=True,text=True,encoding="utf-8",timeout=12)
            ck("entrada nativa duplicada não cria segunda janela/processo de chat",p.returncode==0 and "LOCK_RETURNED_NO_SECOND_WINDOW" in p.stdout and "SECOND_WINDOW_FORBIDDEN" not in p.stderr)
            f.seek(1);ck("owner original preservado",f.read().strip()==str(os.getpid()).encode())
            return "FOCUS_OWNER_FOUND=True" in p.stdout
        finally:
            f.seek(1);f.truncate();f.flush();f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
def run():
    assert os.name=="nt","GUI test requires Windows actual Tk"
    out=Path(os.environ.get("BIM_CI_ARTIFACTS",str(ROOT/"artifacts")));out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="bim-r6-win-tk-") as t:
        t=Path(t).resolve();native_root=t/"native";native_root.mkdir()
        chat,adapter,_,_=native_registration_fixture(native_root) # actual native Node synthetic receipts
        local=t/"local";stage=local/"BIM"/"supervisao-motriz-v1";synthetic_stage(stage)
        history=local/"BIM"/"ccs-chat-r2"/"history.json";history.parent.mkdir(parents=True)
        source=ActivitySource(stage,motriz_root=t/"fixture-no-motriz")
        chat.source=source;chat.task_provider=source;chat.memory=History(history)
        store=TranscriptStore(history.with_name("conversation-workspace-v1.sqlite3"))
        with patch("bim_ccs_chat_host.diagnose_motriz",return_value={}),patch.dict(os.environ,{"LOCALAPPDATA":str(local),"APPDATA":str(t/"roaming")}):
            root=tk.Tk()
            ck("Tk real win32",root.tk.call("tk","windowingsystem")=="win32")
            w=ThreePaneWindow(root,chat,qa=False,format_reply=native.format_reply,
                  dictation=lambda:("ditado de fixture",None),project_provider=adapter.read_now,transcript_store=store)
            try:
                spin(root);geometry(w)
                ck("projetos reais da fixture listados",sum(p.origin=="rip-native" for p in w.project_records.values())==2)
                ck("quatro anéis do supervisor",set(w.current)=={"mining","motriz","duplicates","megavisi"})
                ck("watchdog nativo e contadores visíveis","Amostras sem avanço" in w.status.cget("text") and "pendentes" in w.status.cget("text"))
                ck("hold não é sucesso",w.current["mining"].phase=="retida para revisão")
                # Validate single window lock with actual Tk visible, before any history opt-in.
                found=lock_probe(w,stage,history)
                ck("histórico integral ainda não criado",not store.path.exists())
                ck("barra própria, ícones vetoriais finos",bool(root.overrideredirect()) and all(b.winfo_ismapped() and 20<=b.winfo_width()<=40 for b in (w.close_btn,w.max_btn,w.min_btn)) )
                old_geo=root.geometry();w.max_btn.invoke();spin(root)
                ck("maximizar troca ícone restaurar",w.max_btn._glyph=="restore")
                w.max_btn.invoke();spin(root);ck("restaurar volta geometria",root.geometry()==old_geo and w.max_btn._glyph=="maximize")
                # Geometry at two window sizes, no false claim about installed desktop.
                root.geometry("1280x760+0+0");spin(root);geometry(w)
                root.geometry("1024x620+0+0");spin(root);geometry(w)
                root.geometry(f"{min(1280,max(940,root.winfo_screenwidth()-30))}x{min(760,max(540,root.winfo_screenheight()-100))}+15+15");spin(root)
                alpha=next(p for p in w.project_records.values() if p.label=="Projeto Alpha")
                beta=next(p for p in w.project_records.values() if p.label=="Projeto Beta")
                select_project(w,alpha.id);a_scope=w.selected
                ck("subconversa Alpha vinculada",a_scope==alpha.tasks[0].id)
                put(w.entry,"status");w.entry.focus_force();spin(root)
                ck("foco teclado campo gerente",root.focus_get()==w.entry)
                w.entry.event_generate("<Return>");spin(root);wait_result(w,(alpha.id,MANAGER))
                ck("enviar pelo teclado gerente responde no contexto","Projeto Alpha" in w.log.get("1.0","end"))
                w.history_btn.invoke();ck("opt-in local por projeto",store.info(alpha.id)["enabled"] and store.info(beta.id) is None)
                put(w.task_entry,"status");w.task_button.invoke();select_project(w,beta.id);b_scope=w.selected;wait_result(w,(alpha.id,a_scope))
                ck("troca real Tk não mistura resposta","Projeto Alpha" not in w.task_log.get("1.0","end") and any("Projeto Alpha" in e.text for e in store.load(alpha,a_scope)))
                select_project(w,alpha.id);put(w.entry,"continue");w.forward_btn.invoke();wait_result(w,(alpha.id,a_scope))
                ck("retorno vinculado na janela gerente","retorno da tarefa" in w.log.get("1.0","end"))
                put(w.entry,"confirmo novo projeto 123456abcdef");w.forward_btn.invoke();wait_result(w,(alpha.id,a_scope))
                ck("sem conferir autorização pelo encaminhamento","não cria autorização" in w.task_log.get("1.0","end"))
                put(w.task_entry,"");w.task_mic.configure(state="disabled");w.task_mic.invoke();spin(root)
                ck("microfone desabilitado não dispara",w.mic_scope is None)
                w.refresh_controls();w.task_mic.event_generate("<Enter>");w.task_mic.event_generate("<ButtonPress-1>",x=12,y=12);w.task_mic.event_generate("<ButtonRelease-1>",x=12,y=12);w.task_mic.event_generate("<Leave>")
                # The fixture action must be really dispatched via mouse release; if HWND runner focus blocks it, fail instead of pretending.
                ck("clique nativo chama ditado sintético",w.mic_scope is not None or "ditado de fixture" in w.task_entry.get() or "ditado de fixture" in w.drafts.get((alpha.id,a_scope),""))
                select_project(w,beta.id);spin(root,lambda:w.mic_scope is None)
                ck("simulação de ditado fica no rascunho original","ditado de fixture" in w.drafts[(alpha.id,a_scope)] and "ditado de fixture" not in w.task_entry.get())
                ck("microfone físico nunca acionado",w.dictation.__name__=="<lambda>")
                select_project(w,alpha.id)
                root.focus_force();w.log.see("end");w.task_log.see("end");spin(root)
                screenshot,reason=capture(root,out/"bim-r6-tk-fixture.png")
                w.close()
            finally:
                try:
                    if root.winfo_exists():root.destroy()
                except tk.TclError:pass
        # Run exact original native QA entrypoint with actual Tk (not FakeTk),
        # deterministic CCS fixture with no model, no production state.
        q=t/"entry";q.mkdir();entrypoint_qa(q)
    report={"schema":"bim-r6-windows-tk/1","checks":len(checks),"passed":checks,
       "real_tk":True,"windowing_system":"win32","native_receipts_fixture":2,"supervisor_rings":4,
       "second_instance_blocked":True,"focus_owner_located":found,"real_ccs":False,"real_microphone":False,
       "screenshot":screenshot,"screenshot_status":reason,"production_writes":0,"real_worker_started":False}
    (out/"QA-WINDOWS-TK.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(report,ensure_ascii=False))
if __name__=="__main__":run()
