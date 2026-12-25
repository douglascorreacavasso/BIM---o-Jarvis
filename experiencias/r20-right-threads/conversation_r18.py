"""R18 bounded local conversation. Explicit proposals, no external actions."""
import sqlite3,pathlib,json,threading,time,uuid,re,hashlib
from runtime import canonical,sha,Refused
class Conversation:
    def __init__(self,app):
        self.app=app;self.path=app.s.root/'conversation-r18.sqlite';self.lock=threading.Lock()
        with self.db() as d:
            d.executescript("""CREATE TABLE IF NOT EXISTS turns(id INTEGER PRIMARY KEY,request TEXT UNIQUE,task TEXT,mode TEXT,user TEXT,reply TEXT,engine TEXT,reason TEXT,receipt TEXT,stamp REAL);
CREATE TABLE IF NOT EXISTS feedback(task TEXT,revision INTEGER,request TEXT UNIQUE,mode TEXT,note TEXT,proposal TEXT,receipt TEXT,stamp REAL,PRIMARY KEY(task,revision));""")
        with self.db() as d:
            cols={x[1] for x in d.execute('PRAGMA table_info(turns)')}
            if 'thread' not in cols:d.execute('ALTER TABLE turns ADD COLUMN thread TEXT')
            d.execute("CREATE TABLE IF NOT EXISTS chat_threads(id TEXT PRIMARY KEY,kind TEXT NOT NULL,title TEXT NOT NULL,task TEXT,created REAL NOT NULL,updated REAL NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS chat_ui(key TEXT PRIMARY KEY,value TEXT NOT NULL)")
            d.execute("CREATE INDEX IF NOT EXISTS turns_thread_idx ON turns(thread,id)")
            self.sync_threads(d)
    def work_id(self,task):return 'work-'+hashlib.sha256(task.encode('utf8')).hexdigest()[:24]
    def sync_threads(self,d):
        now=time.time()
        d.execute("INSERT OR IGNORE INTO chat_threads VALUES(?,?,?,?,?,?)",('manager-main','manager','BIM - Gerente',None,now,now))
        for t in self.tasks():
            d.execute("INSERT OR IGNORE INTO chat_threads VALUES(?,?,?,?,?,?)",(self.work_id(t['id']),'work',t['title'],t['id'],now,now))
        for row in d.execute("SELECT DISTINCT task FROM turns WHERE thread IS NULL").fetchall():
            task=row['task'];tid=self.work_id(task) if task else 'manager-main'
            if task:d.execute("INSERT OR IGNORE INTO chat_threads VALUES(?,?,?,?,?,?)",(tid,'work',task,task,now,now))
            d.execute("UPDATE turns SET thread=? WHERE thread IS NULL AND task IS ?",(tid,task))
        d.execute("INSERT OR IGNORE INTO chat_ui VALUES('active','manager-main')")
    def choose_thread(self,data):
        action=data.get('action')
        with self.db() as d:
            self.sync_threads(d)
            if action=='create_thread':
                if set(data) not in ({'action','kind'},{'action','kind','title'}) or data['kind'] not in ('manager','chat'):raise Refused('Tipo de conversa inválido.')
                kind=data['kind'];tid=kind+'-'+uuid.uuid4().hex;title='Novo gerente' if kind=='manager' else 'Nova conversa';now=time.time()
                if 'title' in data:
                    if kind!='manager' or type(data['title']) is not str or not 1<=len(data['title'].strip())<=90:raise Refused('Nome de projeto inválido.')
                    title=' '.join(data['title'].split())
                    if not title:raise Refused('Nome de projeto inválido.')
                d.execute("INSERT INTO chat_threads VALUES(?,?,?,?,?,?)",(tid,kind,title,None,now,now))
            elif action=='select_thread':
                if set(data)!={'action','thread'} or type(data['thread']) is not str:raise Refused('Conversa inválida.')
                tid=data['thread']
                if not d.execute('SELECT id FROM chat_threads WHERE id=?',(tid,)).fetchone():raise Refused('Conversa não encontrada.')
            else:raise Refused('Ação inválida.')
            d.execute("INSERT OR REPLACE INTO chat_ui VALUES('active',?)",(tid,))
        return self.status(tid)
    def db(self):
        c=sqlite3.connect(self.path,timeout=15);c.row_factory=sqlite3.Row;return c
    def tasks(self):
        if not self.app.r163:return []
        with self.app.r163.db() as d:return self.app.r163.current(d)
    def status(self,thread=None):
        with self.db() as d:
            self.sync_threads(d)
            active=d.execute("SELECT value FROM chat_ui WHERE key='active'").fetchone()[0]
            rows=[dict(x) for x in d.execute("SELECT t.*, (SELECT COUNT(*) FROM turns WHERE thread=t.id) AS turn_count FROM chat_threads t ORDER BY updated DESC,id")]
            if thread is not None and not any(t['id']==thread for t in rows):raise Refused('Conversa não encontrada.')
            if thread is None:
                turns=[dict(x) for x in d.execute('SELECT * FROM turns ORDER BY id DESC LIMIT 100')][::-1]
                fb=[dict(x) for x in d.execute('SELECT * FROM feedback ORDER BY stamp DESC LIMIT 100')][::-1]
            else:
                turns=[dict(x) for x in d.execute('SELECT * FROM turns WHERE thread=? ORDER BY id DESC',(thread,))][::-1]
                fb=[dict(x) for x in d.execute('SELECT f.* FROM feedback f JOIN turns t ON t.request=f.request WHERE t.thread=? ORDER BY f.stamp DESC',(thread,))][::-1]
        return {'turns':turns,'feedback':fb,'threads':rows,'active_thread':active,'thread':thread,'tasks':[{k:t[k] for k in ('id','title','status','revision','priority')} for t in self.tasks()],'scope':'local conversation and proposals only; no external dispatch'}
    def ask(self,data):
        if data.get('action') in ('create_thread','select_thread'):return self.choose_thread(data)
        if set(data) not in ({'request','text','task','mode','confirmed'},{'request','text','task','mode','confirmed','thread'}) or data['confirmed'] is not True:raise Refused('Confirme pedido local.')
        req,text,task,mode=data['request'],data['text'],data['task'],data['mode']
        if type(req) is not str or not re.fullmatch('[a-z0-9-]{8,80}',req) or type(text) is not str or not 1<=len(text.strip())<=1500 or mode not in ('chat','debate','addition','feedback') or (task is not None and type(task) is not str):raise Refused('Pedido textual inválido.')
        text=text.strip();tasks={t['id']:t for t in self.tasks()}
        if task is not None and task not in tasks:raise Refused('Tarefa não encontrada; selecione uma tarefa existente.')
        thread=data.get('thread') or (self.work_id(task) if task else 'manager-main')
        if type(thread) is not str or len(thread)>64:raise Refused('Conversa inválida.')
        with self.db() as d:
            self.sync_threads(d)
            tr=d.execute('SELECT * FROM chat_threads WHERE id=?',(thread,)).fetchone()
            if not tr or tr['task']!=task:raise Refused('Conversa e tarefa não correspondem.')

        if mode in ('addition','feedback','debate') and task is None:raise Refused('Selecione uma tarefa para debater, adicionar ou revisar.')
        if not self.lock.acquire(False):raise Refused('BIM está processando outra mensagem. Aguarde a resposta.')
        try:
            with self.db() as d:
                old=d.execute('SELECT * FROM turns WHERE request=?',(req,)).fetchone()
                if old:
                    if (old['task'],old['mode'],old['user'],old['thread'])!=(task,mode,text,thread):raise Refused('Identificador reutilizado com conteúdo diferente.')
                    return dict(old)
                hist=[dict(x) for x in d.execute('SELECT user,reply FROM turns WHERE thread=? ORDER BY id DESC LIMIT 3',(thread,))][::-1]
            t=tasks.get(task);context=f"Tarefa {t['title']} | estado={t['status']} | revisão={t['revision']}" if t else ('Projeto com gerente: '+tr['title'] if tr['kind']=='manager' and thread!='manager-main' else 'Conversa geral')
            # Local-only bounded context, no tools or action execution.
            previous=' '.join('Usuário: '+x['user'][:150]+' BIM: '+x['reply'][:160] for x in hist)
            prefix='Você é BIM, assistente local em português. Responda naturalmente e seja preciso. Pode conversar e elaborar propostas; não alegue executar projetos nem alterar arquivos. Não declare conflitos resolvidos sem recibo de conclusão. Separe fatos registrados de hipóteses. '
            prompt=(prefix+context+' | modo '+mode+' | histórico '+previous[-500:]+' | Pedido: '+text)
            if len(prompt)>1500:prompt=prefix+context+' | Pedido: '+text[-(1500-len(prefix)-len(context)-12):]
            reason='';engine='local_neural'
            try:
                resp=self.app.broker.chat('gemma3:4b',prompt,self.app.measure,self.app.s,uuid.uuid4().hex,confirmed=True)
                reply=resp['text'].strip()
                if not reply:raise Refused('Resposta vazia')
            except (Refused,OSError,ValueError,KeyError) as e:
                engine='local_deterministic';reason=str(e)[:240]
                try:
                    from cpu_fallback_r18 import cpu_text
                    reply=cpu_text(self.app,prompt);engine="local_neural_cpu"
                except (Refused,OSError,ValueError,KeyError) as cpu_error:
                    reason=(reason+" | CPU: "+str(cpu_error))[:240]
                # Honest fallback, no fabricated inference.
                if engine=='local_neural_cpu':pass
                elif mode=='chat' and not t and text.casefold().strip('!?., ') in ('oi','olá','ola','bom dia','boa noite','boa tarde'):
                    reply='Olá! Sou o BIM. Posso organizar a carteira local, retomar uma tarefa e registrar seu feedback. Selecione uma tarefa ou diga o que deseja revisar.'
                elif t:
                    reply=f"Entendi seu pedido sobre {t['title']}. Estado registrado: {t['status']}. Posso organizar este pedido como proposta de revisão, sem executar alterações externas."
                else:
                    reply='Recebi sua mensagem. A inferência local está indisponível neste momento. Posso registrar o pedido e apresentar a carteira de tarefas, sem simular uma resposta neural.'
            if t:reply=reply+"\n\nRegistro verificável da tarefa: "+t["title"]+" | estado "+t["status"]+". A resposta acima é um rascunho consultivo, não comprova conclusão ou alteração externa."
            receipt=sha(canonical({'request':req,'thread':thread,'task':task,'mode':mode,'user':text,'reply':reply,'engine':engine,'reason':reason}))
            with self.db() as d:
                d.execute('BEGIN IMMEDIATE')
                d.execute('INSERT INTO turns(request,task,mode,user,reply,engine,reason,receipt,stamp,thread) VALUES(?,?,?,?,?,?,?,?,?,?)',(req,task,mode,text,reply,engine,reason,receipt,time.time(),thread))
                title=tr['title']
                if tr['kind'] in ('manager','chat') and title in ('Novo gerente','Nova conversa'):
                    title=('Gerente · ' if tr['kind']=='manager' else '')+' '.join(text.split())[:66]
                d.execute('UPDATE chat_threads SET title=?,updated=? WHERE id=?',(title,time.time(),thread))
                if mode in ('addition','feedback'):
                    rev=d.execute('SELECT COALESCE(MAX(revision),0)+1 FROM feedback WHERE task=?',(task,)).fetchone()[0]
                    proposal='Proposta de revisão — '+reply
                    d.execute('INSERT INTO feedback VALUES(?,?,?,?,?,?,?,?)',(task,rev,req,mode,text,proposal,sha(canonical([task,rev,req,mode,text,proposal])),time.time()))
                return dict(d.execute('SELECT * FROM turns WHERE request=?',(req,)).fetchone())
        finally:self.lock.release()
