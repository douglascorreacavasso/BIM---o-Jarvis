'use strict'
// Durable project objectives. Selection does not execute or reopen native tools.
// pending remains the sole selected objective for native correlation.
const crypto=require('node:crypto')
const MAX_OBJECTIVES=80,MAX_BYTES=2*1024*1024
const OPEN=new Set(['prepared','handoff_awaiting_native_ack','native_planning','native_clarification_required','native_planned','native_executing','native_execution_uncertain','native_verification_ready','native_verifying','native_verification_uncertain'])
const BUSY=new Set(['native_planning','native_executing','native_execution_uncertain','native_verifying','native_verification_uncertain'])
const TERMINAL=new Set(['native_abstained','native_executed','native_execution_not_confirmed','native_rolled_back','native_recommendation_verified','native_recommendation_abstained','cancelled','legacy_history_only'])
const LABELS={prepared:'Aguardando seleção/plano',handoff_awaiting_native_ack:'Aguardando planejamento',native_planning:'Planejando',native_clarification_required:'Em esclarecimento',native_planned:'Aguarda execução',native_executing:'Aplicando melhorias',native_execution_uncertain:'Execução incerta',native_abstained:'Absteve-se',native_executed:'Executado',native_execution_not_confirmed:'Execução não comprovada',native_rolled_back:'Desfeito',cancelled:'Cancelado',legacy_history_only:'Histórico anterior',native_verification_ready:'Aguarda consulta read-only',native_verifying:'Consultando somente leitura',native_verification_uncertain:'Consulta sem confirmação',native_recommendation_verified:'Observação verificada (sem execução)',native_recommendation_abstained:'Consulta em abstenção'}
const id=v=>typeof v==='string'&&/^[a-zA-Z0-9:_-]{1,128}$/.test(v)
const clone=x=>JSON.parse(JSON.stringify(x))
const route=v=>typeof v==='string'&&/^[a-z]{1,32}$/.test(v)
const phase=v=>OPEN.has(v)||TERMINAL.has(v)
const key=t=>String(t).normalize('NFKC').trim().replace(/\s+/g,' ').toLocaleLowerCase('pt-BR').replace(/[.!?]+$/,'').trim()
const label=p=>LABELS[p]||'Estado não reconhecido'
const legacyId=(s,p)=>'legacy-'+crypto.createHash('sha256').update(JSON.stringify([s.projectId,p.text,p.at,p.handoffId])).digest('hex').slice(0,40)
function record(o){
 if(!o||!id(o.requestId)||!route(o.route)||typeof o.text!=='string'||!o.text.trim()||o.text.length>4000||!phase(o.phase)||!Number.isFinite(o.at)||o.archived!=null&&typeof o.archived!=='boolean'||o.receiptHistory!=null&&!Array.isArray(o.receiptHistory))throw Error('Objetivo persistido inválido.')
 return o
}
function receipt(h){return {id:h.receiptId||null,handoffId:h.id||null,state:h.state,at:Number.isFinite(h.at)?h.at:0,executionConfirmed:h.executionConfirmed===true,...(h.verificationConfirmed===true?{verificationConfirmed:true,observationId:h.observationId}:{}),...(h.studyReportGenerated===true?{studyReportGenerated:true,documents:h.documents,parts:h.parts}:{}),...(Number.isInteger(h.proofs)?{proofs:h.proofs}:{})}}
function upsertActive(s){
 if(!s.pending)return
 const p=record(s.pending);if(s.selectedId&&s.selectedId!==p.requestId)throw Error('Objetivo selecionado divergente.')
 let o=s.objectives.find(x=>x.requestId===p.requestId);if(!o){if(s.objectives.length>=MAX_OBJECTIVES)throw Error('Fila cheia; nenhum objetivo removido.');o={requestId:p.requestId};s.objectives.push(o)}
 const previous=o.phase,updatedAt=previous==null?p.at:previous!==p.phase?Date.now():(o.updatedAt||p.at)
 const meta={archived:false,updatedAt,lastReceipt:o.lastReceipt||null,receiptHistory:o.receiptHistory||[],selectedAt:o.selectedAt||p.at};
 const safe=clone(p);delete safe.archived;delete safe.lastReceipt;delete safe.receiptHistory;delete safe.updatedAt;delete safe.selectedAt;
 for(const k of Object.keys(o))delete o[k];Object.assign(o,safe,meta);s.selectedId=p.requestId
}
function receipts(s,{legacy=false}={}){
 for(const h of s.handoffs||[]){
  if(!h||h.projectId&&h.projectId!==s.projectId||!id(h.requestId)||!route(h.route)||typeof h.objective!=='string'||!h.objective.trim()||h.objective.length>4000||typeof h.state!=='string')continue
  let o=s.objectives.find(x=>x.requestId===h.requestId)
  if(!o){
   // Old receipts without a selected request remain history only; never revive a stale plan.
   if(!legacy||s.objectives.length>=MAX_OBJECTIVES)continue
   o={requestId:h.requestId,route:h.route,text:h.objective,phase:TERMINAL.has(h.state)?h.state:'legacy_history_only',at:Number.isFinite(h.at)?h.at:0,archived:false,updatedAt:Number.isFinite(h.at)?h.at:0,handoffId:h.id};s.objectives.push(o)
  }
  if(o.text!==h.objective||o.route!==h.route)throw Error('Recibo pertence a outro objetivo.')
  const r=receipt(h),hist=o.receiptHistory||(o.receiptHistory=[]),fresh=!hist.some(x=>x.id===r.id&&x.handoffId===r.handoffId&&x.state===r.state&&x.at===r.at);if(fresh){hist.push(r);o.lastReceipt=r;if(id(h.id)&&(!o.handoffId||o.phase==='legacy_history_only'))o.handoffId=h.id}
  if(fresh&&TERMINAL.has(h.state)&&s.pending?.requestId!==o.requestId){o.phase=h.state;o.updatedAt=Math.max(o.updatedAt||0,r.at)}
 }
}
function normalize(s){
 if(!s||!Array.isArray(s.handoffs)||!Array.isArray(s.messages))throw Error('Conversa inválida.')
 if(s.objectivesVersion==null&&s.objectives==null){
  s.objectivesVersion=1;s.objectives=[];s.selectedId=null
  if(s.pending){
   if(!id(s.pending.requestId))s.pending.requestId=legacyId(s,s.pending)
   if(!Number.isFinite(s.pending.at))s.pending.at=0
   s.selectedId=s.pending.requestId;upsertActive(s)
  }
  receipts(s,{legacy:true});return s
 }
 if(s.objectivesVersion!==1||!Array.isArray(s.objectives)||s.objectives.length>MAX_OBJECTIVES)throw Error('Fila de objetivos inválida.')
 const seen=new Set();for(const o of s.objectives){record(o);if(seen.has(o.requestId))throw Error('Objetivo duplicado no registro.');seen.add(o.requestId)}
 if(s.pending){record(s.pending);const o=s.objectives.find(x=>x.requestId===s.pending.requestId);if(!o||s.selectedId!==s.pending.requestId||o.archived||o.text!==s.pending.text||o.route!==s.pending.route||o.phase!==s.pending.phase)throw Error('Objetivo selecionado inconsistente.')}
 else if(s.selectedId!=null)throw Error('Seleção sem objetivo ativo.')
 if(s.objectives.some(x=>BUSY.has(x.phase)&&x.requestId!==s.selectedId))throw Error('Operação ativa fora da seleção; reconcilie antes de prosseguir.')
 receipts(s);return s
}
function sync(s){
 if(s.objectivesVersion!==1||!Array.isArray(s.objectives))normalize(s)
 if(s.pending)upsertActive(s)
 receipts(s)
 if(!s.pending&&s.selectedId!=null){
  const o=s.objectives.find(x=>x.requestId===s.selectedId)
  if(!o||!TERMINAL.has(o.phase))throw Error('Objetivo ativo não pode desaparecer sem decisão ou recibo.')
  s.selectedId=null
 }
 if(s.objectives.length>MAX_OBJECTIVES||s.objectives.some(x=>BUSY.has(x.phase)&&x.requestId!==s.selectedId))throw Error('Fila inválida; nenhuma operação será iniciada.')
 return s
}
function add(s,{requestId,route:kind,text,at}){
 sync(s)
 if(!id(requestId)||!route(kind)||typeof text!=='string'||!text.trim()||text.length>4000||!Number.isFinite(at))throw Error('Pedido inválido.')
 const existing=s.objectives.find(o=>o.requestId===requestId);if(existing&&(existing.route!==kind||existing.text!==text))throw Error('ID de objetivo reutilizado com outro pedido.');
 const duplicate=existing||s.objectives.find(o=>OPEN.has(o.phase)&&o.route===kind&&key(o.text)===key(text))
 if(duplicate)return {duplicate:true,objective:duplicate,selected:s.selectedId===duplicate.requestId}
 if(s.objectives.length>=MAX_OBJECTIVES)throw Error('Limite de objetivos atingido; nenhum histórico ou pedido foi removido.')
 const o={requestId,route:kind,text,phase:'prepared',at,updatedAt:at,archived:false,lastReceipt:null,receiptHistory:[]}
 const hasQueued=queued(s).length>0;s.objectives.push(o)
 if(!s.pending&&!hasQueued){s.pending={requestId,route:kind,text,phase:'prepared',at};s.selectedId=requestId;upsertActive(s)}
 return {duplicate:false,objective:s.objectives.find(x=>x.requestId===requestId),selected:s.selectedId===requestId}
}
function select(s,requestId,{resume=false}={}){
 sync(s);const o=s.objectives.find(x=>x.requestId===requestId)
 if(!o||!OPEN.has(o.phase))throw Error('Objetivo inexistente ou já encerrado; não pode ser executado novamente.')
 if(o.archived&&!resume)throw Error('Objetivo arquivado: use Retomar explicitamente.')
 if(s.selectedId===requestId&&!o.archived)return {already:true,objective:o}
 if(s.pending&&BUSY.has(s.pending.phase)||BUSY.has(o.phase))throw Error('Operação ou execução incerta em andamento. Não é possível trocar o objetivo.')
 o.archived=false;delete o.archivedAt;o.selectedAt=Date.now()
 const {archived,archivedAt,updatedAt,lastReceipt,receiptHistory,selectedAt,...p}=clone(o);s.pending=p;s.selectedId=requestId;upsertActive(s)
 return {already:false,objective:s.objectives.find(x=>x.requestId===requestId)}
}
function archive(s,requestId){
 sync(s);const o=s.objectives.find(x=>x.requestId===requestId)
 if(!o)throw Error('Objetivo não localizado.')
 if(s.pending&&BUSY.has(s.pending.phase)||BUSY.has(o.phase))throw Error('Operação nativa em andamento ou incerta; não arquive até reconciliar.')
 if(o.archived)return {already:true,objective:o}
 o.archived=true;o.archivedAt=Date.now();o.updatedAt=o.archivedAt
 if(s.selectedId===requestId){s.pending=null;s.selectedId=null}
 return {already:false,objective:o}
}
function cancel(s){
 sync(s);if(!s.pending)return null
 if(BUSY.has(s.pending.phase))throw Error('Operação em andamento ou execução incerta.')
 const o=s.objectives.find(x=>x.requestId===s.selectedId);if(!o)throw Error('Objetivo não localizado.')
 o.phase='cancelled';o.updatedAt=Date.now();s.pending=null;s.selectedId=null
 return o
}
function queued(s){return s.objectives.filter(o=>OPEN.has(o.phase)&&!o.archived&&o.requestId!==s.selectedId)}
function summary(s){return s.objectives.map(o=>({requestId:o.requestId,route:o.route,text:o.text,phase:o.phase,statusLabel:label(o.phase),archived:!!o.archived,selected:s.selectedId===o.requestId,open:OPEN.has(o.phase),busy:BUSY.has(o.phase),at:o.at,updatedAt:o.updatedAt||o.at,lastReceipt:o.lastReceipt||null,receiptCount:o.receiptHistory?.length||0,recentReceipts:(o.receiptHistory||[]).slice(-3),handoffId:o.handoffId||null,clarificationCount:Array.isArray(o.missingFields)?o.missingFields.length:0}))}
function publicConversation(s){return {...s,objectives:summary(s),queuedCount:queued(s).length}}
module.exports={normalize,sync,add,select,archive,cancel,queued,summary,publicConversation,label,OPEN,BUSY,TERMINAL,MAX_OBJECTIVES,MAX_BYTES}
