"""Materialize only audited source bytes from four explicit local checkouts. No network and no execution."""
import argparse,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parent
def main():
 p=argparse.ArgumentParser()
 for name in ('rules','recipes','formulas','meta'):p.add_argument('--'+name,required=True,type=pathlib.Path)
 a=p.parse_args();base=ROOT/'vendor'
 if base.exists():raise SystemExit('vendor exists; no overwrite')
 raw=(ROOT/'source-pins.json').read_bytes()
 if hashlib.sha256(raw).hexdigest()!='8a84348fafc11632f1dc5a2dc3b3ed12a70df71228fc7a37e35fe52b390f0c3c':raise SystemExit('pins changed')
 entries=json.loads(raw.decode('utf-8-sig'));files=[]
 for e in entries:
  source=getattr(a,e['group']).resolve();f=(source/e['path']).resolve()
  if not f.is_relative_to(source) or not f.is_file() or f.stat().st_size>100000:raise SystemExit('source missing or invalid')
  data=f.read_bytes();blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  if blob!=e['blob']:raise SystemExit('source bytes differ from pinned Git blob: '+e['path'])
  target=(base/e['relative']).resolve()
  if not target.is_relative_to(base):raise SystemExit('target path invalid')
  files.append((target,data))
 base.mkdir()
 for f,b in files:
  f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
 print('Verified and staged',len(files),'pinned source files. No dependency installed.')
if __name__=='__main__':main()

