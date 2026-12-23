"""Synthetic L4-29 receipt protocol using the pinned BIM run_flow API; not the desktop queue.
No file or network operations. Only a deterministic artificial model is accepted.
"""
import hashlib
import json
import copy
import threading
import re
from server import run_flow

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()

def valid_id(x):
    return isinstance(x,str) and re.fullmatch(r'fixture-[a-z0-9-]{1,48}',x) is not None

def task_ok(t):
    return (isinstance(t,dict) and set(t)=={'id','prompt','model','deps'}
            and valid_id(t['id']) and t['prompt']=='fixture:'+t['id']
            and t['model']=='fixture-model' and isinstance(t['deps'],dict)
            and len(t['deps'])<=16 and all(valid_id(k) and k!=t['id'] and isinstance(v,str)
             and re.fullmatch('[0-9a-f]{64}',v) for k,v in t['deps'].items()))

def valid_events(events, t):
    return (isinstance(events,list) and all(isinstance(e,dict) for e in events) and [e.get('stage') for e in events]==['pedido','plano','execucao','resposta']
            and all(e.get('model')==t['model'] for e in events)
            and events[-1].get('message')=='answer:'+t['prompt'])

class Fixture:
    """Artificial request only. No real Ollama calls; no user-defined function evaluated."""
    def __init__(self,fail=None,entered=None,release=None):
        self.calls=[]; self.fail=fail; self.entered=entered; self.release=release
    def request(self,path,payload=None,timeout=180):
        self.calls.append(path)
        if path=='/api/tags':
            if self.fail=='before': raise OSError('fixture tags unavailable')
            return {'models':[{'name':'fixture-model'}]}
        if path!='/api/chat': raise ValueError('unexpected path')
        if self.entered: self.entered.set()
        if self.release and not self.release.wait(5): raise OSError('fixture timeout')
        if self.fail=='query': raise OSError('fixture uncertain response')
        prompt=payload['messages'][0]['content']
        return {'message':{'content':'answer:'+prompt}}

class Ledger:
    def __init__(self):
        self._entries={}; self._lock=threading.Lock()
    def snapshot(self):
        with self._lock:
            data=copy.deepcopy(self._entries)
        return {'data':data,'sha256':digest(data)}
    @classmethod
    def restore(cls,snapshot,expected_sha256):
        # Caller must supply trusted external digest: hash is integrity, not authentication.
        if not isinstance(snapshot,dict) or set(snapshot)!={'data','sha256'} or not isinstance(snapshot['data'],dict) or len(snapshot['data'])>1000:
            raise ValueError('invalid checkpoint')
        if expected_sha256!=snapshot['sha256'] or digest(snapshot['data'])!=expected_sha256:
            raise ValueError('checkpoint hash mismatch')
        data=snapshot['data']
        for k,e in data.items():
            if (not valid_id(k) or not isinstance(e,dict) or not task_ok(e.get('task')) or e['task']['id']!=k
                or e.get('task_sha256')!=digest(e['task']) or e.get('state') not in ('started','failed','complete')):
                raise ValueError('invalid entry')
            if e['state']=='complete':
                rec=e.get('receipt')
                if not isinstance(rec,dict) or rec.get('task_sha256')!=e['task_sha256'] or not valid_events(rec.get('events'),e['task']) or digest(rec)!=e.get('receipt_sha256'):
                    raise ValueError('invalid receipt')
        for e in data.values():
            for dep,expected in e['task']['deps'].items():
                d=data.get(dep)
                if not d or d['state']!='complete' or d.get('receipt_sha256')!=expected:
                    raise ValueError('invalid dependency checkpoint')
        obj=cls();obj._entries=copy.deepcopy(data);return obj
    def run(self,task,fixture,interrupt_after_query=False):
        if not task_ok(task): return {'status':'abstain','reason':'invalid task'}
        if type(fixture) is not Fixture: raise ValueError('synthetic fixture required')
        task=copy.deepcopy(task); key=task['id']; ts=digest(task)
        with self._lock:
            old=self._entries.get(key)
            if old:
                if old['task_sha256']!=ts: return {'status':'abstain','reason':'task hash conflict'}
                if old['state']=='complete':
                    return {'status':'replayed','receipt':copy.deepcopy(old['receipt']),'receipt_sha256':old['receipt_sha256']}
                return {'status':'abstain','reason':old['state']}
            if len(self._entries)>=1000:return {'status':'abstain','reason':'ledger full'}
            for dep,expected in task['deps'].items():
                entry=self._entries.get(dep)
                if not entry or entry['state']!='complete' or entry.get('receipt_sha256')!=expected:
                    return {'status':'abstain','reason':'dependency unavailable or divergent'}
            self._entries[key]={'state':'started','task':task,'task_sha256':ts}
        events=[]
        def emit(stage,message,**extra):
            events.append({'stage':stage,'message':message,**extra})
        run_flow(task['prompt'],task['model'],emit,request=fixture.request)
        if interrupt_after_query:return {'status':'abstain','reason':'simulated lost commit; started retained'}
        with self._lock:
            e=self._entries[key]
            if not valid_events(events,task):
                e['state']='failed';return {'status':'abstain','reason':'flow failed'}
            rec={'task_sha256':ts,'events':events}
            e.update(state='complete',receipt=copy.deepcopy(rec),receipt_sha256=digest(rec))
            return {'status':'completed','receipt':copy.deepcopy(rec),'receipt_sha256':e['receipt_sha256']}
