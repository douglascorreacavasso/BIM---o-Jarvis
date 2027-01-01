'use strict';
// Native logical source-only evidence, never a release receipt, source snapshot or permission to execute.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),L=require('./rip-project-links.cjs'),A=require('./rip-relocation-authority.cjs'),F=require('./rip-relocation-fence.cjs'),R=require('./rip-source-revision.cjs'),Q=require('./rip-objective-queue.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),hash=x=>sha(JSON.stringify(x)),ok=(x,m)=>{if(!x)throw Error(m)};
const SCOPE=Object.freeze(['app.py','engine.py','eco_documental.py','espelho_angular.py','feedback.py','gemeo_visual.py','media_engines.py','neurona_adaptativa.py','trilha_quadros.py','upstream_visual.py','trecho_visual.py','progress_ui.py','window_shell.py','vizi_icon.py','rank_order.py','neural_evidence.py','neural_evidence_r2.py','neurona_010.py','neurona_011.py','vigia_010.py','vigia_011.py','rank-pins.json'].sort());
const P=require('./rip-vizi-live-source-policy.cjs');
const BASE_SCHEMA='rip.live-source-attestation/1',MANIFEST_SCHEMA='rip.live-source-manifest/1';
const rel=(a,b)=>p.relative(p.resolve(a).toLowerCase(),p.resolve(b).toLowerCase()),inside=(a,b)=>{const r=rel(a,b);return !p.isAbsolute(r)&&r!=='..'&&!r.startsWith('..'+p.sep)};
function canonical(root){const st=fs.lstatSync(root);ok(p.isAbsolute(root)&&st.isDirectory()&&!st.isSymbolicLink()&&L.same(fs.realpathSync(root),root),'Raiz inválida/redirecionada');return p.resolve(root)}
function bytes(f,max=8e6){const a=fs.lstatSync(f);ok(a.isFile()&&!a.isSymbolicLink()&&a.nlink===1&&a.size<=max&&L.same(fs.realpathSync(f),f),'Arquivo inválido/redirecionado');const b=fs.readFileSync(f),z=fs.lstatSync(f);ok(a.ino===z.ino&&a.size===z.size&&a.mtimeMs===z.mtimeMs&&b.length===z.size,'Arquivo mudou durante leitura');return b}
function json(file,max=4e6){return JSON.parse(bytes(file,max).toString('utf8'))}
function current(profile,id){
 const f=p.join(canonical(profile),'project-source-links-v1.json'),b=bytes(f,4e6),r=JSON.parse(b);
 ok(r.schema==='rip.project-source-links/1'&&r.links&&typeof r.links==='object'&&!Array.isArray(r.links),'Registro nativo inválido');
 const l=r.links[id];ok(l?.projectId===id&&l?.source?.kind==='local-independent-source'&&l.originProof?.legacyApproval===false,'Identidade limpa vinculada obrigatória');
 const installation=canonical(l.installation);ok(id===P.policy().projectId&&id==='local-'+sha(installation.toLowerCase())&&p.basename(installation).toLowerCase()==='megavisi-fontelimpa','Escopo limitado à identidade limpa MegaVisi');
 const historical=L.sourceInfo(l.source.root);ok(historical.manifestSha===l.source.manifestSha&&l.receiptId==='source-'+hash([id,historical.root,historical.manifestSha]),'Fonte histórica não comprovada');
 return {f,r,l,installation,history:historical,registrySha:sha(b)};
}
function manifest(s){
 // Fixed approved source-only allowlist. No directory walk, weights, images, db, credentials, model state or exe.
 const files=SCOPE.map(name=>{const b=bytes(p.join(s.installation,name));return {path:name,size_bytes:b.length,sha256:sha(b)}});
 const expected=P.policy();ok(expected.projectId===s.l.projectId&&hash([...expected.files].sort((a,b)=>a.path<b.path?-1:a.path>b.path?1:0))===hash(files),'Fonte atual divergiu do inventário de 22 arquivos autorizado');
 return {schema:MANIFEST_SCHEMA,projectId:s.l.projectId,baseLabel:expected.baseLabel,scope:'installed_source_only',paths:files,source_bytes:files.reduce((a,b)=>a+b.size_bytes,0)};
}
function proof(s){const m=manifest(s),manifestSha=hash(m);return {manifest:m,manifestSha,receiptId:'attested-'+hash([s.l.projectId,s.installation,manifestSha,s.l.receiptId])}}
function status(profile,id){
 try{const s=current(profile,id),prior=s.l.liveSourceAttestation;if(!prior)return {state:'not_attested',executionConfirmed:false,objectiveComplete:false};
 let a;try{a=proof(s)}catch{return {state:'base_attestation_stale',receiptId:prior.receiptId,manifestSha:prior.manifestSha,executionConfirmed:false,objectiveComplete:false,allowed:false}};const same=prior.schema===BASE_SCHEMA&&prior.projectId===id&&L.same(prior.root,s.installation)&&/^[a-f0-9]{64}$/.test(prior.authorityDigest||'')&&prior.objectiveComplete===false&&prior.scope==='source_only_review_only'&&prior.originSourceReceiptId===s.l.receiptId&&prior.manifestSha===a.manifestSha&&prior.receiptId===a.receiptId&&hash(prior.manifest)===a.manifestSha&&prior.legacyApproval===false&&prior.productionPromotion===false&&prior.executionConfirmed===false;
 return {state:same?'base_attested_review_only':'base_attestation_stale',receiptId:prior.receiptId,manifestSha:prior.manifestSha,executionConfirmed:false,objectiveComplete:false,allowed:false};
 }catch{return {state:'base_attestation_unverified',executionConfirmed:false,objectiveComplete:false,allowed:false}}
}
function selected(profile,id){const f=p.join(profile,'project-dialogue-v1',sha(id)+'.json'),q=Q.normalize(json(f,Q.MAX_BYTES)),o=q.pending;ok(q.schema==='rip.project-dialogue/1'&&q.projectId===id&&q.selectedId===o?.requestId&&o?.route==='improve'&&o.phase==='prepared','Selecione um novo pedido de melhoria ainda não planejado');return {requestId:o.requestId,objectiveSha:sha(o.text)}}
function reviewSha(profile){const f=p.join(profile,'project-review-associations-v1.json');return fs.existsSync(f)?sha(bytes(f,4e6)):null}
function workRoot(local,history){const a=canonical(local),w=canonical(p.dirname(history.root));ok(!L.same(a,w)&&inside(a,w)&&p.basename(w).toLowerCase()==='fontes-de-trabalho','Área de trabalho nativa inválida');return w}
function matchingCandidate(s,root,ref,a,local){
 const w=workRoot(local,s.history);root=canonical(root);ok(!L.same(root,w)&&inside(w,root)&&!inside(s.installation,root)&&!inside(root,s.installation)&&!inside(s.history.root,root)&&!inside(root,s.history.root),'Candidato precisa ser pasta independente na área de trabalho já autorizada');
 for(const [id,l] of Object.entries(s.r.links)){if(id===s.l.projectId)continue;for(const q of [l.installation,l.source?.root,...(l.sourceRevisionCandidates||[]).map(x=>x.sourceRoot)])if(q&&p.isAbsolute(q))ok(!inside(root,q)&&!inside(q,root),'Candidato conflita com outra identidade')}
 for(const old of [...(s.l.sourceRevisions||[]).map(x=>x.previousSource?.root),...(s.l.sourceRevisionCandidates||[]).map(x=>x.sourceRoot)])if(old&&p.isAbsolute(old)&&!L.same(old,root))ok(!inside(root,old)&&!inside(old,root),'Raiz sobrepõe histórico de revisão');
 const v=R.inspectCandidate(root,{id:s.l.projectId,baseReceipt:a.receiptId,baseManifest:a.manifestSha,requestId:ref.requestId,objectiveSha:ref.objectiveSha});
 const m=json(p.join(root,'MANIFEST-REVISAO-CANDIDATA.json'),2e6);
 ok(v.files===SCOPE.length&&hash(m.files.map(x=>x.path).sort())===hash(SCOPE),'Candidato deve conter somente as mesmas 22 fontes autorizadas');
 return v;
}
function preview({profile,local,native,id,kind,root,ref}){
 const s=current(profile,id),a=proof(s),prior=s.l.liveSourceAttestation;
 const details={projectId:id,kind:kind==='attest'?'baseline':'candidate',priorReceiptId:s.l.receiptId,priorManifestSha:s.l.source.manifestSha,registrySha:s.registrySha,oldRoot:s.history.root,newRoot:root,...(ref?{requestRef:ref}:{})};
 const g=A.revisionAuthority({profile,local,native},details);ok(g.clear===true,'Autoridade/fila anterior não reconciliada');
 let v=null;
 if(kind==='attest')ok(L.same(canonical(root),s.installation),'Selecione somente a instalação limpa já registrada');
 else {
  ok(status(profile,id).state==='base_attested_review_only','Atestação de fonte atual ausente/desatualizada');
  v=matchingCandidate(s,root,ref,a,local);
 }
 const cert={kind,id,sourceProof:a,candidate:v,requestRef:ref,authorityDigest:g.digest,registrySha:s.registrySha,reviewSha:reviewSha(profile),root};
 return {s,a,prior,v,cert,digest:hash(cert)};
}
async function run({profile,local,native,win,dialog,perguntar,id,kind,exclusiveHeld}){
 ok(exclusiveHeld===true&&F.status().pending===0,'Exclusividade nativa exigida');
 const s=current(profile,id),c=await native.resolveRegisteredProject(id);ok(c?.id===id&&c.local&&L.same(c.root,s.history.root),'Projeto independente canônico obrigatório');
 const ref=kind==='candidate'?selected(profile,id):null,defaultPath=kind==='attest'?s.installation:workRoot(local,s.history);
 const r=await dialog.showOpenDialog(win,{title:kind==='attest'?'Escolher a instalação limpa para atestar 22 fontes':'Escolher fonte candidata para revisão somente',defaultPath,properties:['openDirectory']});
 if(r.canceled||!r.filePaths?.[0])return {state:'cancelled',executionConfirmed:false,objectiveComplete:false};
 const root=r.filePaths[0],args={profile,local,native,id,kind,root,ref},a=preview(args);
 if(kind==='attest'&&status(profile,id).state==='base_attested_review_only')return {state:'already_attested',receiptId:a.a.receiptId,executionConfirmed:false,objectiveComplete:false};
 if(kind==='candidate'){
  const prior=(a.s.l.sourceRevisionCandidates||[]).find(x=>x.baseReceiptId===a.a.receiptId&&x.manifestSha===a.v.manifestSha&&L.same(x.sourceRoot,root));
  if(prior)return {state:'already_candidate',receiptId:prior.receiptId,executionConfirmed:false,objectiveComplete:false};
  ok(!(a.s.l.sourceRevisionCandidates||[]).some(x=>L.same(x.sourceRoot,root)),'Uma outra revisão já existe nesta raiz; preservar histórico');
 }
 const desc=kind==='attest'?'Atestar base instalada atual, somente fontes?':'Admitir candidato para revisão dessa base atestada?';
 const detail='Projeto: '+id+'\nRaiz: '+root+'\nManifesto lógico de base: '+a.a.manifestSha+'\n'+(a.v?'Manifesto candidato: '+a.v.manifestSha+'\n':'')+'22 arquivos autorizados:\n'+SCOPE.join(', ')+'\nNão copia a base, não cria recibo de lançamento, não lê pesos nem dados. Não instala, não executa, não promove nada. HOLD legado preservado.';
 if((await perguntar(win,{type:'question',buttons:['Cancelar','Confirmar somente evidência de fonte'],defaultId:0,cancelId:0,message:desc,detail})).response!==1)return {state:'cancelled',executionConfirmed:false,objectiveComplete:false};
 let fd,tmp,committed=false;const lock=a.s.f+'.lock';
 try{
  fd=fs.openSync(lock,'wx');const b=preview(args);ok(b.digest===a.digest,'Fonte, autoridade ou registro mudou durante confirmação');
  const l=b.s.r.links[id];let receiptId,state;
  if(kind==='attest'){
   const event={schema:BASE_SCHEMA,projectId:id,originSourceReceiptId:l.receiptId,root:b.s.installation,manifest:b.a.manifest,manifestSha:b.a.manifestSha,receiptId:b.a.receiptId,scope:'source_only_review_only',legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false,at:Date.now(),authorityDigest:b.cert.authorityDigest};
   const history=[...(l.liveSourceAttestations||[]),...(l.liveSourceAttestation?[l.liveSourceAttestation]:[])];ok(history.length<32,'Histórico de atestações cheio; reconciliar');
   b.s.r.links[id]={...l,liveSourceAttestation:event,liveSourceAttestations:history};receiptId=event.receiptId;state='base_attested_review_only';
  }else{
   const v=b.v,event={schema:'rip.source-candidate-admission/1',projectId:id,baseReceiptId:b.a.receiptId,baseManifestSha:b.a.manifestSha,baseKind:'live_attested_source_only',manifestSha:v.manifestSha,sourceRoot:v.root,files:v.files,bytes:v.bytes,requestId:ref.requestId,objectiveSha:ref.objectiveSha,evidenceRefs:v.evidenceRefs,receiptId:'candidate-'+hash([id,b.a.receiptId,v.manifestSha,v.root]),at:Date.now(),authorityDigest:b.cert.authorityDigest,status:'candidate_review_only',legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false};
   ok((l.sourceRevisionCandidates||[]).length<32,'Histórico de candidatos cheio');b.s.r.links[id]={...l,sourceRevisionCandidates:[...(l.sourceRevisionCandidates||[]),event]};receiptId=event.receiptId;state='candidate_revision_registered';
  }
  tmp=b.s.f+'.'+crypto.randomUUID()+'.tmp';const out=fs.openSync(tmp,'wx');try{fs.writeFileSync(out,JSON.stringify(b.s.r,null,2));fs.fsyncSync(out)}finally{fs.closeSync(out)}
  ok(sha(bytes(b.s.f,4e6))===b.s.registrySha,'CAS divergiu');fs.renameSync(tmp,b.s.f);tmp=null;committed=true;
  const after=current(profile,id),newProof=proof(after);ok(newProof.manifestSha===b.a.manifestSha&&reviewSha(profile)===a.cert.reviewSha&&status(profile,id).state==='base_attested_review_only','Registro exige reconciliação');
  if(kind==='candidate')ok(after.l.sourceRevisionCandidates.at(-1).receiptId===receiptId&&matchingCandidate(after,root,ref,newProof,local).manifestSha===b.v.manifestSha,'Candidato mudou');
  return {state,receiptId,manifestSha:kind==='attest'?b.a.manifestSha:b.v.manifestSha,projectId:id,legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false};
 }catch(e){if(committed)return {state:'registration_uncertain',projectId:id,executionConfirmed:false,objectiveComplete:false};throw e}
 finally{if(tmp&&fs.existsSync(tmp))fs.unlinkSync(tmp);if(fd!==undefined){fs.closeSync(fd);fs.unlinkSync(lock)}}
}
module.exports={run,status,SCOPE};
