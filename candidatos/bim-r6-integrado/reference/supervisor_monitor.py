"""Open the current BIM MOTRIZ monitor only; never start a worker or task."""
import argparse,json,os,pathlib,urllib.request,webbrowser,re
import psutil
from urllib.parse import urlparse
def locate(status_path,expected_exe,*,match=None,opener=None):
    data=json.loads(pathlib.Path(status_path).read_text(encoding='utf8'))
    if data.get('schema')!='bim-motriz-supervisor/1' or type(data.get('pid'))!=int:raise RuntimeError('Status BIM inválido.')
    pid=data['pid'];url=data.get('ui_url')
    if not isinstance(url,str) or not re.fullmatch(r'http://127\.0\.0\.1:\d{4,5}',url):raise RuntimeError('URL local BIM inválida.')
    if not 1024<=urlparse(url).port<=65535:raise RuntimeError('Porta inválida.')
    if match is None:
        def match(pid,exe):
            try:return pathlib.Path(psutil.Process(pid).exe()).resolve()==pathlib.Path(exe).resolve()
            except (psutil.Error,OSError):return False
    if not match(pid,expected_exe):raise RuntimeError('Supervisor está parado; inicie a tarefa autorizada no Agendador se desejar.')
    opener=opener or urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(url+'/api/motriz-supervisor/status',timeout=2) as r:
        reply=json.loads(r.read(262145))
    if reply.get('schema')!='bim-motriz-supervisor/1' or reply.get('pid')!=pid or reply.get('ui_url')!=url:raise RuntimeError('Endpoint BIM não confirmou identidade.')
    return url
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');a=ap.parse_args()
    base=pathlib.Path(os.environ['LOCALAPPDATA'])
    try:
        url=locate(base/'BIM'/'supervisao-motriz-v1'/'status.json',base/'Programs'/'BIM'/'python'/'pythonw.exe')
        if a.check:print(url)
        else:webbrowser.open(url)
    except Exception as e:
        if a.check:raise
        import ctypes
        ctypes.windll.user32.MessageBoxW(None,str(e),'BIM V3 — Supervisor MOTRIZ',0x10)
if __name__=='__main__':main()

