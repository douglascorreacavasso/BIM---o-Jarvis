"""Windows QA: actual Tk HWND/tray and native WebView panel, fake supervisor only."""
import pathlib,sys,os,argparse,json,time,subprocess,hashlib,psutil
from server import App
from supervisor_entry import NoInference,measure
SCHEMA='bim-motriz-supervisor/1'
def write(p,d):tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(d),encoding='utf8');os.replace(tmp,p)
class Fake:
    def __init__(self,stage):
        self.stage=stage;self.calls=[]
        self.s={'schema':SCHEMA,'scope':['lote50-e','motriz-auditado'],'enabled':True,'state':'running','pid':os.getpid(),'ui_url':None,'updated':time.time(),'mining':{'phase':'running','pid':111,'worker_state':'inventory_in_progress','detail':'QA mock','directory_progress':[['complete',30],['pending',2]],'file_status':[['extracted',10,1000]]},'motriz':{'phase':'completed','pid':222,'verified_state':'completed','queue_total':105,'completed_count':2,'queue_counts':{'descoberto':100,'publicado':5}},'resources':{'cpu_pct':15,'ram_gib':16,'e_free_gib':100},'notices':[]}
    def public(self):return self.s
    def persist(self):write(self.stage/'status.json',self.s)
    def control(self,d):self.calls.append(d);raise RuntimeError('QA control should be simulated by companion only.')
    def close(self):pass
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',required=True);a=ap.parse_args()
    stage=pathlib.Path(a.stage).resolve()
    if stage.exists() or not stage.name.startswith('QA-BIM-COMPANION-'):raise SystemExit('Create new explicit QA stage only')
    stage.mkdir(parents=True);(stage/'companion-qa.marker').write_text('mock only',encoding='utf8')
    app=App(stage,inference=False,broker=NoInference(),measure=measure);fake=Fake(stage);app.motriz_supervisor=fake
    url=app.web();fake.s['ui_url']=url;fake.persist()
    py=pathlib.Path(sys.executable).with_name('pythonw.exe');py=py if py.is_file() else pathlib.Path(sys.executable)
    child=subprocess.Popen([str(py),'-B',str(pathlib.Path(__file__).resolve().parent/'supervisor_companion.py'),'--qa-stage',str(stage)],cwd=str(pathlib.Path(__file__).resolve().parent),shell=False,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    report=None;sample=None;latency=None
    try:
        deadline=time.monotonic()+20
        while time.monotonic()<deadline and child.poll() is None:
            p=stage/'companion-status.json'
            if p.exists():
                d=json.loads(p.read_text(encoding='utf8'))
                if d['window_visible'] and d['tray_added'] and not d['panel_pid']:report=d;break
            time.sleep(.15)
        if not report:raise RuntimeError('Native bubble not confirmed')
        proc=psutil.Process(child.pid);a0=proc.cpu_times();start=time.monotonic();rss0=proc.memory_info().rss
        time.sleep(.8);a1=proc.cpu_times();dt=time.monotonic()-start
        sample={'rss_mib':round(rss0/2**20,2),'cpu_pct_one_core':round(100*((a1.user+a1.system)-(a0.user+a0.system))/dt,3)}
        fake.s['motriz']['phase']='waiting_resources';fake.s['updated']=time.time();changed=time.monotonic();fake.persist()
        deadline=changed+4
        while time.monotonic()<deadline and child.poll() is None:
            d=json.loads((stage/'companion-status.json').read_text(encoding='utf8'))
            if 'waiting_resources' in d['tip']:latency=round(time.monotonic()-changed,3);break
            time.sleep(.15)
        while child.poll() is None and time.monotonic()<start+60:time.sleep(.25)
        if child.poll() is None:
            (stage/'qa-request-exit.flag').write_text('exit QA only');child.wait(timeout=15)
        proof=json.loads((stage/'QA-COMPANION.json').read_text(encoding='utf8'))
        proof.update(resource_sample_before_panel=sample,status_latency_s=latency,session_id=report['session_id'],active_console_session_id=report['active_console_session_id'],fake_api_control_calls=len(fake.calls),bubble_pid=child.pid,screenshot_sha256=hashlib.sha256((stage/'QA-BUBBLE-NATIVE.png').read_bytes()).hexdigest())
        assert proof['passed']==5 and not proof['error'],proof
        assert latency is not None and latency<=4 and len(fake.calls)==0,proof
        write(stage/'PROVA-QA-NATIVE.json',proof);print(json.dumps(proof))
    finally:
        if child.poll() is None:
            (stage/'qa-request-exit.flag').write_text('exit QA only')
            try:child.wait(timeout=15)
            except subprocess.TimeoutExpired:pass
        app.close()
if __name__=='__main__':main()
