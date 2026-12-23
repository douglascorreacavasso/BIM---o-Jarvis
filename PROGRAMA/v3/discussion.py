"""R6 separate discussion channel: selected local verified receipts, bounded text model, no task actions."""
import contextlib,json,time,threading,uuid,subprocess,pathlib,os
from runtime import Ollama,Governor,Refused,canonical,sha,Context
from manager_hub import ID,require
from discussion_facts import cards_from_bundle,validate_answer,FORMAT
from discussion_relations import verify_plan,FORMAT as RELATION_FORMAT
import base64
MODEL="gemma3:4b"
def gpu_read():
    import psutil
    p=pathlib.Path(r"C:\Windows\System32\nvidia-smi.exe")
    out=subprocess.run([str(p),"--query-gpu=memory.total,memory.used,memory.free,utilization.gpu","--format=csv,noheader,nounits"],capture_output=True,text=True,check=True,timeout=3,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    lines=out.stdout.strip().splitlines();require(len(lines)==1,"Uma GPU identificavel requerida")
    total,used,free,util=[int(x.strip()) for x in lines[0].split(",")]
    return {"ts":time.time(),"ram_available_mb":psutil.virtual_memory().available//1048576,"vram_free_mb":free,"vram_used_mb":used,"gpu_util_pct":util,"vram_total_mb":total}
class Discussion:
    def __init__(self,hub,ollama=None,measure=gpu_read):
        self.h=hub;self.s=hub.s;self.oll=ollama or Ollama();self.measure=measure;self.lock=threading.Lock();self.attempts=0
        with self.s.db() as d:
            d.execute("CREATE TABLE IF NOT EXISTS discussion_turns(id TEXT PRIMARY KEY,created REAL,question TEXT,references_json TEXT,response TEXT,metrics_json TEXT,state TEXT)")
            d.execute("CREATE TABLE IF NOT EXISTS discussion_cards(event_id TEXT PRIMARY KEY,proof_sha TEXT NOT NULL,cards TEXT NOT NULL)")
            d.execute("CREATE TABLE IF NOT EXISTS discussion_reviews(id TEXT PRIMARY KEY,turn_id TEXT NOT NULL,created REAL,verdict TEXT,note TEXT,reviewer TEXT)")
    def attach(self,attachments,confirmed):
        require(confirmed is True and type(attachments) is list and 1<=len(attachments)<=2,"Confirme anexos autorizados")
        prepared=[]
        for a in attachments:
            require(type(a) is dict and set(a)=={"event_id","proof_b64","specs"} and isinstance(a["proof_b64"],str) and len(a["proof_b64"])<=350000,"Invalid attachment")
            refs=self.references([a["event_id"]]);r=refs[0];raw=base64.b64decode(a["proof_b64"],validate=True)
            require(sha(raw)==r["proof_sha"],"Attachment differs from previously verified receipt")
            cards=cards_from_bundle(raw,a["specs"]);prepared.append((r["event_id"],r["proof_sha"],canonical(cards)))
        with self.s.db() as d:
            for eid,proof,card_json in prepared:
                existing=d.execute("SELECT proof_sha,cards FROM discussion_cards WHERE event_id=?",(eid,)).fetchone()
                if existing:require(existing==(proof,card_json),"Conflicting fact annotation; review separately")
                else:d.execute("INSERT INTO discussion_cards VALUES(?,?,?)",(eid,proof,card_json))
        for eid,proof,card_json in prepared:self.s.audit(eid,"discussion_fact_attachment",{"proof_sha":proof,"cards_sha":sha(card_json),"no_task_actions":True})
        return {"attached":len(prepared),"task_actions":0}
    def selected_cards(self,ids,selected):
        cards=[]
        with self.s.db() as d:
            for eid in ids:
                r=d.execute("SELECT cards,proof_sha FROM discussion_cards WHERE event_id=?",(eid,)).fetchone()
                require(r,"Anexe mapa tipado do recibo antes do debate factual")
                cards.extend([{**c,"event_id":eid,"proof_sha":r[1]} for c in json.loads(r[0])])
        require(type(selected) is list and 1<=len(selected)<=6 and len(set(selected))==len(selected),"Selecione 1-6 fatos tipados")
        index={c["id"]:c for c in cards}
        require(len(index)==len(cards) and all(x in index for x in selected),"Fato ausente nos recibos selecionados")
        cards=[index[x] for x in selected]
        return cards
    def references(self,ids):
        require(type(ids) is list and 1<=len(ids)<=2 and len(set(ids))==len(ids) and all(isinstance(x,str) and ID.fullmatch(x) for x in ids),"Selecione 1-2 recibos verificados")
        refs=[]
        with self.s.db() as d:
            for eid in ids:
                r=d.execute("SELECT id,state,proof_sha,ticket_id,result,envelope FROM manager_events WHERE id=?",(eid,)).fetchone()
                require(r and r[1] in ("verified","verified_failed") and r[4] and r[3],"Recibo ainda nao verificado")
                result=json.loads(r[4]);env=json.loads(r[5]);require(result.get("read_only") is True and result.get("commands_executed") is False,"Recibo fora do contrato")
                facts={x["id"]:x["actual"] for x in result.get("technical_qa",{}).get("rows",[]) if x.get("passed") and x.get("kind") in ("json_eq","list_count","bool_count","multiply_divide")};facts.update(result["facts"])
                refs.append({"event_id":eid,"state":r[1],"ticket":r[3],"receipt_sha":result["receipt_sha"],"proof_sha":r[2],"facts":facts,"operator_context":env["operator_context"]})
        return refs
    def review(self,turn_id,verdict,note,reviewer,confirmed):
        require(confirmed is True and isinstance(turn_id,str) and len(turn_id)==32 and verdict in ("approved_scope","partial","rejected") and isinstance(note,str) and 1<=len(note)<=500 and reviewer in ("manual_operator","root_reviewer"),"Invalid human review")
        rid=sha(canonical([turn_id,verdict,note,reviewer]))
        with self.s.db() as d:
            require(d.execute("SELECT 1 FROM discussion_turns WHERE id=?",(turn_id,)).fetchone(),"Unknown turn")
            exists=d.execute("SELECT 1 FROM discussion_reviews WHERE id=?",(rid,)).fetchone()
            if not exists:d.execute("INSERT INTO discussion_reviews VALUES(?,?,?,?,?,?)",(rid,turn_id,time.time(),verdict,note,reviewer))
        if not exists:self.s.audit(turn_id,"discussion_manual_review",{"review_sha":rid,"verdict":verdict,"reviewer_reported":reviewer,"task_actions":0,"weights_changed":False})
        return {"idempotent":bool(exists),"review_sha":rid,"task_actions":0,"weights_changed":False}
    def history(self):
        with self.s.db() as d:
            rows=d.execute("SELECT id,created,question,references_json,response,metrics_json,state FROM discussion_turns ORDER BY created DESC LIMIT 12").fetchall()
        with self.s.db() as d:available=[{"event_id":x[0],"cards":json.loads(x[1])} for x in d.execute("SELECT event_id,cards FROM discussion_cards")]
        with self.s.db() as d:reviews=[{"id":x[0],"turn_id":x[1],"created":x[2],"verdict":x[3],"note":x[4],"reviewer_reported":x[5]} for x in d.execute("SELECT * FROM discussion_reviews ORDER BY created")]
        return {"reviews":reviews,"available_cards":available,"turns":[{"id":r[0],"created":r[1],"question":r[2],"references":json.loads(r[3]),"response":r[4],"metrics":json.loads(r[5]),"state":r[6]} for r in reversed(rows)],"attempts_this_session":self.attempts,"task_actions_available":False,"scope":"local textual discussion"}
    def preview_relations(self,question,ids,selected,plan,confirmed):
        require(confirmed is True and isinstance(question,str) and 1<=len(question)<=600,"Confirme preview local de relacoes")
        require(type(plan) is dict,"Plano deve ser JSON")
        refs=self.references(ids);cards=self.selected_cards(ids,selected);raw=canonical(plan)
        gate=verify_plan(raw,cards,"stop","operator_preview");cid=uuid.uuid4().hex
        metrics={"relation_gate":gate,"verified_cards":cards,"model_executed":False,"task_actions":0}
        with self.s.db() as d:d.execute("INSERT INTO discussion_turns VALUES(?,?,?,?,?,?,?)",(cid,time.time(),question,canonical(refs),raw,canonical(metrics),"previewed"))
        self.s.audit(cid,"discussion_relation_preview",{"plan_sha":sha(raw),"status":gate["status"],"refs":[r["event_id"] for r in refs],"task_actions":0,"model_executed":False})
        return {"id":cid,"state":"previewed","response":raw,"metrics":metrics,"task_actions":0}
    def answer(self,question,ids,selected,confirmed,mode="relations"):
        require(confirmed is True and isinstance(question,str) and 1<=len(question)<=600 and mode in ("relations","claims"),"Confirme texto local de debate e recibos")
        require(self.lock.acquire(False),"Canal de debate ocupado")
        cid=uuid.uuid4().hex;created=time.time();refs=[];metrics={};result="";state="blocked"
        try:
            refs=self.references(ids);cards=self.selected_cards(ids,selected);metrics["verified_cards"]=cards
            require(self.attempts<3,"Limite candidato: tres turnos por sessao")
            previous=self.history()["turns"][-1:]
            old=" ".join((x["question"]+" => "+x["response"])[:700] for x in previous if x["state"]=="answered")
            compact=[{k:c[k] for k in ("id","label","scope","value","unit","ratio")} for c in cards]
            evidence=json.dumps(compact,ensure_ascii=False,separators=(",",":"))
            prompt=("BIM debate PT-BR, sem tarefas. Retorne JSON curto: answer sem numeros livres, claims todos os fatos abaixo copiando id,value,unit,ratio exatamente. "
                    "A resposta e opiniao, nao declare conclusao geral. Corrija erros anteriores com os fatos; diferencie metadados de treino; jamais altere fila. "
                    "Use so estes fatos; escopo vem do recibo.\nFATOS "+evidence+"\nPERGUNTA "+question)
            if mode=="relations":
                compact=[{k:c[k] for k in ("id","label","scope","value","unit","ratio","event_id","doc","path","denominator_path")} for c in cards]
                prompt=("BIM debate sem acoes, escolha APENAS JSON disposition e relations. Nao escreva prosa nem numeros novos. Cada relacao tem kind,ids,assertion. compare: dois fatos mesma medida/escope, lt/gt/eq; describe: um id, fact; transfer_index: casos, execution_required_for_import=false, training_eligible=false do mesmo indice, metadata_only; gate: campo gate.passed, pass/fail. Use todos fatos selecionados ou disposition insufficient_evidence, relations []. Nunca conclua promocao. FATOS "+json.dumps(compact,ensure_ascii=False,separators=(",",":"))+" PERGUNTA "+question)
            inventory={m["name"]:m for m in self.oll.inventory()};m=inventory.get(MODEL);require(m and type(m.get("size")) is int,"Gemma3:4b ausente")
            pre=self.measure();estimate=(m["size"]+1048575)//1048576+1200;gate=Governor().evaluate(pre,estimate)
            metrics.update({"pre":pre,"estimated_gpu_mib":estimate,"gate":gate,"ram_admission_mib":9841,"digest":m.get("digest")})
            require(gate=="allowed" and pre["ram_available_mb"]>=9841 and pre["gpu_util_pct"]<=15 and not self.oll.loaded(),"Admissao fisica recusada: GPU ocupada, RAM sem margem, ou modelo residente")
            self.attempts+=1
            self.s.audit(cid,"discussion_started",{"refs":[r["event_id"] for r in refs],"question_sha":sha(question),"attempt":self.attempts,"no_task_actions":True})
            metrics["generation_started_ts"]=time.time();start=time.perf_counter();samples=[];stop=threading.Event();pressure=threading.Event()
            def monitor():
                while not stop.is_set():
                    try:
                        s=self.measure();samples.append(s)
                        if s["ram_available_mb"]<6144 or s["vram_free_mb"]<1536:pressure.set()
                    except Exception:pressure.set()
                    stop.wait(.35)
            thread=threading.Thread(target=monitor,daemon=True);thread.start()
            parts=[];first=None;done=False;active=[];timing={};err=None
            try:
                payload={"model":MODEL,"prompt":prompt,"stream":True,"format":RELATION_FORMAT if mode=="relations" else FORMAT,"keep_alive":"2s","options":{"num_ctx":2048,"num_batch":32,"num_predict":192,"num_thread":2,"num_gpu":999,"use_mmap":True,"temperature":0,"seed":42}}
                with contextlib.closing(self.oll.stream_request(payload)) as stream:
                    for row in stream:
                        require(not pressure.is_set(),"Pressao de RAM/VRAM")
                        piece=row.get("response","");require(isinstance(piece,str),"Resposta invalida")
                        if piece and first is None:first=time.perf_counter()-start
                        parts.append(piece);require(sum(map(len,parts))<=4000,"Saida excessiva")
                        if row.get("done"):
                            done=True;timing={k:row.get(k) for k in ("total_duration","load_duration","prompt_eval_count","eval_count","eval_duration","done_reason")};break
                require(done and first is not None,"Conclusao nao comprovada")
                active=self.oll.loaded()
            except Exception as e:err=type(e).__name__+": "+str(e)
            finally:
                wall=time.perf_counter()-start;metrics["generation_ended_ts"]=time.time();stop.set();thread.join(4)
            # Fixed short TTL; no unload command sent to any potentially shared model.
            release_start=time.perf_counter();post_loaded=self.oll.loaded()
            for _ in range(40):
                if not post_loaded:break
                time.sleep(.15);post_loaded=self.oll.loaded()
            post=self.measure();result="".join(parts)
            resident=len(active)==1 and active[0].get("name",active[0].get("model"))==MODEL and type(active[0].get("size")) is int and active[0]["size"]>0 and active[0]["size"]==active[0].get("size_vram")
            metrics.update({"ttft_s":first,"wall_s":wall,"timing":timing,"tokens_s":timing["eval_count"]/(timing["eval_duration"]/1e9) if timing.get("eval_count") and timing.get("eval_duration") else None,"min_ram_mib":min([pre["ram_available_mb"]]+[x["ram_available_mb"] for x in samples]),"peak_gpu_increment_mib":max([pre["vram_used_mb"]]+[x["vram_used_mb"] for x in samples])-pre["vram_used_mb"],"residency_verified":resident,"post_loaded_count":len(post_loaded),"post":post,"release_s":time.perf_counter()-release_start,"pressure":pressure.is_set(),"error":err,"tensor_paging_proven":False})
            require(not err and not pressure.is_set() and resident and not post_loaded and pre["vram_free_mb"]-post["vram_free_mb"]<=256,"Inferencia/retorno de recursos nao homologado")
            if mode=="relations":metrics["relation_gate"]=verify_plan(result,cards,timing.get("done_reason"),"model_plan")
            else:metrics["factual_gate"]=validate_answer(result,cards,timing.get("done_reason"))
            state="answered"
        except Exception as e:
            metrics["blocked_reason"]=str(e)[:400];state="blocked"
        finally:
            with self.s.db() as d:d.execute("INSERT INTO discussion_turns VALUES(?,?,?,?,?,?,?)",(cid,created,question,canonical(refs),result,canonical(metrics),state))
            self.s.audit(cid,"discussion_finished",{"state":state,"question_sha":sha(question),"answer_sha":sha(result),"refs":[r["event_id"] for r in refs],"task_actions":0,"factual_gate":metrics.get("factual_gate",{}).get("status","not_verified"),"gate_issues_sha":sha(canonical(metrics.get("factual_gate",{}).get("issues",[])))})
            if state=="answered":Context(self.s).append(cid,(question+"\n"+result)[:3000],[r["ticket"] for r in refs],[r["proof_sha"] for r in refs],"Read-only discussion; no task action")
            self.lock.release()
        return {"id":cid,"state":state,"response":result,"references":refs,"metrics":metrics,"task_actions":0}
