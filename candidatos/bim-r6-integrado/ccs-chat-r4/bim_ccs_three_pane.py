"""Native Tk BIM conversation workspace; no browser and no fake project admission."""
from __future__ import annotations
import queue
import threading
import tkinter as tk
from datetime import datetime
from pathlib import Path
from collections import defaultdict
import sqlite3, time, uuid
from bim_ccs_workspace import ROOT_PROJECT, TranscriptStore, ProjectCatalog, WorkspaceRouter, Event, clean, SECRET_RX, ProjectTask
from dataclasses import replace
from bim_ccs_chat_host import task_state_label
from bim_ccs_threads import ConversationRouter, ThreadJournal, ProgressObserver, LocalWindowsDictation, MANAGER

BG="#0c1422"; PANEL="#132337"; EDGE="#295173"; FG="#e0f1ff"; ACCENT="#62ddfc"; MUTED="#89a9bf"; LOG="#101d2c"

class ThreePaneWindow:
    def __init__(self,root,chat,qa=False,feed=None,format_reply=None,dictation=None,journal=None,project_provider=None,transcript_store=None):
        self.root=root;self.chat=chat;self.qa=qa;self.feed=feed
        self.format_reply=format_reply or (lambda intent,txt:[("paragraph",txt)])
        path=Path(chat.memory.path)
        self.store=transcript_store or TranscriptStore(path.with_name("conversation-workspace-v1.sqlite3"))
        self.root_router=ConversationRouter(chat,journal or ThreadJournal(path.with_name("task-thread-metadata.json")))
        self.catalog=ProjectCatalog(chat,self.root_router,self.store,provider=project_provider or self.native_project_provider())
        self.router=WorkspaceRouter(self.root_router,self.catalog)
        self.observer=ProgressObserver()
        self.dictation=dictation or LocalWindowsDictation()
        self.results=queue.Queue();self.jobs=queue.Queue()
        self.pending=set();self.busy=False;self.last=None;self.seen_feed=set();self.known={};self.known_by_project=defaultdict(dict);self.current={};self.project_records={};self.project_ids=[]
        self.active_project=ROOT_PROJECT;self.selected=None;self.selected_by_project={};self.ring_ids=[];self.drafts={};self.talk=defaultdict(list);self.loaded_threads=set();self.historical={};self.persist_notice=""
        self.mic_scope=None;self.closed=False
        self.root.title("Conversar com BIM")
        self.root.geometry("1320x760");self.root.minsize(940,540);self.root.configure(bg=BG)
        if qa:self.root.withdraw()
        else:
            self.root.overrideredirect(True)
            sw,sh=root.winfo_screenwidth(),root.winfo_screenheight()
            ww=min(1320,max(940,sw-80));hh=min(760,max(540,sh-100))
            self.root.geometry(f"{ww}x{hh}+{max(0,(sw-ww)//2)}+{max(0,(sh-hh)//2)}")
        shell=tk.Frame(root,bg=BG,highlightbackground=EDGE,highlightthickness=1);shell.pack(fill="both",expand=True)
        top=tk.Frame(shell,bg=PANEL);top.pack(fill="x")
        title=tk.Label(top,text="◎  BIM  ·  ESPAÇO DE TRABALHO",bg=PANEL,fg=ACCENT,font=("Segoe UI",13,"bold"),padx=12,pady=10)
        title.pack(side="left");title.bind("<ButtonPress-1>",self.press);title.bind("<B1-Motion>",self.move)
        self.btn(top,"×",self.close,side="right",padx=9);self.btn(top,"□",self.maximize,side="right");self.btn(top,"−",self.minimize,side="right")
        self.status=tk.Label(shell,text="BIM · consultas e pedidos com escopo",bg=BG,fg=MUTED,anchor="w",padx=12,pady=7)
        self.status.pack(fill="x")
        shell.bind("<Configure>",lambda e:self.status.configure(wraplength=max(600,e.width-20)))
        panes=tk.PanedWindow(shell,bg=BG,orient="horizontal",showhandle=True,sashwidth=8,sashrelief="flat",bd=0)
        panes.pack(fill="both",expand=True,padx=9,pady=(0,9))
        left=tk.Frame(panes,bg=PANEL,width=215);center=tk.Frame(panes,bg=PANEL,width=520);right=tk.Frame(panes,bg=PANEL,width=430)
        self.pane=panes;self.left=left;self.center=center;self.right=right
        for frame,width,minimum in ((left,215,175),(center,520,315),(right,430,305)):
            panes.add(frame,width=width,minsize=minimum,stretch="always")
        self.heading(left,"PROJETOS")
        self.projects=tk.Listbox(left,bg=PANEL,fg=FG,selectbackground=EDGE,selectforeground=FG,bd=0,
                                 height=6,exportselection=False,highlightthickness=0,font=("Segoe UI",10))
        self.projects.pack(fill="x",padx=9,pady=(0,6));self.projects.bind("<<ListboxSelect>>",self.choose_project)
        self.project_status=tk.Label(left,text="Consultando atividades...",wraplength=180,justify="left",anchor="nw",bg=PANEL,fg=MUTED,padx=10,pady=8)
        self.project_status.pack(fill="x")
        self.history_status=tk.Label(left,text="Histórico completo local é opcional, por projeto.",wraplength=180,justify="left",anchor="w",bg=PANEL,fg=MUTED,padx=10,pady=6)
        self.history_status.pack(fill="x")
        self.history_btn=self.btn(left,"Salvar sessão localmente",self.toggle_history,side="top",padx=8)
        self.history_btn.configure(state="disabled")
        self.heading(left,"REGISTROS RECENTES")
        self.history_view=self.textpane(left,small=True)
        left.bind("<Configure>",lambda e:(self.project_status.configure(wraplength=max(125,e.width-20)),self.history_status.configure(wraplength=max(125,e.width-20))))
        self.manager_heading=tk.Label(center,text="GERENTE · BIM",bg=PANEL,fg=ACCENT,font=("Segoe UI",10,"bold"),anchor="w",padx=10,pady=8);self.manager_heading.pack(fill="x")
        self.manager_toolbar=tk.Frame(center,bg=PANEL);self.manager_toolbar.pack(fill="x",padx=4,pady=(0,5))
        for label,command in (("Atividades","minhas tarefas"),("Computador","como está computador"),("Ferramentas","quais ferramentas"),("Pedidos","histórico dos pedidos")):
            self.btn(self.manager_toolbar,label,lambda s=command:self.quick(s),side="left",padx=2)
        self.manager_composer,self.entry,self.button,self.manager_mic=self.composer(center,MANAGER)
        self.forward_btn=self.btn(self.manager_composer,"Encaminhar →",self.forward,side="right",padx=2)
        self.status_manager=tk.Label(center,text="Gerente disponível",bg=PANEL,fg=MUTED,anchor="w",padx=8)
        self.status_manager.pack(side="bottom",fill="x")
        self.log=self.textpane(center)
        self.heading(right,"TAREFAS / ANÉIS DO PROJETO")
        self.rings=tk.Listbox(right,bg=LOG,fg=FG,selectbackground=EDGE,selectforeground=FG,bd=0,
                              height=4,exportselection=False,highlightthickness=1,highlightbackground=EDGE,font=("Segoe UI",10))
        self.rings.pack(fill="x",padx=9,pady=(0,5));self.rings.bind("<<ListboxSelect>>",self.choose_ring)
        detail_frame=tk.Frame(right,bg=LOG);detail_frame.pack(fill="x",padx=8,pady=(0,4))
        self.ring_info=tk.Text(detail_frame,wrap="word",height=5,width=24,bg=LOG,fg=MUTED,
                              state="disabled",bd=0,padx=7,pady=4,font=("Segoe UI",9))
        sbar=tk.Scrollbar(detail_frame,command=self.ring_info.yview)
        self.ring_info.configure(yscrollcommand=sbar.set)
        sbar.pack(side="right",fill="y");self.ring_info.pack(side="left",fill="both",expand=True)
        self.show_ring_detail("Selecione uma tarefa com fonte recente.")
        self.task_title=tk.Label(right,text="SUB-CONVERSA",bg=PANEL,fg=ACCENT,font=("Segoe UI",10,"bold"),anchor="w",padx=10,pady=6)
        self.task_title.pack(fill="x")
        self.task_composer,self.task_entry,self.task_button,self.task_mic=self.composer(right,None)
        self.status_task=tk.Label(right,text="Sem tarefa selecionada",bg=PANEL,fg=MUTED,anchor="w",padx=8)
        self.status_task.pack(side="bottom",fill="x")
        self.task_log=self.textpane(right)
        self.task_entry.configure(state="disabled");self.task_button.configure(state="disabled");self.task_mic.configure(state="disabled")
        self.worker=threading.Thread(target=self.work,daemon=True);self.worker.start()
        self.project_tick()
        if self.feed:
            try:
                for e in self.feed.latest()[-4:]:
                    if e["message"] not in self.seen_feed:
                        self.seen_feed.add(e["message"]);self.add((ROOT_PROJECT,MANAGER),"BIM · atividade",e["message"])
            except (OSError,ValueError,TypeError,AttributeError):pass
            self.feed_tick()
        root.after(80,self.poll)
        if not qa:
            root.update_idletasks();root.deiconify();root.attributes("-topmost",True);root.after(500,lambda:root.attributes("-topmost",False));self.entry.focus_set()
        root.protocol("WM_DELETE_WINDOW",self.close)

    def heading(self,parent,text):
        tk.Label(parent,text=text,bg=PANEL,fg=ACCENT,font=("Segoe UI",10,"bold"),anchor="w",padx=10,pady=8).pack(fill="x")
    def btn(self,parent,text,fn,side="left",padx=3):
        w=tk.Button(parent,text=text,command=fn,bg="#215575",fg=FG,activebackground=EDGE,activeforeground=FG,bd=0,relief="flat",font=("Segoe UI",9,"bold"),padx=6,pady=6)
        w.pack(side=side,padx=padx);return w
    def textpane(self,parent,small=False):
        frame=tk.Frame(parent,bg=LOG);frame.pack(fill="both",expand=True,padx=8,pady=5)
        log=tk.Text(frame,wrap="word",bg=LOG,fg=FG,insertbackground=FG,font=("Segoe UI",9 if small else 11),padx=10,pady=8,
                    relief="flat",state="disabled",width=20,height=4)
        scroll=tk.Scrollbar(frame,command=log.yview);log.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");log.pack(side="left",fill="both",expand=True)
        for tag,opts in (
            ("user",dict(foreground="#7ee5ff",background="#1a354b",justify="right",lmargin1=27,lmargin2=27,rmargin=6,spacing3=7)),
            ("label",dict(foreground=ACCENT,spacing1=9,font=("Segoe UI",10,"bold"))),
            ("section",dict(foreground=ACCENT,font=("Segoe UI",11,"bold"),spacing1=7)),
            ("paragraph",dict(foreground=FG,spacing3=5,lmargin1=5,lmargin2=5)),
            ("bullet",dict(foreground=FG,spacing3=4,lmargin1=15,lmargin2=25)),
            ("historical",dict(foreground=MUTED,spacing3=4))
        ):log.tag_configure(tag,**opts)
        return log
    def composer(self,parent,fixed):
        bar=tk.Frame(parent,bg=PANEL);bar.pack(side="bottom",fill="x",padx=8,pady=(4,7))
        # Reserve controls before the expanding composer. At minimum pane size,
        # the Entry relinquishes width, not the Send/Mic/Forward hit targets.
        controls=tk.Frame(bar,bg=PANEL);controls.pack(side="right",fill="y")
        scope=lambda:fixed if fixed is not None else self.selected
        send=self.btn(controls,"Enviar ↗",lambda:self.submit_scope(scope()),side="right")
        mic=self.btn(controls,"🎙",lambda:self.dic(scope()),side="right");mic.configure(width=4)
        entry=tk.Entry(bar,bg="#15283e",fg=FG,font=("Segoe UI",11),relief="flat",insertbackground=FG,width=3)
        entry.pack(side="left",fill="x",expand=True,ipady=9,padx=(0,4))
        entry.bind("<Return>",lambda event:self.submit_scope(scope()))
        return controls,entry,send,mic
    def press(self,event):self.dx=event.x_root-self.root.winfo_x();self.dy=event.y_root-self.root.winfo_y()
    def move(self,event):self.root.geometry(f"+{event.x_root-self.dx}+{event.y_root-self.dy}")
    def minimize(self):
        self.root.overrideredirect(False);self.root.iconify()
        def restore(event):
            if event.widget is self.root:self.root.unbind("<Map>");self.root.after_idle(lambda:self.root.overrideredirect(True))
        self.root.bind("<Map>",restore)
    def maximize(self):
        if hasattr(self,"former_geometry"):
            self.root.geometry(self.former_geometry);del self.former_geometry
        else:
            self.former_geometry=self.root.geometry()
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{max(540,self.root.winfo_screenheight()-45)}+0+0")
    def close(self):
        if self.pending or self.mic_scope is not None:
            self.status.configure(text="Aguarde o retorno da consulta ou do ditado antes de fechar.")
            return
        self.closed=True;self.jobs.put(None);self.root.destroy()
    def native_project_provider(self):
        # Only a public, reviewed, read-only method on the optional native intake adapter.
        lane=getattr(self.chat,"new_projects",None)
        method=getattr(lane,"list_registered",None)
        if callable(method):return method
        native=getattr(lane,"native",None)
        if native is None:return None
        try:
            from bim_native_project_catalog import NativeCatalogAdapter
            return NativeCatalogAdapter(native)
        except (ImportError,ValueError,TypeError):return None
    def render_one(self,log,event):
        who,txt,intent=event.who,event.text,event.intent
        bottom=log.yview()[1]>=0.98
        log.configure(state="normal")
        log.insert("end",who+" · "+datetime.fromtimestamp(event.at).strftime("%d/%m %H:%M")+"\n","label")
        if who=="Você":log.insert("end",txt+"\n","user")
        else:
            for style,line in self.format_reply(intent,txt):
                tag=style if style in ("section","bullet","paragraph") else "paragraph"
                log.insert("end",("• " if tag=="bullet" else "")+line+"\n",tag)
        log.insert("end","\n");log.configure(state="disabled")
        if bottom or who=="Você":log.see("end")
    def ensure_thread(self,key):
        if key in self.loaded_threads:return
        project=self.project_records.get(key[0])
        if not project:return
        self.loaded_threads.add(key)
        if key[0]==ROOT_PROJECT and key[1]!=MANAGER:self.historical[key]=self.root_router.journal.rows(key[1])[-15:]
        try:self.talk[key].extend(self.store.load(project,key[1]))
        except (OSError,ValueError,sqlite3.Error):
            self.persist_notice="Histórico local indisponível; não será substituído."
        if not self.talk[key]:
            label=project.label if key[1]==MANAGER else self.known_by_project[key[0]].get(key[1],key[1])
            self.talk[key].append(Event.create("BIM · "+label,"Conversa própria. Nenhuma ação foi iniciada."))
    def add(self,key,who,txt,intent=None,link=None):
        self.ensure_thread(key)
        event=Event.create(who,txt,intent,link);self.talk[key].append(event)
        project=self.project_records.get(key[0])
        if project:
            try:
                saved=self.store.append_if_enabled(project,key[1],event)
                if saved and SECRET_RX.search(event.text):
                    self.persist_notice="Possível credencial omitida do histórico local; texto permanece só nesta sessão."
                    self.history_status.configure(text=self.persist_notice)
            except (OSError,ValueError,sqlite3.Error):
                self.persist_notice="Não foi possível salvar esta mensagem; ela permanece disponível na sessão. Revise o histórico local."
                self.history_status.configure(text=self.persist_notice)
        if key==(self.active_project,MANAGER):self.render_one(self.log,event)
        elif key==(self.active_project,self.selected):self.render_one(self.task_log,event)
    def redraw(self,log,key):
        log.configure(state="normal");log.delete("1.0","end");log.configure(state="disabled")
        if key[1] is None:return
        self.ensure_thread(key)
        try:opted=self.store.info(key[0])
        except (OSError,ValueError,sqlite3.Error):opted=None
        if key[0]==ROOT_PROJECT and key[1]!=MANAGER and not opted:
            for row in self.historical.get(key,[]):
                log.configure(state="normal");log.insert("end",datetime.fromtimestamp(row["at"]).strftime("%d/%m %H:%M")+" · "+row["intent"]+"\n","historical");log.configure(state="disabled")
        for event in self.talk[key]:self.render_one(log,event)
        log.see("end")
    def save_drafts(self):
        if hasattr(self,"entry"):self.drafts[(self.active_project,MANAGER)]=self.entry.get()
        if self.selected:self.drafts[(self.active_project,self.selected)]=self.task_entry.get()
    @staticmethod
    def replace_entry(entry,value):
        entry.configure(state="normal");entry.delete(0,"end");entry.insert(0,value)
    def choose_project(self,event=None):
        ix=self.projects.curselection()
        if not ix or ix[0]>=len(self.project_ids):return
        pid=self.project_ids[ix[0]]
        if pid==self.active_project and getattr(self,"project_loaded",False):return
        self.save_drafts();self.selected_by_project[self.active_project]=self.selected
        self.active_project=pid;self.project_loaded=True;self.selected=None
        self.known=self.known_by_project[pid]
        self.replace_entry(self.entry,self.drafts.get((pid,MANAGER),""))
        self.manager_heading.configure(text="GERENTE · "+self.project_records[pid].label)
        self.redraw(self.log,(pid,MANAGER));self.ring_signature=None
        self.refresh_rings()
    def choose_ring(self,event=None):
        ix=self.rings.curselection()
        if not ix or ix[0]>=len(self.ring_ids):return
        task=self.ring_ids[ix[0]]
        if task==self.selected:return
        if self.selected:self.drafts[(self.active_project,self.selected)]=self.task_entry.get()
        self.selected=task;self.selected_by_project[self.active_project]=task
        self.replace_entry(self.task_entry,self.drafts.get((self.active_project,task),""))
        self.task_title.configure(text="SUB-CONVERSA · "+self.known[task])
        self.redraw(self.task_log,(self.active_project,task));self.refresh_controls();self.refresh_info()
    def native_progress(self):
        try:status=self.chat.source.status()
        except (AttributeError,OSError,ValueError):return "Progresso não confirmado."
        w=status.get("mining",{}).get("watchdog") if isinstance(status,dict) and isinstance(status.get("mining"),dict) else None
        if (isinstance(w,dict) and w.get("schema")=="bim-mining-progress-watchdog/1"
           and w.get("actual_action")=="none" and w.get("approved_for_restart") is False
           and type(w.get("observed_at")) in (int,float) and -5<=time.time()-w["observed_at"]<=95 and clean(w.get("reason"),500)):
            counters=self.observer.observe(status).split(" | ",1)[0]
            return "Supervisor · "+clean(w["reason"],500)+" | "+counters
        return self.observer.observe(status)
    def show_ring_detail(self,message):
        if getattr(self,"detail_text",None)==message:return
        self.detail_text=message;self.ring_info.configure(state="normal");self.ring_info.delete("1.0","end")
        self.ring_info.insert("end",message);self.ring_info.configure(state="disabled")
    def refresh_info(self):
        task=self.current.get(self.selected)
        if not task:self.show_ring_detail("Fonte recente da tarefa indisponível. A conversa permanece preservada.")
        else:
            message=task.phase+" · "+task.detail.replace("; ","\n")+"\n"+task.evidence
            if self.active_project==ROOT_PROJECT and task.id=="mining":message+="\n"+self.native_progress()
            self.show_ring_detail(message)
    def history_info(self):
        try:
            info=self.store.info(self.active_project)
            enabled=bool(info and info["enabled"])
            label="Pausar histórico" if enabled else "Retomar novos registros" if info else "Salvar sessão localmente"
            self.history_btn.configure(text=label,state="normal" if enabled or self.active_project in self.catalog.current and self.project_records[self.active_project].fresh else "disabled")
            self.history_status.configure(text=self.persist_notice or ("Salvando somente neste projeto, neste computador." if enabled else "Pausado: novos textos não são registrados." if info else "Opt-in: salva esta sessão e as próximas, só neste computador e neste projeto. Possíveis credenciais são omitidas."))
        except (OSError,ValueError,sqlite3.Error):
            self.history_btn.configure(state="disabled");self.history_status.configure(text="Histórico local inválido; preservado sem sobrescrita.")
    def toggle_history(self):
        project=self.project_records.get(self.active_project)
        if not project:return
        try:
            old=self.store.info(project.id)
            if old and old["enabled"]:self.store.set_enabled(project,False)
            else:
                session={scope:events[:] for (pid,scope),events in self.talk.items() if pid==project.id} if old is None else None
                if session is not None:
                    known={t.id for t in project.tasks}
                    previous=[ProjectTask(k,label,"sem fonte recente","Tarefa observada nesta sessão.","BIM")
                              for k,label in self.known_by_project[project.id].items() if k not in known and k in session]
                    project=replace(project,tasks=project.tasks+tuple(previous))
                self.store.set_enabled(project,True,session)
            self.persist_notice=""
        except (OSError,ValueError,sqlite3.Error):
            self.persist_notice="Não foi possível alterar o histórico local; os dados anteriores foram preservados."
        self.history_info()
    def refresh_rings(self):
        project=self.project_records.get(self.active_project)
        if not project:return
        source=self.catalog.current.get(project.id)
        self.current={t.id:t for t in source.tasks} if source is not None and source.fresh else {}
        self.known=self.known_by_project[self.active_project]
        self.known.update({t.id:t.label for t in project.tasks})
        signature=tuple((k,self.current[k].phase if k in self.current else "sem fonte recente") for k in self.known)
        if self.ring_signature!=signature:
            self.ring_signature=signature;self.ring_ids=list(self.known)
            self.rings.delete(0,"end")
            for k,label in signature:self.rings.insert("end",f"◉ {self.known[k]} · {label}")
            choice=self.selected or self.selected_by_project.get(self.active_project)
            if choice in self.ring_ids:self.rings.selection_set(self.ring_ids.index(choice));self.choose_ring()
            elif self.ring_ids:self.rings.selection_set(0);self.choose_ring()
            else:
                self.selected=None;self.task_title.configure(text="SUB-CONVERSA");self.task_log.configure(state="normal");self.task_log.delete("1.0","end");self.task_log.configure(state="disabled");self.task_entry.configure(state="disabled")
        self.project_status.configure(text=f"{project.label}\n{len(self.current)} tarefa(s) com fonte recente · {project.phase}")
        self.refresh_info();self.refresh_controls();self.history_info()
        self.history_view.configure(state="normal");self.history_view.delete("1.0","end")
        if self.active_project==ROOT_PROJECT:
            for e in reversed(self.chat.memory.rows()[-12:]):
                self.history_view.insert("end",datetime.fromtimestamp(e["at"]).strftime("%d/%m %H:%M")+" · "+str(e["intent"])+"\n","historical")
        else:
            self.history_view.insert("end","Fonte: "+project.origin+"\n"+project.phase+"\n","historical")
            for t in project.tasks:self.history_view.insert("end",t.label+" · "+t.evidence+"\n","historical")
        self.history_view.configure(state="disabled")
    def refresh_catalog(self):
        self.project_records=self.catalog.refresh()
        signature=tuple((p.id,p.label,p.fresh) for p in self.project_records.values())
        if getattr(self,"project_signature",None)!=signature:
            self.project_signature=signature;self.project_ids=list(self.project_records)
            self.projects.delete(0,"end")
            for pid,label,freshness in signature:self.projects.insert("end",("◎ " if freshness else "○ ")+label)
            pid=self.active_project if self.active_project in self.project_ids else ROOT_PROJECT
            if pid in self.project_ids:self.projects.selection_set(self.project_ids.index(pid));self.choose_project()
        self.refresh_rings();self.status.configure(text=self.native_progress() if self.active_project==ROOT_PROJECT else "Projeto selecionado · "+self.project_records[self.active_project].phase)
    def project_tick(self):
        try:self.refresh_catalog()
        except (OSError,ValueError,TypeError,AttributeError,sqlite3.Error):pass
        if not self.closed:self.root.after(15000,self.project_tick)
    def feed_tick(self):
        try:
            for e in self.feed.reconcile():
                if e["message"] not in self.seen_feed:
                    if len(self.seen_feed)>=256:self.seen_feed.clear()
                    self.seen_feed.add(e["message"]);self.add((ROOT_PROJECT,MANAGER),"BIM · atividade",e["message"])
        except (OSError,ValueError,TypeError,AttributeError):pass
        if not self.closed:self.root.after(15000,self.feed_tick)
    def refresh_controls(self):
        manager=(self.active_project,MANAGER);task=(self.active_project,self.selected)
        self.busy=manager in self.pending
        native_manager=self.active_project==ROOT_PROJECT or self.active_project in self.catalog.current and self.project_records[self.active_project].fresh
        self.button.configure(state="normal" if native_manager and not self.busy else "disabled")
        self.forward_btn.configure(state="normal" if self.selected in self.current and task not in self.pending and not self.busy else "disabled")
        self.task_button.configure(state="normal" if self.selected in self.current and task not in self.pending else "disabled")
        self.task_mic.configure(state="normal" if self.selected in self.current and self.mic_scope is None else "disabled")
        self.manager_mic.configure(state="normal" if native_manager and self.mic_scope is None else "disabled")
        self.status_manager.configure(text="Consultando..." if self.busy else "Gerente · "+("resposta local" if native_manager else "fonte indisponível"))
        self.status_task.configure(text=("Consultando..." if task in self.pending else "Tarefa selecionada · consultas locais") if self.selected else "Sem tarefa selecionada")
    def quick(self,s):
        if self.busy:return
        self.entry.delete(0,"end");self.entry.insert(0,s);self.submit_scope(MANAGER)
    def submit(self,event=None):self.submit_scope(MANAGER)
    def submit_scope(self,scope):
        key=(self.active_project,scope)
        if scope is None or key in self.pending:return
        if scope!=MANAGER and scope not in self.current:return
        if scope==MANAGER and self.active_project!=ROOT_PROJECT and self.active_project not in self.catalog.current:return
        entry=self.entry if scope==MANAGER else self.task_entry
        txt=entry.get().strip()
        if not txt:return
        entry.delete(0,"end");self.add(key,"Você",txt);self.enqueue(key,txt,"user",None)
    def enqueue(self,key,txt,origin,link):
        self.pending.add(key);self.refresh_controls();self.jobs.put((key,txt,origin,link))
    def forward(self):
        task=self.selected;pid=self.active_project;key=(pid,task)
        if task not in self.current or key in self.pending or self.busy:return
        txt=self.entry.get().strip()
        if not txt:return
        link=uuid.uuid4().hex;self.entry.delete(0,"end")
        self.add((pid,MANAGER),"Você",txt,link=link)
        self.add((pid,MANAGER),"BIM · encaminhamento","Pedido direcionado à conversa "+self.known[task]+". Ação não disparada sem autorização.",link=link)
        self.add(key,"Gerente · solicitação encaminhada",txt,link=link)
        self.enqueue(key,txt,"manager",link)
    def work(self):
        while True:
            job=self.jobs.get()
            if job is None:return
            key,txt,origin,link=job
            try:r=self.router.turn(key,txt,origin)
            except Exception:r={"intent":"unavailable","message":"Não consegui validar esta consulta. Nenhuma ação foi disparada.","source":"BIM"}
            self.results.put(("turn",key,r,(origin,link)))
    def dic(self,scope):
        key=(self.active_project,scope)
        if scope is None or self.mic_scope is not None:return
        if scope!=MANAGER and scope not in self.current:return
        if scope==MANAGER and self.active_project!=ROOT_PROJECT and self.active_project not in self.catalog.current:return
        self.mic_scope=key;self.refresh_controls();self.status.configure(text="Ditado local solicitado; fale agora. Não será enviado automaticamente.")
        def worker():
            try:text,error=self.dictation()
            except Exception:text,error=None,"Ditado indisponível."
            self.results.put(("dictation",key,text,error))
        threading.Thread(target=worker,daemon=True).start()
    def accept_dictation(self,key,text,error):
        self.mic_scope=None
        if text:
            entry=self.entry if key==(self.active_project,MANAGER) else self.task_entry if key==(self.active_project,self.selected) else None
            if entry is not None:
                prior=entry.get().strip();entry.delete(0,"end");entry.insert(0,(prior+" "+text).strip()[:500]);entry.focus_set()
            else:self.drafts[key]=(self.drafts.get(key,"")+" "+text).strip()[:500]
            self.status.configure(text="Ditado incorporado ao rascunho original; revise e envie.")
        else:self.status.configure(text=error or "Nenhum texto reconhecido.")
        self.refresh_controls()
    def poll(self):
        try:
            while True:
                kind,key,value,extra=self.results.get_nowait()
                if kind=="dictation":self.accept_dictation(key,value,extra);continue
                r=value;origin,link=extra;pid,scope=key
                self.pending.discard(key)
                self.add(key,"BIM",r.get("message","Resposta inválida."),r.get("intent"),link)
                if scope==MANAGER:self.last=r
                elif origin=="manager":
                    label=self.known_by_project[pid].get(scope,scope)
                    self.add((pid,MANAGER),"BIM · retorno da tarefa",label+": "+r.get("message","Resposta inválida."),r.get("intent"),link)
                if r.get("intent")=="rip_intake_confirmed":
                    try:self.refresh_catalog()
                    except (OSError,ValueError,TypeError,AttributeError,sqlite3.Error):pass
                self.refresh_controls()
        except queue.Empty:pass
        if not self.closed:self.root.after(80,self.poll)
