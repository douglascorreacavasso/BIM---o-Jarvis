"""Transient native WebView panel; minimize or close returns to BIM bubble."""
import argparse,os,pathlib,re,threading,time,ctypes,sys
from supervisor_monitor import locate
def show_panel(stage,token,qa=False,qa_minimize=False):
    import webview
    stage=pathlib.Path(stage).resolve()
    production=(pathlib.Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1').resolve()
    if not re.fullmatch(r'[a-f0-9]{32}',token):raise RuntimeError('Invalid panel instance token')
    if qa:
        if stage==production or not (stage/'companion-qa.marker').is_file():raise RuntimeError('QA stage required')
        import psutil
        url=locate(stage/'status.json',sys.executable,match=lambda pid,exe:psutil.pid_exists(pid))
    else:
        if stage!=production:raise RuntimeError('Invalid live stage')
        url=locate(stage/'status.json',pathlib.Path(os.environ['LOCALAPPDATA'])/'Programs'/'BIM'/'python'/'pythonw.exe')
    webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER']=False
    webview.settings['ALLOW_DOWNLOADS']=False
    flag=stage/('companion-panel-close-'+token+'.flag')
    stop=threading.Event();closed=threading.Event();closing=threading.Lock()
    window=webview.create_window('BIM V3 — Supervisor MOTRIZ',url,width=560 if qa else 1080,height=420 if qa else 760,min_size=(400,300) if qa else (650,440),resizable=True,on_top=False)
    def destroy():
        with closing:
            if closed.is_set():return
            closed.set()
            try:window.destroy()
            except Exception:pass
    def on_minimized(*a):destroy()
    def on_closed(*a):closed.set();stop.set()
    window.events.minimized+=on_minimized
    window.events.closed+=on_closed
    def watch():
        while not stop.wait(.25):
            if flag.is_file():destroy();return
    def ready():
        threading.Thread(target=watch,daemon=True).start()
        if qa and qa_minimize:
            time.sleep(1.0)
            if not closed.is_set():window.minimize()
    webview.start(ready,gui='edgechromium',debug=False,private_mode=True)
    stop.set()
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',required=True);ap.add_argument('--token',required=True);ap.add_argument('--qa',action='store_true');ap.add_argument('--qa-minimize',action='store_true');a=ap.parse_args()
    if a.qa_minimize and not a.qa:raise SystemExit('QA minimize only')
    show_panel(a.stage,a.token,a.qa,a.qa_minimize)
if __name__=='__main__':main()
