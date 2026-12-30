"""Wrap the existing pinned D29 Windows/POSIX synthetic harness, without editing it.
The trusted harness still provisions/authorizes its read-only fixture itself.
Use explicit --allow-lab; no real supervisor, no actual Ollama.
"""
import argparse, hashlib, json, sys, types, tempfile
from pathlib import Path
from bim_ccs_conversation import Conversation, CCSMotor

def main(args):
    source=args.d29_dir/'test_bim_impeto_d29.py'
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=args.d29_test_sha:raise ValueError('D29 harness pin mismatch')
    text=raw.decode('utf-8')
    before='send = lambda txt: conversation.route({"text":txt})'
    after='wrapper = Conversation(ccs, manager=conversation)\n            send = wrapper.turn'
    if text.count(before)!=1:raise ValueError('D29 harness entry mismatch')
    ccs=CCSMotor(args.node,args.motor,args.node_sha,args.motor_sha)
    # CCS native lexical pre-flight in same process. D29 grammar remains authority.
    assert Conversation(ccs).turn('Olá')['source']=='CCS.motor.js'
    env={'__name__':'bim_ccs_d29_lab','__file__':str(source),'Conversation':Conversation,'ccs':ccs}
    exec(compile(text.replace(before,after),str(source),'exec'),env)
    peer=args.d29_dir
    data=env['main'](types.SimpleNamespace(adapter_dir=peer,peer_root=peer,host_dir=peer/'host-exact',cain_dir=peer/'cain-exact',model_double=True,model=None))
    data['ccs_adapter']=True;data['ccs_lexicon_test']='native';data['explicitly_isolated']=True
    return data

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--allow-lab',action='store_true')
    for x in ['d29-dir','node','motor']:p.add_argument('--'+x,type=Path,required=True)
    for x in ['d29-test-sha','node-sha','motor-sha']:p.add_argument('--'+x,required=True)
    a=p.parse_args()
    if not a.allow_lab:p.error('explicit isolated lab required')
    print(json.dumps(main(a),indent=2,ensure_ascii=True))
