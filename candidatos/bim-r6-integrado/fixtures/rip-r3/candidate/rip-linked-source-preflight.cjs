'use strict';
// Read-only preflight, no dispatch/registration/write. Native links and source verifier are authoritative.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const L=require('./rip-project-links.cjs'),A=require('./admissao-bim.cjs');
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
const ID=/^local-[a-f0-9]{64}$/,HEX=/^[a-f0-9]{64}$/,RECEIPT=/^source-[a-f0-9]{64}$/;
const key=x=>typeof x==='string'&&p.isAbsolute(x)?p.resolve(x).toLowerCase():'';
function inside(parent,child){const a=key(parent),b=key(child);if(!a||!b)return false;const r=p.relative(a,b);return !r||(!r.startsWith('..'+p.sep)&&r!=='..'&&!p.isAbsolute(r))}
const result=(state,reason,missingFields=[],extra={})=>({schema:'rip.linked-source-preflight/1',state,reason,missingFields,allowed:state==='legacy_unlinked'||state==='git_snapshot_verified',executionConfirmed:false,objectiveComplete:false,...extra});
function inspect({profile,projectId,nativeRoot}){
 try{
  if(!key(profile)||!key(nativeRoot))return result('invalid_scope','Raiz ou perfil nativo inválido.');
  // Profile and link identity are supplied by trusted main, never a text/model.
  const links=L.load(profile);
  const admissions=A.events(profile);
  if(admissions.some(e=>e.admission?.project_id===projectId||inside(e.root,nativeRoot)))
   return result('review_hold','Ficha BIM de revisão permanece retida. Não é fonte de desenvolvimento.');
  // Refuse orphaned review directories even if a ledger entry became invalid.
  const reviewParent=p.join(profile,'Projetos');
  if(inside(reviewParent,nativeRoot)){
   const seg=p.relative(reviewParent,nativeRoot).split(p.sep)[0];
   if(seg&&fs.existsSync(p.join(reviewParent,seg,'RIP-ESTUDO','01-FICHA-BIM.json')))
    return result('review_hold','Ficha BIM de revisão presente. Selecione a fonte independente autorizada.');
  }
  for(const l of Object.values(links)){
   if((l.sourceRevisionCandidates||[]).some(x=>x.status==='candidate_review_only'&&inside(x.sourceRoot,nativeRoot)))return result('candidate_review_only','Fonte candidata registrada para revisão, não execução.');
   if((l.sourceRevisions||[]).some(x=>inside(x.previousSource?.root,nativeRoot)))return result('historical_source_only','Fonte histórica preservada, nunca é a base executável corrente.');
  }
  const selected=ID.test(projectId||'')?links[projectId]:null;
  if(selected?.liveSourceAttestation){
   const st=require('./rip-live-source-attestation.cjs').status(profile,projectId);
   return result(st.state,'Atestação lógica de base somente para revisão; não autoriza Planejar/Fazer nem promoção.',[],{baseReceiptId:st.receiptId,baseManifestSha:st.manifestSha});
  }
  const containing=Object.entries(links).filter(([,l])=>inside(l?.source?.root,nativeRoot)||inside(l?.installation,nativeRoot));
  if(!selected){
   if(containing.length)return result('select_canonical_project','Selecione a identidade canônica registrada, nunca a pasta vinculada por fora.');
   return result('legacy_unlinked','Fluxo anterior sem vínculo de fonte; não confere aprovação funcional.');
  }
  if(containing.some(([id])=>id!==projectId))return result('source_identity_conflict','Raiz pertence a outro vínculo.');
  if(selected.projectId!==projectId||!RECEIPT.test(selected.receiptId||'')||!HEX.test(selected.source?.manifestSha||'')||!L.same(nativeRoot,selected.source.root))
   return result('source_identity_conflict','Raiz/recibo do vínculo diverge da seleção canônica.');
  const fresh=L.sourceInfo(selected.source.root),info={projectId,sourceReceiptId:selected.receiptId,sourceManifestSha:selected.source.manifestSha,kind:selected.source.kind};
  if(fresh.manifestSha!==selected.source.manifestSha||fresh.kind!==selected.source.kind||fresh.manifestName!==selected.source.manifestName||fresh.files!==selected.source.files||fresh.bytes!==selected.source.bytes||fresh.code!==selected.source.code)
   return result('source_snapshot_changed','Snapshot diverge do manifesto e recibo registrados. Revalidação/revisão explícita de fonte obrigatória.',[],info);
  if(fresh.kind!=='local-independent-source'){
   if(fresh.repository!==selected.source.repository||fresh.commit!==selected.source.commit)
    return result('source_snapshot_changed','Identidade Git diverge do vínculo.',[],info);
   // Git analysis snapshots have no current-install byte-equivalence claim.
   return result('git_snapshot_verified','Snapshot Git verificado; equivalência com instalação não atestada.',[],info);
  }
  try{const proof=L.verifyLocalOrigin({root:selected.installation},fresh);
   if(!proof||proof.legacyApproval!==false||proof.receiptSha!==selected.originProof?.receiptSha||proof.files!==selected.originProof?.files)
    return result('needs_source_revision','Recibo de origem não corresponde à instalação atual.',[],info);
  }catch{return result('needs_source_revision','A fonte vinculada não representa os bytes atuais da instalação. Reassociação de nova revisão precisa de autorização.',[
   'Snapshot da revisão atual de fonte independente, manifesto, hashes e recibo de origem',
   'Nova associação canônica autorizada; revisão anterior e HOLD preservados'
  ],info)}
  return result('source_current','Fonte independente e recibo de origem coincidem com a instalação.',[],info);
 }catch{return result('source_unverified','Não foi possível verificar integralmente o vínculo e as fontes. Nenhuma execução autorizada.',[
  'Verificar raiz registrada e manifesto completo de fontes',
  'Conciliar divergências antes de prosseguir'
 ])}
}
const digestObjective=t=>typeof t==='string'&&t.trim()&&t.length<=4000?sha(t.trim()):null;
const boundedId=x=>typeof x==='string'&&/^[a-z0-9][a-z0-9-]{1,63}$/.test(x);
const KINDS=new Set(['ui','functional','timing','integrity','checkpoint','visual']);
const OPS=new Set(['eq','min','max','bool']);
function validCriterion(c){
 if(!c||!boundedId(c.id)||!KINDS.has(c.kind)||!boundedId(c.metric)||!boundedId(c.artifactKind)||!OPS.has(c.op))return false;
 if(c.op==='bool')return typeof c.expected==='boolean';
 if(c.op==='eq')return typeof c.expected==='boolean'||typeof c.expected==='string'&&c.expected.length<=200||typeof c.expected==='number'&&Number.isFinite(c.expected);
 return typeof c.expected==='number'&&Number.isFinite(c.expected);
}
function contractValid(contract,pre,objective){
 if(contract?.schema!=='rip.acceptance-contract/1'||!ID.test(contract.projectId||'')||!RECEIPT.test(contract.sourceReceiptId||'')||!HEX.test(contract.sourceManifestSha||'')||contract.projectId!==pre.projectId||contract.sourceReceiptId!==pre.sourceReceiptId||contract.sourceManifestSha!==pre.sourceManifestSha||!HEX.test(contract.objectiveSha||'')||contract.objectiveSha!==digestObjective(objective)||!boundedId(contract.providerId)||!Array.isArray(contract.criteria)||contract.criteria.length<1||contract.criteria.length>32||!contract.criteria.every(validCriterion)||new Set(contract.criteria.map(c=>c.id)).size!==contract.criteria.length)return false;
 return true;
}
// No production provider is registered by this candidate. The renderer cannot register one.
function assess({profile,projectId,nativeRoot,objective,criteriaContract}){
 const pre=inspect({profile,projectId,nativeRoot});
 if(pre.state!=='source_current')return pre;
 const base={projectId:pre.projectId,sourceReceiptId:pre.sourceReceiptId,sourceManifestSha:pre.sourceManifestSha,kind:pre.kind};
 if(!contractValid(criteriaContract,pre,objective))return result('criteria_required','Fonte atual confirmada, mas faltam critérios de aceitação verificáveis desta tarefa.',[
   'Critérios ID, métrica, limiar/resultado esperado e tipo de artefato de prova',
   'Contrato vinculado ao objetivo, projeto e manifesto atual',
   'Provedor nativo independente e confiável para as provas, autorizado fora do renderer'
 ],base);
 return result('provider_unavailable','Contrato apresentado, mas não há provedor de evidência autorizado e registrado neste candidato. Não aprovo a execução.',[
   'Registrar e homologar provedor nativo independente do executor para estes critérios',
   'Validar recibos/provas vinculados à revisão e ao candidato; nenhum ok genérico será aceito'
 ],base);
}
function abstain(q,pre){return {geral:false,raiz:q.nativeRoot,texto:q.objective,pode:false,itens:[],clarificationRequired:true,missingFields:[pre.reason,...pre.missingFields].slice(0,10),resumo:pre.reason,recusa:pre.reason,sourcePreflight:pre,executionConfirmed:false,objectiveComplete:false}}
function requireReady(q){const pre=assess(q);if(!pre.allowed)throw Error(pre.reason+' '+pre.missingFields.join('; '));return pre}
function matches(op,observed,expected){
 if(op==='bool')return typeof observed==='boolean'&&observed===expected;
 if(op==='eq')return typeof observed===typeof expected&&observed===expected;
 if(typeof observed!=='number'||!Number.isFinite(observed))return false;
 return op==='min'?observed>=expected:observed<=expected;
}
/** Pure proof gate for a future pinned provider. readVerified is trusted native-code adapter, not renderer/model.
 * This does NOT grant execution or promote. No production caller/provider is installed by this candidate.
 */
function verifyCriteria({contract,pre,objective,candidateSha,receiptIds,readVerified}){
 if(!contractValid(contract,pre,objective)||pre.state!=='source_current'||!HEX.test(candidateSha||'')||
 !Array.isArray(receiptIds)||receiptIds.length!==contract.criteria.length||new Set(receiptIds).size!==receiptIds.length||typeof readVerified!=='function')
 return {state:'criteria_unverified',verified:false,objectiveComplete:false,executionConfirmed:false};
 try{
  const byId=new Map();
  for(const id of receiptIds){
   if(!HEX.test(id))throw Error('receipt id');
   const r=readVerified(id,contract.providerId);
   if(!r||r.schema!=='rip.criterion-evidence/1'||r.receiptId!==id||r.providerId!==contract.providerId||
    r.projectId!==pre.projectId||r.sourceReceiptId!==pre.sourceReceiptId||r.sourceManifestSha!==pre.sourceManifestSha||
    r.objectiveSha!==contract.objectiveSha||r.candidateSha!==candidateSha||!HEX.test(r.artifactSha||'')||!boundedId(r.criterionId)||byId.has(r.criterionId))
    throw Error('evidence binding');
   byId.set(r.criterionId,r)
  }
  const missing=[];
  for(const c of contract.criteria){
   const r=byId.get(c.id);
   if(!r||r.kind!==c.kind||r.metric!==c.metric||r.artifactKind!==c.artifactKind||!matches(c.op,r.observed,c.expected))missing.push(c.id);
  }
  return {state:missing.length?'criteria_failed':'criteria_verified_candidate',verified:!missing.length,missing,objectiveComplete:false,executionConfirmed:false};
 }catch{return {state:'criteria_unverified',verified:false,objectiveComplete:false,executionConfirmed:false}}
}
module.exports={inspect,assess,abstain,requireReady,contractValid,verifyCriteria,digestObjective};
