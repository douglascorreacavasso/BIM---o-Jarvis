"""R18 explicit CPU fallback only after verified idle model inventory."""
import time,uuid,contextlib
from runtime import Refused,sha
def cpu_text(app,prompt):
    broker=app.broker
    # CPU fallback is not a silent GPU offload: only two threads, local model, explicit mode.
    deadline=time.monotonic()+15
    while broker.loaded():
        if time.monotonic()>=deadline:raise Refused('Outro modelo permanece ativo; não interromper')
        time.sleep(0.5)
    if not broker.lock.acquire(False):raise Refused('Slot ocupado')
    try:
        name='gemma3:4b';inv={x['name']:x for x in broker.inventory()}
        if name not in inv or broker.loaded():raise Refused('Modelo local não disponível em slot exclusivo')
        initial=app.measure()
        if initial.get('ram_available_mb',0)<12000:raise Refused('RAM insuficiente para fallback CPU de dois threads')
        payload={'model':name,'prompt':prompt,'stream':False,'keep_alive':'8s','options':{'num_ctx':2048,'num_predict':64,'num_gpu':0,'num_thread':2}}
        r=broker.req('/api/generate',payload)
        resident=broker.loaded()
        if len(resident)!=1 or resident[0].get('name',resident[0].get('model'))!=name or type(resident[0].get('size')) is not int or resident[0]['size']<=0 or resident[0].get('size_vram')!=0:raise Refused('Residência explicitamente CPU não comprovada')
        if app.measure().get('ram_available_mb',0)<6144:raise Refused('Pressão de RAM em fallback CPU')
        if r.get('done') is not True or not isinstance(r.get('response'),str) or not r['response'].strip():raise Refused('Resposta CPU inválida')
        deadline=time.monotonic()+18
        while resident and time.monotonic()<deadline:
            if len(resident)!=1 or resident[0].get('name',resident[0].get('model'))!=name:raise Refused('Sessão concorrente; não interromper')
            time.sleep(0.5);resident=broker.loaded()
        if resident:raise Refused('Modelo não liberado dentro do TTL')
        app.s.audit(uuid.uuid4().hex,'local_text_cpu',{'model':name,'threads':2,'gpu_bytes':0,'released':True,'prompt_sha':sha(prompt)})
        return r['response'].strip()
    finally:broker.lock.release()
