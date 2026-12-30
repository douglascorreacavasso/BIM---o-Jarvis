"""Native BIM CCS chat, separate process: no capture, no supervisor restart."""
import argparse
import json
import queue
import threading
import tkinter as tk
from pathlib import Path
import os
from bim_ccs_chat_host import make_chat
from bim_ccs_feed import Feed

BG="#0c1422"; PANEL="#132337"; EDGE="#295173"; FG="#e0f1ff"; ACCENT="#62ddfc"; MUTED="#89a9bf"
class Window:
    def __init__(self,root,chat,qa=False,feed=None):
        self.root=root;self.chat=chat;self.qa=qa;self.feed=feed;self.results=queue.Queue();self.busy=False;self.last=None
        root.title("Conversar com BIM")
        root.geometry("760x580");root.minsize(560,460);root.configure(bg=BG)
        if qa:root.withdraw()
        else:root.overrideredirect(True)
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
        body=tk.Frame(shell,bg=BG);body.pack(fill="both",expand=True,padx=12)
        self.log=tk.Text(body,wrap="word",bg="#101d2c",fg=FG,font=("Segoe UI",11),padx=12,pady=12,relief="flat",state="disabled",insertbackground=FG)
        scroll=tk.Scrollbar(body,command=self.log.yview);self.log.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right",fill="y");self.log.pack(side="left",fill="both",expand=True)
        self.log.tag_configure("user",foreground="#7ee5ff",spacing1=7,spacing3=4,font=("Segoe UI",11,"bold"))
        self.log.tag_configure("bim",foreground=FG,spacing3=9)
        quick=tk.Frame(shell,bg=BG);quick.pack(fill="x",padx=12,pady=(9,4))
        for label,text in (("Atividades","minhas tarefas"),("Computador","como está computador"),("Ferramentas","quais ferramentas"),("Pedidos","histórico dos pedidos")):
            tk.Button(quick,text=label,command=lambda s=text:self.quick(s),bg=PANEL,fg=ACCENT,activebackground=EDGE,activeforeground=FG,relief="flat",padx=8,pady=5).pack(side="left",padx=(0,6))
        bottom=tk.Frame(shell,bg=PANEL);bottom.pack(fill="x",padx=12,pady=(0,12))
        self.entry=tk.Entry(bottom,bg="#15283e",fg=FG,font=("Segoe UI",12),relief="flat",insertbackground=FG)
        self.entry.pack(side="left",fill="x",expand=True,ipady=10,padx=(8,4),pady=6)
        self.button=tk.Button(bottom,text="Enviar ➤",command=self.submit,bg="#215575",fg=FG,activebackground=EDGE,activeforeground=FG,relief="flat",font=("Segoe UI",10,"bold"),padx=15,pady=9);self.button.pack(side="right",padx=8)
        self.entry.bind("<Return>",self.submit);self.entry.focus_set()
        self.add("BIM","Olá! Posso acompanhar as três atividades, explicar ferramentas e preparar pedidos de revisão. O que você precisa?")
        if self.feed:
            try:
                self.feed.reconcile()
                for e in self.feed.latest():self.add("BIM • atividade",e["message"])
            except (OSError,ValueError,TypeError):pass
            root.after(15000,self.feed_tick)
        root.after(80,self.poll)
    def feed_tick(self):
        try:
            for e in self.feed.reconcile():self.add("BIM • atividade",e["message"])
        except (OSError,ValueError,TypeError):pass
        self.root.after(15000,self.feed_tick)
    def minimize(self):
        self.root.overrideredirect(False);self.root.iconify()
        self.root.bind("<Map>",lambda _:self.root.overrideredirect(True))
    def add(self,who,txt):
        self.log.configure(state="normal");self.log.insert("end",who+"\n"+txt+"\n\n","user" if who=="Você" else "bim");self.log.configure(state="disabled");self.log.see("end")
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
            self.last=r;self.add("BIM",r["message"]);self.status.configure(text=("BIM • resposta local" if r.get("source","").startswith("CCS") else r.get("source","BIM"))+" • "+r.get("intent",""));self.busy=False;self.button.configure(state="normal")
        self.root.after(80,self.poll)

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
        except OSError:lock.close();return
    chat=make_chat(a.stage,a.history,a.loaded_model)
    root=tk.Tk();window=Window(root,chat,a.qa,Feed(a.stage,a.history.with_name("activity-feed.json")))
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
                lock.seek(0);msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1);lock.close()
if __name__=="__main__":main()
