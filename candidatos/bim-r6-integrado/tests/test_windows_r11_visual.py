"""Actual Win32 Tk R11 visual projection with synthetic data ONLY.
No R11 private consumer, actual profile, root/ID, grant or physical microphone."""
import os,sys,tempfile,time,json
from pathlib import Path
from unittest.mock import patch
import tkinter as tk
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tests'),str(ROOT/'ccs-chat-r4')]
from test_bim_workspace_r6 import native_registration_fixture
from test_integrated_entry import synthetic_stage
from test_windows_tk import spin,geometry,select_project,capture,put,wait_result
from test_visual_r11_public import fixture,task,row
from bim_ccs_chat_host import ActivitySource,History
from bim_ccs_workspace import ROOT_PROJECT,TranscriptStore
from bim_ccs_three_pane import ThreePaneWindow
from bim_ccs_threads import MANAGER
import bim_ccs_chat_native as native
checks=[]
def ck(n,c):
 assert c,n;checks.append(n)
def run():
 assert os.name=='nt'
 out=Path(os.environ['BIM_CI_ARTIFACTS']);out.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='bim-r11-visual-fixture-') as t:
  t=Path(t).resolve();n=t/'native';n.mkdir();chat,adapter,_,_=native_registration_fixture(n)
  local=t/'local';stage=local/'BIM'/'supervisao-motriz-v1';synthetic_stage(stage)
  history=local/'BIM'/'ccs-chat-r2'/'history.json';history.parent.mkdir(parents=True)
  source=ActivitySource(stage,motriz_root=t/'fixture-no-motriz');chat.source=source;chat.task_provider=source;chat.memory=History(history)
  store=TranscriptStore(history.with_name('workspace-fixture.sqlite3'))
  rows=fixture()
  with patch('bim_ccs_chat_host.diagnose_motriz',return_value={}),patch.dict(os.environ,{'LOCALAPPDATA':str(local),'APPDATA':str(t/'roaming')}):
   root=tk.Tk();ck('actual win32 Tk',root.tk.call('tk','windowingsystem')=='win32')
   w=ThreePaneWindow(root,chat,qa=False,format_reply=native.format_reply,dictation=lambda:('fixture voice only',None),project_provider=lambda:[],managed_project_provider=lambda:rows,transcript_store=store)
   try:
    spin(root);geometry(w)
    ck('supervisor plus three native synthetic projects',sum(p.origin=='rip-native' for p in w.project_records.values())==3 and ROOT_PROJECT in w.project_records)
    ck('four supervisor rings preserved',len(w.current)==4)
    p=next(v for v in w.project_records.values() if len(v.tasks)==2 and v.origin=='rip-native')
    select_project(w,p.id);ck('two independent native ring requests',len(w.current)==2)
    w.rings.selection_clear(0,'end');w.rings.selection_set(w.ring_ids.index('request-robo-a'));w.choose_ring();spin(root)
    detail=w.ring_info.get('1.0','end')
    ck('actual task action and evidence separately visible','Ação nativa registrada:' in detail and 'Pendência:' in detail and 'native-rec-request-robo-a' in detail and 'Última tentativa nativa:' in detail and 'Próximo passo do pedido:' in detail)
    ck('uncertainty and no replay visible','não repetir' in detail and 'Execução e conclusão não comprovadas' in detail)
    put(w.task_entry,'status');w.task_button.invoke();wait_result(w,(p.id,'request-robo-a'))
    ck('scoped request response visible','Última tentativa nativa' in w.task_log.get('1.0','end'))
    put(w.entry,'status');w.button.invoke();wait_result(w,(p.id,MANAGER))
    ck('manager includes both native requests','request-robo-a' in w.log.get('1.0','end') and 'request-robo-b' in w.log.get('1.0','end'))
    w.history_btn.invoke();ck('opt-in history per project',store.info(p.id)['enabled'])
    # Screenshot at a supported size, before refreshing away the fixture.
    root.geometry(f'{min(1280,root.winfo_screenwidth()-24)}x{min(760,root.winfo_screenheight()-76)}+8+8');spin(root);geometry(w)
    w.log.see('1.0');w.task_log.see('1.0');w.ring_info.see('1.0');spin(root)
    ck('window fully inside actual display',root.winfo_rootx()+root.winfo_width()<=root.winfo_screenwidth() and root.winfo_rooty()+root.winfo_height()<=root.winfo_screenheight())
    shot,reason=capture(root,out/'BIM-R11-WINDOWS-NATIVE-FIXTURE.png');ck('actual screenshot captured',shot)
    select_project(w,rows[0]['nativeProjectId']);ck('other project conversation isolated','request-robo-a' not in w.task_log.get('1.0','end'))
    row0=rows.pop(0);w.refresh_catalog();spin(root);ck('stale project remains historical not dispatchable',row0['nativeProjectId'] not in w.catalog.current and row0['nativeProjectId'] in w.project_records)
    ck('stale send disabled',w.task_button.cget('state')=='disabled')
    ck('no physical dictation used',w.mic_scope is None and w.dictation.__name__=='<lambda>')
    w.close()
   finally:
    try:
     if root.winfo_exists():root.destroy()
    except tk.TclError:pass
 report={'schema':'bim-r11-visual-windows-fixture/1','passed':checks,'checks':len(checks),'actual_win32':True,'synthetic_native_projects':3,'synthetic_requests':4,'screenshot':shot,'screenshot_status':reason,'private_consumer_in_ci':False,'production_writes':0,'actual_microphone':False,'actual_worker_started':False}
 (out/'QA-WINDOWS-R11.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':run()
