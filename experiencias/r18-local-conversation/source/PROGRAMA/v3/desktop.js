(()=>{"use strict";
const postHost=command=>{if(window.chrome?.webview)window.chrome.webview.postMessage("bim:"+command)};
const map={winMin:"min",winMax:"max",winClose:"close"};
for(const [id,cmd] of Object.entries(map)){const x=document.getElementById(id);if(x)x.onclick=()=>postHost(cmd)}
for(const el of [document.getElementById("windowDrag"),document.querySelector(".topo .marca")])if(el){el.addEventListener("pointerdown",e=>{if(e.button===0)postHost("drag")});el.addEventListener("dblclick",()=>postHost("max"))}
document.getElementById("miniMode")?.addEventListener("click",()=>postHost("mini"));
document.getElementById("miniRestore")?.addEventListener("click",()=>postHost("restore"));
async function portfolio(){
 const panel=document.getElementById("r163Panel");if(!panel||panel.querySelector(".r17Portfolio"))return;
 const box=document.createElement("div");box.className="r17Portfolio";const h=document.createElement("h3");h.textContent="Carteira de gestão · fila consultiva";const desc=document.createElement("p");desc.className="p-summary";desc.textContent="Lendo carteira registrada no BIM…";const list=document.createElement("div");list.className="p-list";box.append(h,desc,list);panel.prepend(box);
 try{const r=await fetch("/api/r17/portfolio",{cache:"no-store"});if(!r.ok)throw Error("HTTP "+r.status);const data=await r.json();
 const labels={pending:"a priorizar",blocked:"bloqueada",in_progress:"em revisão",completed:"concluída",cancelled:"cancelada"};const rows=data.tasks.sort((a,b)=>b.priority-a.priority||a.id.localeCompare(b.id));const c=rows.filter(x=>x.status==="pending").length;const b=rows.filter(x=>x.status==="blocked").length;
 desc.textContent=rows.length+" tarefas registradas · "+c+" a priorizar · "+b+" bloqueadas. Somente propostas; nenhuma ação externa, tarefa duplicada ou execução automática.";
 for(const x of rows){const row=document.createElement("div");row.className="p-row";row.dataset.status=x.status;row.dataset.task=x.id;row.tabIndex=0;row.title="Abrir conversa vinculada à tarefa";const p=document.createElement("span");p.className="p-priority";p.textContent="P "+x.priority;const title=document.createElement("span");title.textContent=x.title;const st=document.createElement("span");st.className="p-state";st.textContent=labels[x.status]||x.status;row.append(p,title,st);list.append(row)}
 }catch(e){desc.textContent="Carteira indisponível: "+e.message}
}
const observer=new MutationObserver(()=>{portfolio()});observer.observe(document.getElementById("activeView"),{childList:true,subtree:true});
if(new URLSearchParams(location.search).get("view")==="manager"){let n=0;const t=setInterval(()=>{const b=document.getElementById("managerNav");if(b&&!b.hidden){clearInterval(t);b.click()}else if(++n>80)clearInterval(t)},150)}
})();