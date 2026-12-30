"""BIM V3 native restricted supervision entrypoint. Local user startup, no LLM/model/provider use."""
import argparse,pathlib,os,sys,time,webbrowser,json,hashlib
from server import App
from supervisor_motriz import Supervisor,FileLock,SCHEMA,hashfile,read_json,atomic
from runtime import Refused
class NoInference:
    def inventory(self):return []
    def chat(self,*a,**k):raise Refused('Inference disabled in MOTRIZ-only supervisor')
def measure():
    import psutil
    return {'ts':time.time(),'ram_available_mb':psutil.virtual_memory().available//(1024*1024),'vram_free_mb':None,'source':'psutil, no GPU/model'}
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--stage',required=True);ap.add_argument('--recipe',required=True);ap.add_argument('--recipe-sha256',required=True);ap.add_argument('--open-ui',action='store_true');a=ap.parse_args()
    stage=pathlib.Path(a.stage).resolve();recipe=pathlib.Path(a.recipe).resolve()
    expected=(pathlib.Path(os.environ['LOCALAPPDATA'])/'BIM'/'supervisao-motriz-v1').resolve()
    if stage!=expected or recipe!=stage/'recipe.json':raise SystemExit('Restricted stage/recipe path refused')
    if not recipe.is_file() or hashfile(recipe)!=a.recipe_sha256:raise SystemExit('Pinned recipe SHA mismatch')
    d=read_json(recipe)
    marker=stage/'supervision-stage.json'
    if marker.exists():
        if read_json(marker)!={'schema':SCHEMA,'recipe_sha256':a.recipe_sha256}:raise SystemExit('Stage marker mismatch; preserve existing databases')
    else:
        files={x.name for x in stage.iterdir()}
        if files-{'recipe.json'}:raise SystemExit('Existing unmarked stage; no database migration')
        atomic(marker,{'schema':SCHEMA,'recipe_sha256':a.recipe_sha256})
    outer=FileLock(stage/'bim-supervisor-entry.lock')
    if not outer.acquire():raise SystemExit('Restricted BIM supervisor already running; use its local status')
    app=None
    try:
        app=App(stage,inference=False,broker=NoInference(),measure=measure)
        sup=Supervisor(app.s,d)
        app.motriz_supervisor=sup
        url=app.web();sup.set_ui_url(url);sup.start()
        if a.open_ui:webbrowser.open(url)
        while not sup.stop_event.wait(1):pass
        time.sleep(.5)
    finally:
        if app is not None:app.close()
        outer.close()
if __name__=='__main__':main()
