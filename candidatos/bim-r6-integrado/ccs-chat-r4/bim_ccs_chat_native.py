"""Native BIM CCS chat, separate process: no capture, no supervisor restart."""
import argparse
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
import os
from bim_ccs_chat_host import make_chat, task_state_label
from bim_ccs_feed import Feed
from bim_ccs_conversation import STATE_PT

BG="#0c1422"; PANEL="#132337"; EDGE="#295173"; FG="#e0f1ff"; ACCENT="#62ddfc"; MUTED="#89a9bf"
import re
REPLY_TITLES={"review_status":"Responsáveis e próximos passos","tasks":"Atividades atuais","resources":"Recursos do computador","tools":"Ferramentas disponíveis","history":"Histórico de pedidos","activities_explained":"Entenda os projetos","status":"Estado do projeto","proposal":"Proposta para revisão","proposal_confirmed":"Pedido registrado","proposal_cancelled":"Proposta descartada","manager":"Acompanhamento do projeto","guide":"Orientação","blocked":"Limite de operação","unavailable":"Consulta indisponível","fallback":"Resposta"}
def format_reply(intent,text):
    """Structure rendering without modifying facts supplied by CCS."""
    if not isinstance(text,str):return []
    rows=[]
    if intent in REPLY_TITLES and (intent not in ("fallback","guide","status") or "\n" in text or len(text)>170):rows.append(("section",REPLY_TITLES[intent]))
    if intent in ("tasks","tools","resources","history") and "; " in text and "\n" not in text:
        for lead in ("Papéis previstos no catálogo: ","Registros BIM desta conversa: "):
            if text.startswith(lead):
                rows.append(("paragraph",lead[:-2]));text=text[len(lead):];break
        rows.extend(("bullet",x.strip()) for x in text.split("; ") if x.strip())
        return rows
    for line in text.splitlines():
        line=line.strip()
        if not line:continue
        if re.match(r"^#{1,6}\s+",line):rows.append(("section",re.sub(r"^#{1,6}\s+","",line)))
        elif re.match(r"^(?:[-*•]\s+|\d+[.)]\s+)",line):rows.append(("bullet",re.sub(r"^(?:[-*•]\s+|\d+[.)]\s+)","",line)))
        elif intent=="activities_explained" and ": " in line:
            title,detail=line.split(": ",1);rows.extend([("section",title),("paragraph",detail)])
        else:rows.append(("paragraph",line))
    return rows

class Window:
    def __init__(self,root,chat,qa=False,feed=None):
        self.root=root;self.chat=chat;self.qa=qa;self.feed=feed;self.results=queue.Queue();self.busy=False;self.last=None;self.seen_feed=set()
        root.title("Conversar com BIM")
        root.geometry("1050x690");root.minsize(720,460);root.configure(bg=BG)
        if qa:root.withdraw()
        else:
            root.overrideredirect(True)
            ww=min(1050,max(720,root.winfo_screenwidth()-80));hh=min(690,max(460,root.winfo_screenheight()-100))
            root.geometry(f"{ww}x{hh}+{max(0,(root.winfo_screenwidth()-ww)//2)}+{max(0,(root.winfo_screenheight()-hh)//2)}")
        shell=tk.Frame(root,bg=BG,highlightbackground=EDGE,highlightthickness=1);shell.pack(fill="both",expand=True)
        top=tk.Frame(shell,bg=PANEL,height=44);top.pack(fill="x")
        title=tk.Label(top,text="◉  BIM  •  CONVERSA LOCAL",bg=PANEL,fg=ACCENT,font=("Segoe UI",13,"bold"),padx=12,pady=10)
        title.pack(side="left")
        def press(e):self.dx=e.x_root-root.winfo_x();self.dy=e.y_root-root.winfo_y()
        def move(e):root.geometry(f"+{e.x_root-self.dx}+{e.y_root-self.dy}")
        title.bind("<ButtonPress-1>",press);title.bind("<B1-Motion>",move)
        tk.Button(top,text="×",command=root.destroy,bg=PANEL,fg=FG,bd=0,font=("Segoe UI",16)).pack(side="right",padx=10)
        tk.Button(top,text="—",command=self.minimize,bg=PANEL,fg=FG,bd=0,font=("Segoe UI",14)).pack(side="right")
        self.status=tk.Label(shell,text="BIM • leitura de atividades • sem comandos arbitrários",bg=BG,fg=MUTED,font=("Segoe UI",10),anchor="w",padx=14,pady=10)
        self.status.pack(fill="x")
        body=tk.Frame(shell,bg=BG)
        side=tk.Frame(body,bg=PANEL,width=245);side.pack(side="left",fill="y",padx=(0,10));side.pack_propagate(False)
        tk.Label(side,text="PROJETOS E HISTÓRICO",bg=PANEL,fg=ACCENT,font=("Segoe UI",10,"bold"),anchor="w",padx=10,pady=10).pack(fill="x")
        self.projects=tk.Text(side,wrap="word",bg=PANEL,fg=FG,font=("Segoe UI",10),padx=10,pady=6,relief="flat",state="disabled",width=28,height=8)
        ps=tk.Scrollbar(side,command=self.projects.yview);self.projects.configure(yscrollcommand=ps.set)
        ps.pack(side="right",fill="y");self.projects.pack(fill="both",expand=True)
        self.projects.tag_configure("heading",foreground=ACCENT,font=("Segoe UI",10,"bold"),spacing1=8)
        self.projects.tag_configure("state",foreground="#9ecbe3",spacing3=3)
        self.log=tk.Text(body,wrap="word",bg="#101d2c",fg=FG,font=("Segoe UI",11),padx=12,pady=12,relief="flat",state="disabled",insertbackground=FG,width=30,height=5)
        scroll=tk.Scrollbar(body,command=self.log.yview);self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.log.pack(side="left",fill="both",expand=True)
        self.log.tag_configure("user",foreground="#7ee5ff",background="#1a354b",justify="right",lmargin1=85,lmargin2=85,rmargin=12,spacing1=6,spacing3=8,font=("Segoe UI",11))
        self.log.tag_configure("userlabel",foreground="#7ee5ff",justify="right",rmargin=12,spacing1=12,font=("Segoe UI",10,"bold"))
        self.log.tag_configure("bimlabel",foreground="#8fe6ff",spacing1=14,spacing3=5,font=("Segoe UI",10,"bold"))
        self.log.tag_configure("activitylabel",foreground="#a7c9e4",spacing1=12,spacing3=4,font=("Segoe UI",10,"bold"))
        self.log.tag_configure("paragraph",foreground=FG,lmargin1=12,lmargin2=12,rmargin=16,spacing3=7)
        self.log.tag_configure("section",foreground=ACCENT,font=("Segoe UI",12,"bold"),lmargin1=12,lmargin2=12,spacing1=8,spacing3=4)
        self.log.tag_configure("bullet",foreground=FG,lmargin1=26,lmargin2=40,rmargin=16,spacing3=6)
        self.log.tag_configure("metric",foreground="#7ee5ff",font=("Segoe UI",11,"bold"))
        self.log.tag_configure("emphasis",font=("Segoe UI",11,"bold"))
        self.log.tag_configure("separator",foreground="#37526a",spacing1=8,spacing3=3)
        quick=tk.Frame(shell,bg=BG);quick.pack(fill="x",padx=12,pady=(9,4))
        for label,text in (("Atividades","minhas tarefas"),("Computador","como está computador"),("Ferramentas","quais ferramentas"),("Pedidos","histórico dos pedidos")):
            tk.Button(quick,text=label,command=lambda s=text:self.quick(s),bg=PANEL,fg=ACCENT,activebackground=EDGE,activeforeground=FG,relief="flat",padx=8,pady=5).pack(side="left",padx=(0,6))
        bottom=tk.Frame(shell,bg=PANEL);bottom.pack(fill="x",padx=12,pady=(0,12))
        self.entry=tk.Entry(bottom,bg="#15283e",fg=FG,font=("Segoe UI",12),relief="flat",insertbackground=FG)
        self.entry.pack(side="left",fill="x",expand=True,ipady=10,padx=(8,4),pady=6)
        self.button=tk.Button(bottom,text="Enviar ➤",command=self.submit,bg="#215575",fg=FG,activebackground=EDGE,activeforeground=FG,relief="flat",font=("Segoe UI",10,"bold"),padx=15,pady=9);self.button.pack(side="right",padx=8)
        # Reserve composer and quick actions before the expanding log.
        quick.pack_forget();bottom.pack_forget()
        bottom.pack(side="bottom",fill="x",padx=12,pady=(0,12))
        quick.pack(side="bottom",fill="x",padx=12,pady=(6,4))
        body.pack(side="top",fill="both",expand=True,padx=12)
        self.entry.bind("<Return>",self.submit);self.entry.focus_set()
        if not qa:self.project_tick()
        self.add("BIM","Olá! Posso acompanhar as atividades e os projetos, explicar ferramentas e preparar pedidos de revisão. O que você precisa?")
        if self.feed:
            try:
                self.feed.reconcile()
                unique=list(dict.fromkeys(e["message"] for e in self.feed.latest()))
                for msg in unique[-4:]:self.add_activity(msg)
            except (OSError,ValueError,TypeError):pass
            root.after(15000,self.feed_tick)
        root.after(80,self.poll)
        if not qa:
            root.update_idletasks();root.deiconify();root.lift();root.attributes("-topmost",True);root.after(500,lambda:root.attributes("-topmost",False));root.after(100,self.entry.focus_set)
    def feed_tick(self):
        try:
            for e in self.feed.reconcile():self.add_activity(e["message"])
        except (OSError,ValueError,TypeError):pass
        self.root.after(15000,self.feed_tick)
    def add_activity(self,message):
        if message in self.seen_feed:return
        if len(self.seen_feed)>=256:self.seen_feed.clear()
        self.seen_feed.add(message);self.add("BIM • atividade",message)
    def project_tick(self):
        try:
            rows=self.chat.source()
            events=self.chat.memory.rows()[-12:]
            value=tuple((t.label,t.state,t.detail) for t in rows),tuple((e.get("task_id"),e.get("intent"),e.get("at")) for e in events)
            if getattr(self,"project_value",None)!=value:
                self.project_value=value
                self.projects.configure(state="normal");self.projects.delete("1.0","end")
                if not rows:self.projects.insert("end","Sem leitura recente verificada.\n","state")
                for t in rows:
                    self.projects.insert("end",t.label+"\n","heading")
                    self.projects.insert("end",task_state_label(t)+"\n","state")
                    for detail in t.detail.split("; "):
                        if detail.strip():self.projects.insert("end","• "+detail.strip()+"\n")
                    self.projects.insert("end","\n")
                self.projects.insert("end","HISTÓRICO DE PEDIDOS\n","heading")
                from datetime import datetime
                labels={t.id:t.label for t in rows}
                for e in reversed(events):
                    at=datetime.fromtimestamp(e["at"]).strftime("%d/%m %H:%M")
                    name=labels.get(e.get("task_id"),"Conversa")
                    self.projects.insert("end",at+" · "+name+"\n","state")
                    self.projects.insert("end",REPLY_TITLES.get(e["intent"],e["intent"].replace("_"," ").capitalize())+"\n")
                self.projects.configure(state="disabled")
        except (OSError,ValueError,TypeError,AttributeError):
            pass
        self.root.after(15000,self.project_tick)
    def minimize(self):
        self.root.overrideredirect(False);self.root.iconify()
        def restore(event):
            if event.widget is self.root:
                self.root.unbind("<Map>")
                self.root.after_idle(lambda:self.root.overrideredirect(True))
        self.root.bind("<Map>",restore)
    def rich_line(self,text,style):
        pieces=re.split(r"(\*\*[^*]+\*\*|(?<![\w])\d+(?:[.,]\d+)*(?:\s?(?:%|GiB|GB|MB))?)",text)
        for piece in pieces:
            if not piece:continue
            if piece.startswith("**") and piece.endswith("**"):self.log.insert("end",piece[2:-2],(style,"emphasis"))
            elif re.fullmatch(r"\d+(?:[.,]\d+)*(?:\s?(?:%|GiB|GB|MB))?",piece):self.log.insert("end",piece,(style,"metric"))
            else:self.log.insert("end",piece,style)
    def add(self,who,txt,intent=None):
        bottom=self.log.yview()[1]>=0.98
        self.log.configure(state="normal")
        if who=="Você":
            self.log.insert("end",who+"\n","userlabel");self.log.insert("end",txt+"\n","user")
        else:
            activity=who!="BIM"
            self.log.insert("end",("ATUALIZAÇÃO DO PROJETO" if activity else "BIM")+"\n","activitylabel" if activity else "bimlabel")
            for style,line in format_reply(intent,txt):
                if style=="bullet":self.log.insert("end","• ",style)
                self.rich_line(line,style);self.log.insert("end","\n",style)
        self.log.insert("end","\n","separator");self.log.configure(state="disabled")
        if bottom or who=="Você":self.log.see("end")
    def quick(self,s):
        if self.busy:return
        self.entry.delete(0,"end");self.entry.insert(0,s);self.submit()
    def submit(self,event=None):
        if self.busy:return
        text=self.entry.get().strip()
        if not text:return
        self.entry.delete(0,"end");self.add("Você",text);self.busy=True;self.button.configure(state="disabled")
        self.status.configure(text="Consultando...")
        def worker():
            try:r=self.chat.turn(text)
            except Exception:r={"intent":"unavailable","message":"Não consegui validar esta consulta. Nenhuma ação foi disparada.","source":"BIM"}
            self.results.put(r)
        threading.Thread(target=worker,daemon=True).start()
    def poll(self):
        try:r=self.results.get_nowait()
        except queue.Empty:r=None
        if r is not None:
            self.last=r;self.add("BIM",r["message"],r.get("intent"));self.status.configure(text=("BIM • resposta local" if r.get("source","").startswith("CCS") else r.get("source","BIM"))+" • "+r.get("intent",""));self.busy=False;self.button.configure(state="normal")
        self.root.after(80,self.poll)

def record_chat_pid(lock):
    """Same history.lock as R4; the first byte remains the exclusivity lock."""
    try:lock.seek(1);lock.truncate();lock.write(str(os.getpid()).encode("ascii")+b"\n");lock.flush()
    except OSError:return False
    return True

def focus_existing_chat(lock):
    """Best-effort foreground of the one exact PID/title from the same lock.
    No process termination, no arbitrary window manipulation. Old R4 lock
    without owner PID safely yields no focus.
    """
    if os.name!="nt":return False
    try:
        lock.seek(1);raw=lock.read(24).strip()
        if not re.fullmatch(rb"[1-9][0-9]{0,9}",raw):return False
        pid=int(raw)
        if pid==os.getpid():return False
        import ctypes
        from ctypes import wintypes as W
        u=ctypes.WinDLL("user32",use_last_error=True)
        cbtype=ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
        u.GetWindowThreadProcessId.argtypes=[W.HWND,ctypes.POINTER(W.DWORD)]
        u.GetWindowThreadProcessId.restype=W.DWORD
        u.GetWindowTextW.argtypes=[W.HWND,W.LPWSTR,ctypes.c_int];u.GetWindowTextW.restype=ctypes.c_int
        u.IsWindowVisible.argtypes=[W.HWND];u.IsWindowVisible.restype=W.BOOL
        u.ShowWindow.argtypes=[W.HWND,ctypes.c_int];u.ShowWindow.restype=W.BOOL
        u.SetForegroundWindow.argtypes=[W.HWND];u.SetForegroundWindow.restype=W.BOOL
        u.EnumWindows.argtypes=[cbtype,W.LPARAM];u.EnumWindows.restype=W.BOOL
        found=[]
        @cbtype
        def inspect(hwnd,unused):
            owner=W.DWORD();u.GetWindowThreadProcessId(hwnd,ctypes.byref(owner))
            if owner.value!=pid or not u.IsWindowVisible(hwnd):return True
            title=ctypes.create_unicode_buffer(128);u.GetWindowTextW(hwnd,title,len(title))
            if title.value!="Conversar com BIM":return True
            found.append(hwnd);u.ShowWindow(hwnd,9);u.SetForegroundWindow(hwnd);return False
        u.EnumWindows(inspect,0)
        return bool(found)
    except (OSError,ValueError,AttributeError,TypeError):return False

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage",type=Path,required=True);p.add_argument("--history",type=Path,required=True)
    p.add_argument("--qa",action="store_true");p.add_argument("--loaded-model",action="store_true")
    a=p.parse_args();lock=None
    if not a.qa and os.name=="nt":
        import msvcrt
        a.history.parent.mkdir(parents=True,exist_ok=True)
        lock=open(a.history.with_suffix(".lock"),"a+b")
        if lock.tell()==0:lock.write(b"0");lock.flush()
        lock.seek(0)
        try:msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:
            focus_existing_chat(lock);lock.close();return
        record_chat_pid(lock)
    chat=make_chat(a.stage,a.history,a.loaded_model)
    from bim_ccs_three_pane import ThreePaneWindow
    root=tk.Tk();window=ThreePaneWindow(root,chat,a.qa,Feed(a.stage,a.history.with_name("activity-feed.json")),format_reply=format_reply)
    if a.qa:
        requests=["Olá BIM!","minhas tarefas","quais ferramentas","como está computador","continue o MOTRIZ","sim","cancelar","histórico dos pedidos","execute powershell"]
        received=[];error=[]
        def step():
            if window.busy:
                root.after(80,step);return
            if window.last is not None:
                received.append({"intent":window.last["intent"],"source":window.last.get("source")})
                window.last=None
            if requests:
                window.quick(requests.pop(0));root.after(80,step)
            else:root.quit()
        root.after(80,step);root.after(30000,lambda:(error.append("timeout"),root.quit()));root.mainloop();root.destroy()
        expected=["greeting","tasks","tools","resources","proposal","clarification","proposal_cancelled","history","blocked"]
        if error or [x["intent"] for x in received]!=expected:raise AssertionError(str(received)+str(error))
        print(json.dumps({"schema":"bim-ccs-native-qa/1","native_entrypoint":True,"ui_submit_path":True,"turns":received,"model_used":False,"activity_started":False},ensure_ascii=True))
    else:
        try:root.mainloop()
        finally:
            if lock is not None:
                try:lock.seek(1);lock.truncate();lock.flush()
                except OSError:pass
                finally:lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
if __name__=="__main__":main()
