"""BIM V3 native Windows bubble + tray. Reads supervisor status; no DB/client polling or work execution."""
import os,sys,pathlib,json,time,ctypes,queue,threading,subprocess,uuid,argparse,urllib.request
from ctypes import wintypes as W
import tkinter as tk
from tkinter import messagebox
from PIL import Image,ImageDraw,ImageFont,ImageTk
import psutil
from supervisor_monitor import locate
from companion_model import classify_status,clamp_position,initial_position,should_drag,COLORS
from companion_tray import Tray
from companion_metrics import snapshot,Snapshot,format_hover
from companion_proactivity import apply_proactivity
from companion_chat import open_chat
from companion_art import make_art
from collections import OrderedDict
if os.name!='nt':raise RuntimeError('Windows companion only')
U=ctypes.WinDLL('user32',use_last_error=True)
try:U.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:pass
U.GetAncestor.argtypes=[W.HWND,W.UINT];U.GetAncestor.restype=W.HWND
U.IsWindowVisible.argtypes=[W.HWND];U.IsWindowVisible.restype=W.BOOL
U.MonitorFromPoint.argtypes=[W.POINT,W.DWORD];U.MonitorFromPoint.restype=W.HANDLE
class MONITORINFO(ctypes.Structure):
    _fields_=[('cbSize',W.DWORD),('rcMonitor',W.RECT),('rcWork',W.RECT),('dwFlags',W.DWORD)]
U.GetMonitorInfoW.argtypes=[W.HANDLE,ctypes.POINTER(MONITORINFO)];U.GetMonitorInfoW.restype=W.BOOL
U.GetDpiForWindow.argtypes=[W.HWND];U.GetDpiForWindow.restype=W.UINT
U.ShowWindow.argtypes=[W.HWND,ctypes.c_int];U.SetWindowPos.argtypes=[W.HWND,W.HWND,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,W.UINT]
GetLong=U.GetWindowLongPtrW;GetLong.argtypes=[W.HWND,ctypes.c_int];GetLong.restype=ctypes.c_ssize_t
SetLong=U.SetWindowLongPtrW;SetLong.argtypes=[W.HWND,ctypes.c_int,ctypes.c_ssize_t];SetLong.restype=ctypes.c_ssize_t
def workarea(x,y):
    h=U.MonitorFromPoint(W.POINT(int(x),int(y)),2)
    info=MONITORINFO();info.cbSize=ctypes.sizeof(info)
    if h and U.GetMonitorInfoW(h,ctypes.byref(info)):
        r=info.rcWork;return r.left,r.top,r.right,r.bottom
    return 0,0,U.GetSystemMetrics(0),U.GetSystemMetrics(1)
def atomic(path,data):
    tmp=path.with_name(path.name+'.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8');os.replace(tmp,path)
def read_state(stage):
    try:
        f=stage/'status.json'
        if f.stat().st_size>262144:return {}
        return json.loads(f.read_text(encoding='utf8'))
    except (OSError,ValueError):return {}
class Companion:
    def __init__(self,stage,qa=False):
        self.stage=pathlib.Path(stage).resolve();self.qa=qa;self.stage.mkdir(parents=True,exist_ok=True)
        self.prod=(pathlib.Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1').resolve()
        if qa:
            if self.stage==self.prod or not (self.stage/'companion-qa.marker').is_file():raise RuntimeError('Separate QA stage required')
        elif self.stage!=self.prod:raise RuntimeError('Invalid companion stage')
        self.app=pathlib.Path(__file__).resolve().parent
        self.python=(pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs'/'BIM'/'python'/'pythonw.exe') if not qa else pathlib.Path(sys.executable)
        import msvcrt
        self.lock_file=(self.stage/'companion.lock').open('a+b')
        if self.lock_file.tell()==0:self.lock_file.write(b'0');self.lock_file.flush()
        self.lock_file.seek(0)
        try:msvcrt.locking(self.lock_file.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:self.lock_file.close();raise RuntimeError('BIM companion already running')
        self.events=queue.Queue();self.chat_process=None;self.panel=None;self.panel_token=None;self.exit_requested=False;self.state='error';self.tip='BIM: consultando';self.frame=0;self.images=OrderedDict();self.metrics=Snapshot("error");self.hover_job=None;self.tooltip=None;self.drag=None;self.control_busy=False;self.qa_checks=[];self.panel_opened=0;self.panel_returned=0;self.ui_error=None
        self.root=tk.Tk();self.root.withdraw();self.root.overrideredirect(True);self.root.configure(bg='#ff00ff')
        self.root.attributes('-transparentcolor','#ff00ff');self.root.attributes('-topmost',True);self.root.protocol('WM_DELETE_WINDOW',lambda:None)
        self.canvas=tk.Canvas(self.root,bg='#ff00ff',highlightthickness=0,borderwidth=0);self.canvas.pack(fill='both',expand=True)
        self.canvas.bind('<Enter>',self.hover_enter);self.canvas.bind('<Leave>',self.hover_leave);self.canvas.bind('<ButtonPress-1>',self.press);self.canvas.bind('<B1-Motion>',self.move);self.canvas.bind('<ButtonRelease-1>',self.release);self.canvas.bind('<ButtonRelease-3>',lambda _e:self.events.put('open'))
        self.root.update_idletasks();self.hwnd=U.GetAncestor(self.root.winfo_id(),2) or self.root.winfo_id()
        flags=GetLong(self.hwnd,-20);SetLong(self.hwnd,-20,(flags|0x80|0x08000000)&~0x40000)
        U.SetWindowPos(self.hwnd,W.HWND(-1),0,0,0,0,0x1|0x2|0x10|0x20)
        self.dpi=U.GetDpiForWindow(self.hwnd) or 96;self.size=max(48,round(104*self.dpi/96))
        saved={}
        try:saved=json.loads((self.stage/'companion-position.json').read_text())
        except (OSError,ValueError):pass
        rect=workarea(saved.get('x',0),saved.get('y',0));self.x,self.y=initial_position(saved,self.size,rect)
        self.place(self.x,self.y)
        icon=self.stage/'companion-infografico-r2.ico'
        if not icon.exists():
            make_art(64,'processing').save(icon,format='ICO',sizes=[(16,16),(32,32),(48,48),(64,64)])
        self.tray=Tray(icon,self.events)
        if not self.tray.start():
            self.root.destroy();self.lock_file.close();raise RuntimeError('BIM tray unavailable: '+str(self.tray.error))
        self.poll_status();self.show_bubble()
        self.root.after(200,self.event_tick);self.root.after(240,self.animate);self.root.after(2500,self.status_tick)
    def image(self):
        k=(self.size,self.metrics,self.frame if self.metrics.animated else 0)
        if k not in self.images:
            self.images[k]=ImageTk.PhotoImage(make_art(*k),master=self.root)
        self.images.move_to_end(k)
        self.canvas.delete('all');self.canvas.create_image(0,0,image=self.images[k],anchor='nw')
        while len(self.images)>18:self.images.popitem(last=False)
    def hover_enter(self,e=None):
        self.hover_leave()
        self.hover_job=self.root.after(650,self.show_tooltip)
    def hover_leave(self,e=None):
        if self.hover_job is not None:
            try:self.root.after_cancel(self.hover_job)
            except tk.TclError:pass
            self.hover_job=None
        if self.tooltip is not None:
            self.tooltip.destroy();self.tooltip=None
    def show_tooltip(self):
        self.hover_job=None
        if self.panel is not None or not self.root.winfo_ismapped():return
        w=tk.Toplevel(self.root);self.tooltip=w;w.withdraw();w.overrideredirect(True);w.attributes('-topmost',True)
        label=tk.Label(w,text=format_hover(self.metrics),font=('Segoe UI',10),bg='#132339',fg='#d9f2ff',justify='left',wraplength=310,padx=12,pady=8)
        label.pack();w.update_idletasks()
        ww=w.winfo_reqwidth();hh=w.winfo_reqheight()
        l,t,r,b=workarea(self.x,self.y)
        x=self.x-ww-8 if self.x-ww-8>=l else min(self.x+self.size+8,r-ww)
        y=max(t,min(self.y,b-hh));w.geometry(f'{ww}x{hh}');w.update_idletasks()
        hwnd=U.GetAncestor(w.winfo_id(),2) or w.winfo_id()
        flags=GetLong(hwnd,-20);SetLong(hwnd,-20,(flags|0x80|0x08000000)&~0x40000)
        w.deiconify();U.SetWindowPos(hwnd,W.HWND(-1),max(l,x),y,ww,hh,0x10|0x40)
        U.ShowWindow(hwnd,4)
    def save_position(self):atomic(self.stage/'companion-position.json',{'x':int(self.x),'y':int(self.y)})
    def place(self,x,y):
        self.x,self.y=clamp_position(x,y,self.size,workarea(x+self.size//2,y+self.size//2))
        self.root.geometry(f'{self.size}x{self.size}')
        self.root.update_idletasks()
        U.SetWindowPos(self.hwnd,W.HWND(-1),self.x,self.y,self.size,self.size,0x10)
    def show_bubble(self):
        self.root.deiconify();self.root.update_idletasks();U.ShowWindow(self.hwnd,4);U.SetWindowPos(self.hwnd,W.HWND(-1),self.x,self.y,self.size,self.size,0x10)
        self.image();self.write_report()
    def press(self,e):self.hover_leave();self.drag=(e.x_root,e.y_root,self.x,self.y,False)
    def move(self,e):
        if not self.drag:return
        sx,sy,x,y,dragged=self.drag;dx=e.x_root-sx;dy=e.y_root-sy
        if dragged or should_drag(dx,dy,self.dpi):
            self.drag=(sx,sy,x,y,True);self.place(x+dx,y+dy)
    def release(self,e):
        if not self.drag:return
        sx,sy,x,y,dragged=self.drag;self.drag=None
        if dragged:self.save_position();self.write_report()
        else:self.events.put('chat')
    def poll_status(self):
        s=read_state(self.stage);s=s if isinstance(s,dict) else {};metrics=apply_proactivity(snapshot(s),s,self.stage);state=metrics.state
        try:
            _,tip=classify_status(s);tip=tip.replace("MOTRIZ: completed","M: rodada concluída; objetivo "+metrics.motriz_goal).replace("BIM: etapas concluídas","BIM: aguardando validação") + " • D: "+metrics.duplicates
        except (TypeError,AttributeError,ValueError):tip="BIM: status inválido"
        changed=metrics!=self.metrics;self.metrics=metrics
        if (state,tip)!=(self.state,self.tip):
            self.state,self.tip=state,tip;self.frame=0;self.tray.update(tip,not s.get('enabled',True))
            self.image()
        elif changed:self.image()
        dpi=U.GetDpiForWindow(self.hwnd) or 96
        if dpi!=self.dpi:
            self.dpi=dpi;self.size=max(48,round(104*dpi/96));self.images.clear();self.place(self.x,self.y);self.image()
        self.write_report()
    def status_tick(self):
        if self.exit_requested:return
        self.poll_status();self.root.after(2500,self.status_tick)
    def animate(self):
        if self.exit_requested:return
        if self.metrics.animated and self.root.winfo_ismapped():self.frame=(self.frame+1)%12;self.image()
        self.root.after(240,self.animate)
    def verified_url(self):
        if self.qa:return locate(self.stage/'status.json',self.python,match=lambda pid,exe:psutil.pid_exists(pid))
        return locate(self.stage/'status.json',self.python)
    def open_panel(self):
        self.hover_leave()
        if self.exit_requested:return
        if self.panel is not None:
            # User clicked Open from tray: foreground only this panel PID.
            cb=ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
            @cb
            def find(hwnd,unused):
                pid=W.DWORD();U.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                if pid.value==self.panel.pid and U.IsWindowVisible(hwnd):
                    U.SetForegroundWindow(hwnd);return False
                return True
            U.EnumWindows(find,0);return
        try:
            self.verified_url();token=uuid.uuid4().hex
            args=[str(self.python),'-B',str(self.app/'supervisor_panel.py'),'--stage',str(self.stage),'--token',token]
            if self.qa:args+=['--qa','--qa-minimize']
            self.panel=subprocess.Popen(args,cwd=str(self.app),shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.panel_token=token;self.panel_opened+=1;self.root.withdraw();self.write_report()
        except Exception as e:
            self.ui_error=str(e);self.tray.update('BIM: '+str(e)[:105]);self.write_report()
            if not self.qa:messagebox.showwarning('BIM V3',str(e),parent=self.root)
    def ask_panel_close(self):
        if self.panel is not None and self.panel_token:
            (self.stage/('companion-panel-close-'+self.panel_token+'.flag')).write_text('close',encoding='ascii')
    def panel_tick(self):
        if self.panel is None:return
        result=self.panel.poll()
        if result is None:return
        self.panel=None;self.panel_returned+=1
        if self.panel_token:
            flag=self.stage/('companion-panel-close-'+self.panel_token+'.flag')
            try:flag.unlink(missing_ok=True)
            except OSError:pass
        self.panel_token=None
        if result!=0:self.ui_error='Painel nativo terminou com código '+str(result)
        if not self.exit_requested:self.show_bubble()
    def request_control(self,action):
        if self.control_busy:return
        if self.qa:
            self.events.put(('control_result',action,True,'QA: controle simulado, nenhuma chamada física.'));return
        self.control_busy=True
        def run():
            try:
                url=self.verified_url();req=urllib.request.Request(url+'/api/motriz-supervisor/control',method='POST',data=json.dumps({'action':action,'confirmed':True}).encode(),headers={'Origin':url,'X-BIM-UI':'1','Content-Type':'application/json'})
                o=urllib.request.build_opener(urllib.request.ProxyHandler({}))
                with o.open(req,timeout=4) as r:d=json.loads(r.read(262145))
                if d.get('schema')!='bim-motriz-supervisor/1':raise RuntimeError('Controle não confirmado.')
                self.events.put(('control_result',action,True,'Controle confirmado'))
            except Exception as e:self.events.put(('control_result',action,False,str(e)))
        threading.Thread(target=run,daemon=True).start()
    def explicit_exit(self):
        if self.qa:self.request_control('stop');return
        if messagebox.askyesno('Sair do BIM','Encerrar o BIM e a sua supervisão? Mineração E e MOTRIZ em execução NÃO serão mortos; continuarão sem supervisão. O logon futuro respeitará a pausa registrada.',parent=self.root):self.request_control('stop')
    def event_tick(self):
        self.panel_tick()
        if self.qa and (self.stage/'qa-request-exit.flag').is_file():self.exit_requested=True;self.ask_panel_close()
        try:
            while True:
                ev=self.events.get_nowait()
                if ev=='open':self.open_panel()
                elif ev=='chat':
                    if self.qa:self.qa_checks.append('chat launcher event simulated')
                    else:
                        try:
                            self.hover_leave()
                            if self.chat_process is not None and self.chat_process.poll() is None:
                                cb=ctypes.WINFUNCTYPE(W.BOOL,W.HWND,W.LPARAM)
                                @cb
                                def find_chat(hwnd,unused):
                                    pid=W.DWORD();U.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                                    if pid.value==self.chat_process.pid and U.IsWindowVisible(hwnd):
                                        U.ShowWindow(hwnd,9);U.SetForegroundWindow(hwnd);return False
                                    return True
                                U.EnumWindows(find_chat,0)
                            else:self.chat_process=open_chat(self.stage)
                        except (OSError,PermissionError,ValueError) as e:
                            self.ui_error='Chat CCS: '+str(e);self.tray.update(self.ui_error[:127])
                elif ev=='bubble':
                    if self.panel:self.ask_panel_close()
                    else:self.show_bubble()
                elif ev=='toggle':
                    s=read_state(self.stage);action='pause' if s.get('enabled') else 'resume'
                    if self.qa or messagebox.askyesno('BIM V3',('Pausar' if action=='pause' else 'Retomar')+' supervisão? Não interrompe trabalhos externos.',parent=self.root):self.request_control(action)
                elif ev=='exit':self.explicit_exit()
                elif isinstance(ev,tuple) and ev[0]=='control_result':
                    _,action,ok,msg=ev;self.control_busy=False
                    if action=='stop' and ok:self.exit_requested=True;self.ask_panel_close()
                    elif not ok:
                        self.ui_error=msg
                        if not self.qa:messagebox.showwarning('BIM V3','Operação não confirmada: '+msg,parent=self.root)
                    else:self.poll_status()
        except queue.Empty:pass
        if self.exit_requested:
            if self.panel is None:self.root.quit();return
            if not hasattr(self,'exit_at'):self.exit_at=time.monotonic()
            if time.monotonic()-self.exit_at>10:
                # Never force-kill a panel; its own close watcher may complete later.
                self.root.quit();return
        self.root.after(200,self.event_tick)
    def write_report(self):
        try:
            sid=W.DWORD();ctypes.windll.kernel32.ProcessIdToSessionId(os.getpid(),ctypes.byref(sid));active=ctypes.windll.kernel32.WTSGetActiveConsoleSessionId()
            data={'session_id':sid.value,'active_console_session_id':active,'schema':'bim-companion/1','pid':os.getpid(),'window_handle':int(self.hwnd),'mapped':bool(self.root.winfo_ismapped()),'window_visible':bool(U.IsWindowVisible(self.hwnd)),'tray_added':bool(self.tray.added),'state':self.state,'tip':self.tip,'x':self.x,'y':self.y,'size':self.size,'dpi':self.dpi,'panel_pid':self.panel.pid if self.panel else None,'panel_opened':self.panel_opened,'panel_returned':self.panel_returned,'updated':time.time(),'qa':self.qa,'error':self.ui_error,'visual':'infografico-r2','metrics':self.metrics.__dict__,'job_registry':[j.__dict__ for j in self.metrics.rings]}
            atomic(self.stage/'companion-status.json',data)
        except (OSError,tk.TclError):pass
    def qa_sequence(self):
        from PIL import ImageGrab
        try:
            assert self.root.winfo_ismapped() and U.IsWindowVisible(self.hwnd) and self.tray.added
            self.qa_checks.append('native bubble mapped and tray added')
            self.root.update_idletasks();x=self.root.winfo_rootx();y=self.root.winfo_rooty()
            img=ImageGrab.grab(bbox=(x,y,x+self.size,y+self.size),all_screens=True).convert('RGBA')
            mask=Image.new('L',img.size,0);ImageDraw.Draw(mask).ellipse((1,1,img.width-2,img.height-2),fill=255);img.putalpha(mask);img.save(self.stage/'QA-BUBBLE-NATIVE.png')
            orig=(self.x,self.y);self.place(self.x-35,self.y-25);self.save_position();assert json.loads((self.stage/'companion-position.json').read_text())['x']==self.x
            self.place(*orig);self.qa_checks.append('native geometry move/position persisted (simulated drag)')
            self.open_panel();assert self.panel is not None and not self.root.winfo_ismapped();self.qa_checks.append('native panel spawned, bubble hidden')
            self.qa_deadline=time.monotonic()+35;self.root.after(250,self.qa_wait)
        except Exception as e:self.ui_error=repr(e);self.exit_requested=True
    def qa_wait(self):
        self.panel_tick()
        if self.panel is None:
            if self.panel_returned==1 and self.root.winfo_ismapped() and self.ui_error is None:
                self.qa_checks.append('panel minimize returned to mapped native bubble')
                self.events.put('exit');self.qa_checks.append('tray exit simulated only; no live supervisor control')
            else:self.ui_error=self.ui_error or 'Panel did not return correctly';self.exit_requested=True
            return
        if time.monotonic()>self.qa_deadline:self.ui_error='Panel QA timeout';self.ask_panel_close();self.exit_requested=True;return
        self.root.after(250,self.qa_wait)
    def run(self):
        if self.qa:self.root.after(3800,self.qa_sequence)
        try:self.root.mainloop()
        finally:
            if self.qa:atomic(self.stage/'QA-COMPANION.json',{'checks':self.qa_checks,'passed':len(self.qa_checks),'error':self.ui_error,'panel_returned':self.panel_returned,'native_tray':self.tray.added,'simulated_exit':True,'live_supervisor_control':False})
            self.tray.close()
            try:self.root.destroy()
            except tk.TclError:pass
            self.lock_file.seek(0)
            import msvcrt
            try:msvcrt.locking(self.lock_file.fileno(),msvcrt.LK_UNLCK,1)
            except OSError:pass
            self.lock_file.close()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--qa-stage');a=ap.parse_args()
    stage=pathlib.Path(a.qa_stage) if a.qa_stage else pathlib.Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1'
    Companion(stage,qa=bool(a.qa_stage)).run()
if __name__=='__main__':main()
