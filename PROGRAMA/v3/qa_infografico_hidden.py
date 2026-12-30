"""Headless art and withdrawn native-Tk rendering proof; no live supervisor calls."""
import time,json,hashlib,sys
from pathlib import Path
from collections import OrderedDict
import tkinter as tk
from PIL import Image,ImageDraw,ImageFont
from supervisor_companion import Companion
from companion_metrics import snapshot,Snapshot,format_hover
from companion_art import make_art
from test_companion_infografico import TestInfografico
def main():
 stage=Path(__file__).parent
 f=TestInfografico();f.setUp()
 s=f.s;m=snapshot(s,100)
 # Synthetic counters only, not a live claim.
 states=[]
 states.append(('E ativo / M em espera',m))
 s['mining']['phase']='waiting_resources'
 states.append(('E e M em espera',snapshot(s,100)))
 s['mining']['phase']='completed'
 states.append(('E concluído / M em espera',snapshot(s,100)))
 s['mining']['phase']='running';s['motriz']['phase']='held'
 states.append(('E ativo / M erro',snapshot(s,100)))
 states.append(('Sem telemetria',Snapshot('error')))
 sheet=Image.new('RGB',(1190,310),(8,14,24));d=ImageDraw.Draw(sheet)
 try:font=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',21);head=ImageFont.truetype(r'C:\Windows\Fonts\segoeuib.ttf',28);sub=ImageFont.truetype(r'C:\Windows\Fonts\segoeui.ttf',16)
 except Exception:font=head=sub=ImageFont.load_default()
 d.text((25,12),'BIM  /  INFOGRÁFICO OPERACIONAL',font=head,fill=(231,248,255))
 d.text((25,52),'E mineração • M objetivo MOTRIZ • D duplicatas aguardando fonte • dados sintéticos',font=sub,fill=(143,174,207))
 for i,(label,v) in enumerate(states):
  art=make_art(144,v,2);x=40+i*235
  sheet.paste(art,(x,92),art)
  d.text((x+72,251),label,font=sub,fill=(219,237,252),anchor='mt')
 sheet.save(stage/'BIM-infografico-previa-r1.png')
 # Native code is imported and the actual image() entrypoint invoked in an invisible Tk root.
 root=tk.Tk();root.withdraw()
 try:
  c=Companion.__new__(Companion);c.root=root;c.canvas=tk.Canvas(root,highlightthickness=0);c.images=OrderedDict();c.size=104;c.metrics=m;c.state='processing'
  start=time.perf_counter()
  for frame in range(12):c.frame=frame;c.image()
  render_ms=(time.perf_counter()-start)*1000/12
  photo=list(c.images.values())[-1]
  assert root.tk.getboolean(root.tk.call(str(photo),'transparency','get',0,0))
  assert not root.tk.getboolean(root.tk.call(str(photo),'transparency','get',c.size//2,c.size//2))
  for frame in range(12):c.frame=frame;c.image()
  assert len(c.images)==12 and len(c.canvas.find_all())==1
  for idx in range(25):
   c.metrics=Snapshot('processing',idx,25,0,5,4.0,'completed','running',motriz_goal='waiting_cycle_review');c.frame=idx%12;c.image()
  assert len(c.images)==18 and len(c.canvas.find_all())==1
  assert not root.winfo_ismapped()
  result={'native_tk_image_entry':True,'native_transparency_corner_center':True,'root_hidden':True,'frames_rendered':37,'cache_limit':18,'cold_render_ms_per_frame':round(render_ms,2),'preview_sha256':hashlib.sha256((stage/'BIM-infografico-previa-r1.png').read_bytes()).hexdigest(),'live_control_calls':0,'full_visible_qa':False,'notes':'Full tray/WebView QA not run because active user panel must not be interrupted.'}
  (stage/'PROVA-INFOGRAFICO-R1.json').write_text(json.dumps(result,indent=2),encoding='utf8');print(json.dumps(result))
 finally:root.destroy()
if __name__=='__main__':main()
