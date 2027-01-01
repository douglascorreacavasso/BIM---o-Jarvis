"""Native Tk BIM conversation workspace; no browser and no fake project admission."""
from __future__ import annotations
import queue
import threading
import tkinter as tk
from tkinter import ttk
import base64, math, struct, zlib
from datetime import datetime
from pathlib import Path
from collections import defaultdict
import sqlite3, time, uuid
from bim_ccs_workspace import ROOT_PROJECT, TranscriptStore, ProjectCatalog, WorkspaceRouter, Event, clean, SECRET_RX, ProjectTask
from dataclasses import replace
from bim_ccs_chat_host import task_state_label, worker_guard_projection
from bim_ccs_threads import ConversationRouter, ThreadJournal, ProgressObserver, LocalWindowsDictation, MANAGER

BG="#111820"; PANEL="#17222d"; EDGE="#344754"; FG="#e5edf3"; ACCENT="#76d9ef"; MUTED="#a0afbb"; LOG="#14202a"
COMPOSER="#1d2b36"; OUTLINE="#435765"; BUTTON_HOVER="#2b4050"; INACTIVE="#617280"
ICON_LINES={
    "mic": [(7,4,7,11),(11,4,11,11),(7,4,8,2),(8,2,10,2),(10,2,11,4),(7,11,9,13),(9,13,11,11),
            (4,9,4,12),(4,12,6,15),(6,15,12,15),(12,15,14,12),(14,12,14,9),(9,15,9,17),(6,17,12,17)],
    "send": [(9,15,9,3),(9,3,4,8),(9,3,14,8)],
    "forward": [(3,14,3,8),(3,8,14,8),(14,8,10,4),(14,8,10,12)],
    "minimize": [(4,13,14,13)],
    "maximize": [(4,4,14,4),(14,4,14,14),(14,14,4,14),(4,14,4,4)],
    "restore": [(7,3,15,3),(15,3,15,11),(3,6,11,6),(11,6,11,15),(11,15,3,15),(3,15,3,6)],
    "close": [(4,4,14,14),(14,4,4,14)]
}
def icon_png(name,color,size):
    """Small original geometric line icons; antialias with 4 subpixel samples, no assets/network."""
    rgb=tuple(int(color[i:i+2],16) for i in (1,3,5));segments=ICON_LINES[name]
    def dist(px,py,x1,y1,x2,y2):
        vx,vy=x2-x1,y2-y1; t=max(0,min(1,((px-x1)*vx+(py-y1)*vy)/(vx*vx+vy*vy)))
        return math.hypot(px-x1-t*vx,py-y1-t*vy)
    raw=bytearray()
    for y in range(size):
        raw.append(0)
        for x in range(size):
            hits=sum(any(dist((x+dx)*18/size,(y+dy)*18/size,*line)<=.75 for line in segments)
                     for dx in (.25,.75) for dy in (.25,.75))
            raw.extend((*rgb,round(hits*255/4)))
    def chunk(kind,data):return struct.pack(">I",len(data))+kind+data+struct.pack(">I",zlib.crc32(kind+data)&0xffffffff)
    return b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",size,size,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw))+chunk(b"IEND",b"")

class ThreePaneWindow:
    def __init__(self,root,chat,qa=False,feed=None,format_reply=None,dictation=None,journal=None,project_provider=None,transcript_store=None,managed_project_provider=None):
        self.root=root;self.chat=chat;self.qa=qa;self.feed=feed
        self.format_reply=format_reply or (lambda intent,txt:[("paragraph",txt)])
        path=Path(chat.memory.path)
        self.store=transcript_store or TranscriptStore(path.with_name("conversation-workspace-v1.sqlite3"))
        self.root_router=ConversationRouter(chat,journal or ThreadJournal(path.with_name("task-thread-metadata.json")))
        self.catalog=ProjectCatalog(chat,self.root_router,self.store,provider=project_provider or self.native_project_provider(),managed_provider=managed_project_provider if managed_project_provider is not None else self.managed_project_provider())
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
        top=tk.Frame(shell,bg=BG);top.pack(fill="x")
        title=tk.Label(top,text="◉  BIM",bg=BG,fg=ACCENT,font=("Segoe UI",12,"bold"),padx=12,pady=9)
        title.pack(side="left");title.bind("<ButtonPress-1>",self.press);title.bind("<B1-Motion>",self.move)
        if hasattr(root,"tk"):
            self.close_btn=self.icon_button(top,"close","Fechar",self.close,background=BG,size=17,window=True)
            self.max_btn=self.icon_button(top,"maximize","Maximizar",self.maximize,background=BG,size=17,window=True)
            self.min_btn=self.icon_button(top,"minimize","Minimizar",self.minimize,background=BG,size=17,window=True)
            for b in (self.close_btn,self.max_btn,self.min_btn):b.pack(side="right",padx=(0,2),pady=2)
            title.bind("<Double-Button-1>",lambda e:self.maximize())
            top.bind("<ButtonPress-1>",self.press);top.bind("<B1-Motion>",self.move)
            style=ttk.Style(root);style.theme_use("clam")
            style.configure("BIM.Vertical.TScrollbar",troughcolor=LOG,background="#394b59",bordercolor=LOG,arrowcolor=MUTED,lightcolor="#394b59",darkcolor="#394b59",gripcount=0,width=8)
            style.map("BIM.Vertical.TScrollbar",background=[("active","#587282")])
        else:
            self.btn(top,"×",self.close,side="right");self.btn(top,"□",self.maximize,side="right");self.btn(top,"−",self.minimize,side="right")
        self.status=tk.Label(shell,text="BIM · consultas e pedidos com escopo",bg=BG,fg=MUTED,anchor="w",padx=12,pady=7)
        self.status.pack(fill="x")
        shell.bind("<Configure>",lambda e:self.status.configure(wraplength=max(600,e.width-20)))
        panes=tk.PanedWindow(shell,bg=BG,orient="horizontal",showhandle=False,sashwidth=6,sashrelief="flat",bd=0)
        panes.pack(fill="both",expand=True,padx=9,pady=(0,9))
        left=tk.Frame(panes,bg=PANEL,width=215);center=tk.Frame(panes,bg=PANEL,width=520);right=tk.Frame(panes,bg=PANEL,width=430)
        self.pane=panes;self.left=left;self.center=center;self.right=right
        for frame,width,minimum in ((left,215,175),(center,520,315),(right,430,305)):
            panes.add(frame,width=width,minsize=minimum,stretch="always")
        self.heading(left,"PROJETOS")
        project_list_frame=tk.Frame(left,bg=PANEL);project_list_frame.pack(fill="x",padx=9,pady=(0,6))
        self.projects=tk.Listbox(project_list_frame,bg=PANEL,fg=FG,selectbackground=EDGE,selectforeground=FG,bd=0,
                                 height=6,exportselection=False,highlightthickness=0,font=("Segoe UI",10))
        project_scroll=self.scrollbar(project_list_frame,self.projects.yview);self.projects.configure(yscrollcommand=project_scroll.set);project_scroll.pack(side="right",fill="y");self.projects.pack(side="left",fill="both",expand=True);self.projects.bind("<<ListboxSelect>>",self.choose_project)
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
        
        self.status_manager=tk.Label(center,text="Gerente disponível",bg=PANEL,fg=MUTED,anchor="w",padx=8)
        self.status_manager.pack(side="bottom",fill="x")
        self.log=self.textpane(center)
        self.heading(right,"TAREFAS / ANÉIS DO PROJETO")
        ring_list_frame=tk.Frame(right,bg=PANEL);ring_list_frame.pack(fill="x",padx=9,pady=(0,5))
        self.rings=tk.Listbox(ring_list_frame,bg=LOG,fg=FG,selectbackground=EDGE,selectforeground=FG,bd=0,
                              height=4,exportselection=False,highlightthickness=1,highlightbackground=EDGE,font=("Segoe UI",10))
        ring_scroll=self.scrollbar(ring_list_frame,self.rings.yview);self.rings.configure(yscrollcommand=ring_scroll.set);ring_scroll.pack(side="right",fill="y");self.rings.pack(side="left",fill="both",expand=True);self.rings.bind("<<ListboxSelect>>",self.choose_ring)
        detail_frame=tk.Frame(right,bg=LOG);detail_frame.pack(fill="x",padx=8,pady=(0,4))
        self.ring_info=tk.Text(detail_frame,wrap="word",height=5,width=24,bg=LOG,fg=MUTED,
                              state="disabled",bd=0,padx=7,pady=4,font=("Segoe UI",9))
        sbar=self.scrollbar(detail_frame,self.ring_info.yview)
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
        tk.Label(parent,text=text,bg=PANEL,fg=FG,font=("Segoe UI",10,"bold"),anchor="w",padx=12,pady=10).pack(fill="x")
    def scrollbar(self,parent,command):
        if hasattr(parent,"tk"):return ttk.Scrollbar(parent,style="BIM.Vertical.TScrollbar",command=command)
        return tk.Scrollbar(parent,command=command)
    def btn(self,parent,text,fn,side="left",padx=3):
        w=tk.Button(parent,text=text,command=fn,bg=PANEL,fg=FG,activebackground=BUTTON_HOVER,activeforeground=FG,bd=0,relief="flat",font=("Segoe UI",9),padx=5,pady=5,highlightthickness=0)
        w.pack(side=side,padx=padx);return w
    def textpane(self,parent,small=False):
        frame=tk.Frame(parent,bg=LOG);frame.pack(fill="both",expand=True,padx=8,pady=5)
        log=tk.Text(frame,wrap="word",bg=LOG,fg=FG,insertbackground=FG,font=("Segoe UI",9 if small else 11),padx=10,pady=8,
                    relief="flat",state="disabled",width=20,height=4)
        scroll=self.scrollbar(frame,log.yview);log.configure(yscrollcommand=scroll.set);scroll.pack(side="right",fill="y");log.pack(side="left",fill="both",expand=True)
        for tag,opts in (
            ("user",dict(foreground="#d5e7f0",background="#263b49",justify="right",lmargin1=27,lmargin2=27,rmargin=6,spacing3=7)),
            ("label",dict(foreground=ACCENT,spacing1=9,font=("Segoe UI",10,"bold"))),
            ("section",dict(foreground=ACCENT,font=("Segoe UI",11,"bold"),spacing1=7)),
            ("paragraph",dict(foreground=FG,spacing3=5,lmargin1=5,lmargin2=5)),
            ("bullet",dict(foreground=FG,spacing3=4,lmargin1=15,lmargin2=25)),
            ("historical",dict(foreground=MUTED,spacing3=4))
        ):log.tag_configure(tag,**opts)
        return log
    def icon_button(self,parent,name,label,fn,background=COMPOSER,size=18,window=False,accent=False):
        # Native Button retains keyboard navigation, command and disabled semantics.
        fill="#afc0cd" if window else FG
        normalbg="#345b69" if accent else background
        img=tk.PhotoImage(master=parent,data=base64.b64encode(icon_png(name,fill,size)))
        inactive=tk.PhotoImage(master=parent,data=base64.b64encode(icon_png(name,INACTIVE,size)))
        b=tk.Button(parent,text=label,image=img,compound="none",command=fn,width=size+5,height=size+5,
                    bg=normalbg,fg=FG,activebackground="#773748" if name=="close" else BUTTON_HOVER,
                    relief="flat",bd=0,highlightthickness=1,highlightbackground=background,highlightcolor=ACCENT,
                    takefocus=True,padx=3,pady=3,cursor="hand2")
        b._normal_image=img;b._disabled_image=inactive;b._glyph=name;b._caption=label
        old=b.configure
        def configure(*args,**kw):
            if "state" in kw:kw.setdefault("image",b._disabled_image if kw["state"]=="disabled" else b._normal_image)
            return old(*args,**kw)
        b.configure=configure;b.config=configure
        def change_icon(glyph):
            b._glyph=glyph
            b._normal_image=tk.PhotoImage(master=parent,data=base64.b64encode(icon_png(glyph,fill,size)))
            b._disabled_image=tk.PhotoImage(master=parent,data=base64.b64encode(icon_png(glyph,INACTIVE,size)))
            old(image=b._disabled_image if b.cget("state")=="disabled" else b._normal_image)
        b.change_icon=change_icon
        b.bind("<Return>",lambda event:(b.invoke(),"break")[1])
        # Native focus remains apparent. Hover hint is local only, and dismissed immediately.
        hint=[None]
        def show(e):
            if b.cget("state")=="disabled" or not b.winfo_ismapped():return
            tip=tk.Toplevel(b);tip.overrideredirect(True);tip.attributes("-topmost",True)
            tk.Label(tip,text=label,bg="#283746",fg=FG,font=("Segoe UI",9),padx=7,pady=4).pack()
            tip.update_idletasks();tip.geometry(f"+{max(0,b.winfo_rootx()-max(0,tip.winfo_reqwidth()-b.winfo_width()))}+{max(0,b.winfo_rooty()-tip.winfo_reqheight()-4)}")
            hint[0]=tip
        def hide(e=None):
            if hint[0] is not None:hint[0].destroy();hint[0]=None
        b.bind("<Enter>",show);b.bind("<Leave>",hide);b.bind("<ButtonPress-1>",hide,add="+");b.bind("<Destroy>",hide,add="+")
        return b
    def composer(self,parent,fixed):
        scope=lambda:fixed if fixed is not None else self.selected
        if not hasattr(parent,"tk"):
            # Nonvisual unit-test double only; all actual Tk entrypoints use the integrated field.
            bar=tk.Frame(parent,bg=PANEL);bar.pack(side="bottom",fill="x",padx=9,pady=(5,13))
            send=self.btn(bar,"Enviar",lambda:self.submit_scope(scope()),side="right")
            mic=self.btn(bar,"Microfone",lambda:self.dic(scope()),side="right")
            entry=tk.Entry(bar,bg=COMPOSER,fg=FG,width=3);entry.pack(side="left",fill="x",expand=True)
            if fixed==MANAGER:self.forward_btn=self.btn(bar,"Encaminhar",self.forward,side="right")
            entry.bind("<Return>",lambda event:self.submit_scope(scope()))
            return bar,entry,send,mic
        bar=tk.Canvas(parent,bg=PANEL,height=54,highlightthickness=0,bd=0)
        bar.pack(side="bottom",fill="x",padx=12,pady=(7,13))
        def shape(event):
            w,h=event.width,event.height;r=13
            bar.delete("body")
            points=(2+r,2,w-2-r,2,w-2,2,w-2,2+r,w-2,h-2-r,w-2,h-2,w-2-r,h-2,2+r,h-2,2,h-2,2,h-2-r,2,2+r,2,2)
            active=getattr(bar,"has_focus",False)
            bar.create_polygon(*points,smooth=True,splinesteps=16,fill=COMPOSER,outline=ACCENT if active else OUTLINE,width=1,tags="body")
            bar.tag_lower("body")
        bar.bind("<Configure>",shape)
        controls=tk.Frame(bar,bg=COMPOSER)
        controls.place(relx=1,x=-10,y=9,anchor="ne",height=36)
        send=self.icon_button(controls,"send","Enviar mensagem",lambda:self.submit_scope(scope()),accent=True)
        mic=self.icon_button(controls,"mic","Ditado local",lambda:self.dic(scope()))
        send.pack(side="right",padx=(3,0));mic.pack(side="right",padx=2)
        if fixed==MANAGER:
            self.forward_btn=self.icon_button(controls,"forward","Encaminhar à tarefa",self.forward)
            self.forward_btn.pack(side="right",padx=2)
        reserved=130 if fixed==MANAGER else 98
        text=tk.StringVar(master=bar)
        entry=tk.Entry(bar,textvariable=text,bg=COMPOSER,fg=FG,font=("Segoe UI",10),relief="flat",bd=0,
                       highlightthickness=0,insertbackground=FG,width=3,disabledbackground=COMPOSER,disabledforeground=INACTIVE)
        entry.place(x=13,y=12,relwidth=1,width=-reserved,height=30)
        # Placeholder is a separate label; it never enters the command or history.
        placeholder=tk.Label(bar,text="Mensagem ao gerente..." if fixed==MANAGER else "Responder à tarefa...",
                             bg=COMPOSER,fg=MUTED,font=("Segoe UI",10),anchor="w",padx=0)
        def placeholder_update(*args):
            if not text.get() and bar.focus_get()!=entry:
                placeholder.place(x=13,y=12,relwidth=1,width=-reserved,height=30)
            else:placeholder.place_forget()
        text.trace_add("write",placeholder_update)
        placeholder.bind("<Button-1>",lambda e:entry.focus_set())
        def focus(e):
            bar.has_focus=bar.focus_get()==entry
            shape(type("Size",(),{"width":bar.winfo_width(),"height":bar.winfo_height()})())
            placeholder_update()
        entry.bind("<FocusIn>",focus);entry.bind("<FocusOut>",focus)
        entry.bind("<Return>",lambda event:(self.submit_scope(scope()),"break")[1])
        placeholder_update()
        bar._entry=entry;bar._controls=controls
        return bar,entry,send,mic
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
            if hasattr(self,"max_btn"):self.max_btn.change_icon("maximize")
        else:
            self.former_geometry=self.root.geometry()
            self.root.geometry(f"{self.root.winfo_screenwidth()}x{max(540,self.root.winfo_screenheight()-48)}+0+0")
            if hasattr(self,"max_btn"):self.max_btn.change_icon("restore")
    def close(self):
        if self.pending or self.mic_scope is not None:
            self.status.configure(text="Aguarde o retorno da consulta ou do ditado antes de fechar.")
            return
        self.closed=True;self.jobs.put(None);self.root.destroy()
    def managed_project_provider(self):
        stage=getattr(getattr(self.chat,"source",None),"stage",None)
        if stage is None:return None
        try:
            from bim_project_manager import ProjectContext
            from bim_native_project_catalog import ManagedCatalogAdapter
            from pathlib import Path
            from bim_priority_policy import load_policy
            # Local, explicit policy file only; the UI does not create or mutate it.
            return ManagedCatalogAdapter(lambda:ProjectContext(stage),
                priority_loader=lambda:load_policy(Path(stage)/"priority-policy-v1.json"))
        except (ImportError,ValueError,TypeError):return None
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
            guard=worker_guard_projection(status,time.time())
            # Compact banner; full distinct samples and deltas are in the selected ring.
            if guard:return "Supervisor · "+clean(w["reason"],500)+" | "+guard[0]+" | "+counters
            return "Supervisor · "+clean(w["reason"],500)+" | "+counters
        guard=worker_guard_projection(status,time.time())
        return self.observer.observe(status)+" | "+guard[0] if guard else self.observer.observe(status)
    def show_ring_detail(self,message):
        if getattr(self,"detail_text",None)==message:return
        self.detail_text=message;self.ring_info.configure(state="normal");self.ring_info.delete("1.0","end")
        self.ring_info.insert("end",message);self.ring_info.configure(state="disabled")
    def refresh_info(self):
        task=self.current.get(self.selected)
        if not task:self.show_ring_detail("Fonte recente da tarefa indisponível. A conversa permanece preservada.")
        else:
            message=task.phase+" · "+task.detail.replace("; ","\n")+"\n"+task.evidence
            if self.active_project==ROOT_PROJECT and task.id=="mining" and "Gatilho do trabalhador:" not in message and "Amostra posterior do trabalhador:" not in message:message+="\n"+self.native_progress()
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
