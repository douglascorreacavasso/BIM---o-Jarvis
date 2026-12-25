(()=>{"use strict";
const $=id=>document.getElementById(id), UI=window.BIMUI, task=$("chat18Task"), mode=$("chat18Mode"), status=$("chat18Engine"), input=$("entrada");
let selected=null,known=null,busy=false,turnBusy=null,serial=0;
const states={pending:"A priorizar",blocked:"Bloqueada",in_progress:"Em revisão",completed:"Concluída",cancelled:"Cancelada"};
async function getState(id){const u="/api/r18/chat"+(id?"?thread="+encodeURIComponent(id):"");const r=await fetch(u,{cache:"no-store"});const x=await r.json();if(!r.ok)throw Error(x.error||"Falha ao restaurar conversa");return x;}
async function post(body){const r=await fetch("/api/r18/chat",{method:"POST",headers:{"Content-Type":"application/json","X-BIM-UI":"1"},body:JSON.stringify(body)});const x=await r.json();if(!r.ok)throw Error(x.error||"Pedido recusado");return x;}
function row(t,detail){const b=document.createElement("button");b.type="button";b.className="threadRow";b.dataset.thread=t.id;b.setAttribute("aria-current",String(t.id===selected));const name=document.createElement("span");name.textContent=t.title;const sub=document.createElement("small");sub.textContent=detail||((t.kind==="manager"?"Gerente":"Conversa")+" · "+t.turn_count+" mensagem(ns)");b.append(name,sub);b.onclick=()=>selectThread(t.id).catch(report);return b;}
function renderLists(s){known=s;
const man=$("managerThreadList"),works=$("workThreadList"),projects=$("projectTaskList"),search=$("buscar").value.trim().toLocaleLowerCase("pt-BR");
man.replaceChildren();works.replaceChildren();projects.replaceChildren();
const match=t=>!search||t.title.toLocaleLowerCase("pt-BR").includes(search);
const empty=(box,text)=>{if(!box.children.length){const x=document.createElement("small");x.className="emptyHistory";x.textContent=text;box.append(x);}};
for(const t of s.threads.filter(t=>t.kind==="manager"&&match(t)))man.append(row(t,(t.id==="manager-main"?"Gerente geral":"Projeto")+" · "+t.turn_count+" mensagem(ns)"));
for(const t of s.threads.filter(t=>t.kind==="work"&&match(t)).sort((a,b)=>(s.tasks.find(x=>x.id===b.task)?.priority||0)-(s.tasks.find(x=>x.id===a.task)?.priority||0))){const info=s.tasks.find(x=>x.id===t.task);projects.append(row(t,(states[info?.status]||"Histórico")+" · "+t.turn_count+" mensagem(ns)"));}
for(const t of s.threads.filter(t=>t.kind==="chat"&&match(t)))works.append(row(t,"Conversa geral · "+t.turn_count+" mensagem(ns)"));
empty(man,"Nenhum projeto encontrado.");empty(projects,"Nenhuma tarefa encontrada.");empty(works,"Nenhuma conversa. Use + para começar.");
const active=s.threads.find(t=>t.id===selected);
task.replaceChildren(new Option("Nesta conversa",""));for(const t of s.tasks)task.append(new Option(t.title,t.id));task.value=active?.task||"";
const modeEnabled=!!active?.task;mode.disabled=!modeEnabled;if(!modeEnabled)mode.value="chat";
task.hidden=active?.kind==="work";document.querySelector('label[for="chat18Task"]').hidden=task.hidden;refreshPlus();
}
function refreshPlus(){const panel=document.querySelector("[data-painel].ativa")?.dataset.painel;const current=known?.threads.find(t=>t.id===selected);const manager=panel==="gerente"||(panel!=="conversas"&&current?.kind!=="chat");const label=manager?"Novo projeto com o gerente":"Nova conversa";$("novaConversa").title=label;$("novaConversa").setAttribute("aria-label",label);return manager?"manager":"chat";}
function engine(t){return t.engine==="local_neural"?"Modelo local GPU":t.engine==="local_neural_cpu"?"Modelo local CPU":"Modo consultivo determinístico";}
function renderConversation(s){const active=s.threads.find(t=>t.id===selected);if(!active)throw Error("Conversa não encontrada");
UI.show("conversa");$("viewTitle").textContent=active.title;document.querySelector('[data-painel="'+(active.kind!=="chat"?"gerente":"conversas")+'"]')?.click();$("mensagens").replaceChildren();$("conversa").classList.remove("com-mensagens");
for(const t of s.turns.filter(x=>x.thread===selected)){UI.add(t.user,"usuario");UI.add(t.reply+"\n["+engine(t)+"]","bim");}
$("boasVindas").hidden=s.turns.length>0;$("conversa").classList.toggle("com-mensagens",s.turns.length>0);renderLists(s);
status.textContent=turnBusy===selected?"BIM está processando a resposta…":s.feedback.length?s.feedback.length+" revisão(ões) proposta(s) · sem despacho externo":active.kind==="work"?"Conversa de trabalho · propostas sem execução externa":"Conversa local · histórico separado";
$("fluxoDetalhe").textContent=turnBusy===selected?"Resolvendo mensagem local.":"Conversa com histórico persistente. Execução externa ainda não homologada.";
}
function report(e){status.textContent=e.message||String(e);}
async function selectThread(id){const token=++serial;const s=await post({action:"select_thread",thread:id});if(token!==serial)return;selected=id;renderConversation(s);}
async function create(kind,title){const token=++serial;const s=await post({action:"create_thread",kind,...(title?{title}:{})});if(token!==serial)return;selected=s.thread;mode.value="chat";renderConversation(s);input.focus();}
async function restore(){const all=await getState();selected=all.active_thread||"manager-main";const s=await getState(selected);renderConversation(s);}
task.addEventListener("change",()=>{const t=known?.threads.find(t=>t.kind==="work"&&t.task===task.value);if(t)selectThread(t.id).catch(report);else if(known){const m=known.threads.find(t=>t.kind==="manager");if(m)selectThread(m.id).catch(report);}});
$("buscar").addEventListener("input",()=>{if(known)renderLists(known)});
document.querySelectorAll("[data-painel]").forEach(x=>x.addEventListener("click",refreshPlus));$("novaConversa").onclick=()=>{if(refreshPlus()==="manager"){$("projectName").value="";$("projectDialog").showModal();$("projectName").focus();}else create("chat").catch(report);};
$("projectCancel").onclick=()=>$("projectDialog").close();
$("projectForm").onsubmit=e=>{e.preventDefault();const name=$("projectName").value.trim();if(!name)return;$("projectDialog").close();create("manager",name).catch(report);};
document.addEventListener("click",e=>{const r=e.target.closest(".p-row[data-task]");if(r){const t=known?.threads.find(x=>x.kind==="work"&&x.task===r.dataset.task);if(t)selectThread(t.id).catch(report)}});
document.addEventListener("keydown",e=>{if(e.key==="Enter"&&e.target.matches(".p-row[data-task]")){e.preventDefault();e.target.click();}});
async function ask(q){if(busy||!q||!selected)return;const current=selected,thread=known?.threads.find(t=>t.id===current);if(!thread)throw Error("Selecione uma conversa.");busy=true;turnBusy=current;$("enviar").disabled=true;
const originalMode=thread.kind==="work"?mode.value:"chat";UI.show("conversa");$("viewTitle").textContent=thread.title;$("boasVindas").hidden=true;UI.add(q,"usuario");status.textContent="Processando resposta local…";$("fluxoDetalhe").textContent="01 Pedido recebido · processamento local em andamento";
try{const x=await post({request:crypto.randomUUID(),text:q,task:thread.task||null,thread:current,mode:originalMode,confirmed:true});const all=await getState();if(selected===current){const s=await getState(current);turnBusy=null;renderConversation(s);status.textContent=engine(x)+" · resposta registrada";$("fluxoDetalhe").textContent="Resposta registrada · "+engine(x);}else renderLists(all);return x.reply;}
catch(e){if(selected===current){status.textContent=e.message;UI.add(e.message,"erro");}throw e;}
finally{turnBusy=null;busy=false;$("enviar").disabled=false;}}
$("formulario").onsubmit=async e=>{e.preventDefault();const q=input.value.trim();if(busy||!q)return;input.value="";try{await ask(q)}catch(e){if(!input.value)input.value=q;report(e)}};
input.addEventListener("keydown",e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.isComposing){e.preventDefault();if(!busy&&input.value.trim())$("formulario").requestSubmit();}});
$("miniForm").onsubmit=async e=>{e.preventDefault();const q=$("miniInput").value.trim();if(!q||busy)return;try{$("miniResult").textContent=await ask(q);$("miniInput").value=""}catch(e){$("miniResult").textContent=e.message}};
restore().catch(report);
})();
