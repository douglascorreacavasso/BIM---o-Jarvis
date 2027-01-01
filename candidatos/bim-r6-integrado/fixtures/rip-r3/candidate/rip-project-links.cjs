'use strict'
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const sha=(x,alg='sha256')=>crypto.createHash(alg).update(x).digest('hex');
const key=v=>typeof v==='string'&&p.isAbsolute(v)?p.resolve(v).toLowerCase():'';
const same=(a,b)=>!!key(a)&&key(a)===key(b);
const safeRoot=root=>{if(!key(root))throw Error('Raiz absoluta obrigatória.');const st=fs.lstatSync(root);if(!st.isDirectory()||st.isSymbolicLink()||!same(fs.realpathSync(root),root))throw Error('Pasta inválida ou redirecionada.');return p.resolve(root)};
const read=(f,max=2e6)=>{const s=fs.lstatSync(f);if(!s.isFile()||s.isSymbolicLink()||s.size>max||!same(fs.realpathSync(f),f))throw Error('Registro inválido.');return JSON.parse(fs.readFileSync(f,'utf8').replace(/^\uFEFF/,''))};
const registry=dir=>p.join(dir,'project-source-links-v1.json');
const id=v=>typeof v==='string'&&/^local-[a-f0-9]{64}$/.test(v);
function load(dir){const f=registry(dir);if(!fs.existsSync(f))return {};const r=read(f);if(r.schema!=='rip.project-source-links/1'||!r.links||Array.isArray(r.links)||typeof r.links!=='object')throw Error('Registro de vínculos inválido, preservado.');return r.links}
function parentFor(c,rows){
 if(!c.local||!c.root||!c.objetivo)return null;
 try{
  safeRoot(c.root);
  if(fs.existsSync(p.join(c.root,'RIP-ESTUDO','01-FICHA-BIM.json')))return null;
  const f=p.join(c.root,'RIP-ESTUDO','01-FICHA-TAREFA.json'),r=read(f).entries;
  if(!Array.isArray(r)||r.length!==1)return null;
  const t=r[0];if(t.id!==c.objetivo||t.tipo!=='melhoria_de_software'||!t.origem_codigo||same(c.root,t.origem_codigo))return null;
  const candidates=rows.filter(x=>x.local&&!x.objetivo&&same(x.root,t.origem_codigo));
  if(candidates.length!==1)return null;
  safeRoot(candidates[0].root);
  return candidates[0].id;
 }catch{return null}
}
function decorate(rows){return rows.map(c=>({...c,canonicalProjectId:parentFor(c,rows)||c.id}))}
function sourceInfo(root){
 root=safeRoot(root);const names=['MANIFEST-GIT-ORIGEM.json','MANIFEST-ORIGEM.json'].filter(n=>fs.existsSync(p.join(root,n)));if(names.length!==1)throw Error('Escolha uma única declaração de origem.');const manifestName=names[0],mf=p.join(root,manifestName),m=read(mf,4e6),local=m.schema==='rip.authorized-source-snapshot/1';
 if((local?(manifestName!=='MANIFEST-ORIGEM.json'||m.origin?.kind!=='local-independent-source'||m.origin.scope!=='source_only'||m.origin.legacy_hold_unchanged!=null&&m.origin.legacy_hold_unchanged!==true||typeof m.origin.label!=='string'||m.origin.label.length>100||!m.origin.label.trim()||!/^[A-Za-z0-9_-]+\.json$/.test(m.origin.receipt_file||'')||!/^[a-f0-9]{64}$/.test(m.origin.receipt_sha256||'')):(manifestName!=='MANIFEST-GIT-ORIGEM.json'||!/^[a-z][a-z0-9-]*-analysis-source-snapshot\/1$/.test(m.schema||'')||! /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(m.repository||'')||!/^[a-f0-9]{40}$/.test(m.canonical_commit||'')))||!Array.isArray(m.sources)||m.sources.length!==m.source_count||!m.sources.length||m.sources.length>5000)throw Error('Manifesto de fonte não reconhecido.');
 let bytes=0,code=0;const seen=new Set();
 for(const s of m.sources){const rel=s.path;if(typeof rel!=='string'||rel.includes('\\')||rel.includes(':')||rel.startsWith('/')||rel.split('/').some(a=>!a||a==='.'||a==='..')||seen.has(rel.toLowerCase())||!Number.isSafeInteger(s.size_bytes)||s.size_bytes<0||s.size_bytes>8e6||!/^[a-f0-9]{64}$/.test(s.sha256||'')||(!local&&!/^[a-f0-9]{40}$/.test(s.git_blob_sha1||''))||(local&&!/\.(?:py|js|cjs|mjs|ts|tsx|jsx|html|css|cs|java|cpp|go|rs|md|txt|json|toml|yml|yaml)$/i.test(rel)))throw Error('Entrada de fonte inválida.');
  seen.add(rel.toLowerCase());const f=p.join(root,...rel.split('/')),st=fs.lstatSync(f);if(!st.isFile()||st.isSymbolicLink()||!same(fs.realpathSync(f),f)||st.size!==s.size_bytes)throw Error('Fonte divergente: '+rel);
  bytes+=st.size;if(bytes>50e6)throw Error('Manifesto excede limite de análise.');
  const b=fs.readFileSync(f);if(sha(b)!==s.sha256||(!local&&sha(Buffer.concat([Buffer.from('blob '+b.length+'\0'),b]),'sha1')!==s.git_blob_sha1))throw Error('Hash de fonte divergente: '+rel);
  if(/\.(?:js|cjs|mjs|py|ts|tsx|jsx|html|cs|java|cpp|go|rs)$/i.test(rel))code++;
 }
 if(!code||m.source_bytes!==bytes)throw Error('Manifesto não contém código ou total divergente.');
 const docs=m.analysis_documents||[];if(!Array.isArray(docs)||docs.length>50)throw Error('Documentos anexos inválidos.');
 for(const x of docs){const rel=x.path;if(typeof rel!=='string'||rel.includes('\\')||rel.includes(':')||rel.startsWith('/')||rel.split('/').some(a=>!a||a==='.'||a==='..')||seen.has(rel.toLowerCase())||!Number.isSafeInteger(x.size_bytes)||x.size_bytes<0||x.size_bytes>2e6||!/^[a-f0-9]{64}$/.test(x.sha256||''))throw Error('Documento anexo inválido.');const f=p.join(root,...rel.split('/')),st=fs.lstatSync(f);if(!st.isFile()||st.isSymbolicLink()||!same(fs.realpathSync(f),f)||st.size!==x.size_bytes||sha(fs.readFileSync(f))!==x.sha256)throw Error('Documento anexo divergente: '+rel);seen.add(rel.toLowerCase())}
 seen.add(manifestName.toLowerCase());
 let count=0;const walk=(dir,rel='')=>{for(const e of fs.readdirSync(dir,{withFileTypes:true})){if(++count>10000)throw Error('Snapshot contém itens demais.');const name=rel+e.name,f=p.join(dir,e.name);if(e.isSymbolicLink()||!same(fs.realpathSync(f),f))throw Error('Snapshot contém redirecionamento.');if(e.isDirectory())walk(f,name+'/');else if(!e.isFile()||!seen.has(name.toLowerCase()))throw Error('Arquivo fora do manifesto: '+name)}};
 walk(root);
 return {root,manifestName,kind:local?'local-independent-source':'git-snapshot',...(local?{origin:m.origin}:{repository:m.repository,commit:m.canonical_commit}),manifestSha:sha(fs.readFileSync(mf)),files:m.sources.length,bytes,code};
}
function verifyLocalOrigin(c,info){
 if(info.kind!=='local-independent-source')return null;
 const root=safeRoot(c.root),receipt=p.join(root,info.origin.receipt_file),r=read(receipt,2e6),records=r.arquivos||r.files;
 if(sha(fs.readFileSync(receipt))!==info.origin.receipt_sha256||!Array.isArray(records)||records.length!==info.files)throw Error('Recibo da instalação fonte independente não corresponde ao manifesto.');
 const m=read(p.join(info.root,info.manifestName),4e6),declared=new Map(records.map(x=>[x.arquivo||x.path,x]));
 if(declared.size!==info.files)throw Error('Recibo de origem com arquivos repetidos.');
 for(const f of m.sources){const dest=p.join(root,...f.path.split('/')),a=declared.get(f.path),st=fs.lstatSync(dest);if(!a||String(a.sha256).toLowerCase()!==f.sha256||(a.bytes??a.size_bytes)!==f.size_bytes||!st.isFile()||st.isSymbolicLink()||!same(fs.realpathSync(dest),dest)||st.size!==f.size_bytes||sha(fs.readFileSync(dest))!==f.sha256)throw Error('Fonte independente não coincide com instalação limpa: '+f.path)}
 return {receiptSha:info.origin.receipt_sha256,files:info.files,scope:'source-byte-match-only',legacyApproval:false};
}
function assertBinding(c,info,rows,conversations,links){
 if(!c?.local||!id(c.id)||!c.final?.existe||c.objetivo||!same(c.root,c.final.caminho))throw Error('Escolha o projeto original, não uma ficha de revisão.');
 if(fs.existsSync(p.join(c.root,'RIP-ESTUDO','01-FICHA-BIM.json')))throw Error('Ficha BIM em revisão não admite fonte para execução. Crie identidade independente.');
 if(info.kind==='local-independent-source')verifyLocalOrigin(c,info);
 if(same(info.root,c.root)||rows.some(x=>x.id!==c.id&&same(x.root,info.root))||Object.entries(links).some(([k,v])=>k!==c.id&&same(v.source?.root,info.root)))throw Error('Fonte já pertence a outro registro ou à própria instalação.');
 if(links[c.id]){if(same(links[c.id].source.root,info.root)&&links[c.id].source.manifestSha===info.manifestSha)return 'already';throw Error('Vínculo existente preservado; revisão explícita necessária.')}
 for(const conv of conversations){for(const o of conv?.objectives||[]){if(['native_planning','native_executing','native_execution_uncertain','native_verifying','native_verification_uncertain'].includes(o.phase))throw Error('Operação em andamento/incerta; reconcilie primeiro.');
  if(o.nativeRoot&&!same(o.nativeRoot,info.root)&&!['native_executed','native_abstained','native_execution_not_confirmed','native_rolled_back','native_recommendation_verified','native_recommendation_abstained','cancelled','legacy_history_only'].includes(o.phase))throw Error('Objetivo aberto vinculado a outra raiz.');}}
 return 'new';
}
function bind(dir,c,info,rows,conversations){const lock=registry(dir)+'.lock';let fd;try{fd=fs.openSync(lock,'wx');const links=load(dir);const state=assertBinding(c,info,rows,conversations,links);if(state==='already')return links[c.id];const fresh=sourceInfo(info.root);if(fresh.manifestSha!==info.manifestSha)throw Error('Manifesto mudou durante confirmação.');const r={projectId:c.id,installation:safeRoot(c.root),source:fresh,originProof:verifyLocalOrigin(c,fresh),at:Date.now(),receiptId:'source-'+sha(JSON.stringify([c.id,fresh.root,fresh.manifestSha]))};links[c.id]=r;const f=registry(dir),tmp=f+'.'+crypto.randomUUID()+'.tmp';fs.writeFileSync(tmp,JSON.stringify({schema:'rip.project-source-links/1',links},null,2),{flag:'wx'});fs.renameSync(tmp,f);return r}finally{if(fd!==undefined){fs.closeSync(fd);fs.unlinkSync(lock)}}}
const reviewRegistry=dir=>p.join(dir,'project-review-associations-v1.json');
function reviews(dir){const f=reviewRegistry(dir);if(!fs.existsSync(f))return {};const r=read(f);if(r.schema!=='rip.project-review-associations/1'||!r.links||Array.isArray(r.links))throw Error('Associações de revisão inválidas.');return r.links}
function holdProof(c){if(!c?.local||!id(c.id)||!c.objetivo)throw Error('Ficha de revisão obrigatória.');const f=p.join(safeRoot(c.root),'RIP-ESTUDO','01-FICHA-BIM.json'),r=read(f).entries;if(!Array.isArray(r)||r.length!==1||r[0].id!==c.objetivo||r[0].origem!=='BIM'||r[0].admitted_for_development!==false)throw Error('Ficha de revisão sem hold verificável.');return {id:r[0].id,status:String(r[0].status||'revisão pendente').slice(0,100),sha:sha(fs.readFileSync(f))}}
function associationPreview(dir,hold,clean,rows){const hp=holdProof(hold),dialog=p.join(dir,'project-dialogue-v1',sha(hold.id)+'.json');if(fs.existsSync(dialog)){const r=read(dialog);if(r.projectId!==hold.id||[r.pending,...(r.objectives||[])].some(o=>o&&['native_planning','native_executing','native_execution_uncertain','native_verifying','native_verification_uncertain'].includes(o.phase)))throw Error('Revisão com operação em andamento/incerta; reconcilie primeiro.')}const l=load(dir)[clean?.id];if(!clean?.local||!id(clean.id)||clean.objetivo||clean.id===hold.id||same(clean.root,hold.root)||!l||l.projectId!==clean.id||!same(l.installation,clean.root)||l.source?.kind!=='local-independent-source'||l.source.origin?.legacy_hold_unchanged!==true||l.originProof?.legacyApproval!==false)throw Error('Escolha uma identidade independente já vinculada e comprovada.');const info=sourceInfo(l.source.root);if(info.manifestSha!==l.source.manifestSha)throw Error('Manifesto alterado.');verifyLocalOrigin(clean,info);if(!rows.some(x=>x.id===hold.id)||!rows.some(x=>x.id===clean.id))throw Error('Identidades não pertencem à lista nativa.');return {holdId:hold.id,cleanId:clean.id,holdProof:hp,sourceManifest:info.manifestSha,scope:'review_only',legacyApproval:false}}
function associateReview(dir,hold,clean,rows){const f=reviewRegistry(dir),lock=f+'.lock';let fd;try{fd=fs.openSync(lock,'wx');const x=associationPreview(dir,hold,clean,rows),data=reviews(dir),prior=data[hold.id];if(prior){if(prior.cleanId===x.cleanId&&prior.holdProof.sha===x.holdProof.sha&&prior.sourceManifest===x.sourceManifest)return prior;throw Error('Associação de revisão existente preservada.')}const r={...x,at:Date.now(),receiptId:'review-source-'+sha(JSON.stringify(x))};data[hold.id]=r;const tmp=f+'.'+crypto.randomUUID()+'.tmp';fs.writeFileSync(tmp,JSON.stringify({schema:'rip.project-review-associations/1',links:data},null,2),{flag:'wx'});fs.renameSync(tmp,f);return r}finally{if(fd!==undefined){fs.closeSync(fd);fs.unlinkSync(lock)}}}
// Validate the historical source receipt without reviving it as execution authority.
function historicalReview(l,owner,review){
 try{
  const {holdId,cleanId,holdProof,sourceManifest,scope,legacyApproval}=review;
  if(review.receiptId!=='review-source-'+sha(JSON.stringify({holdId,cleanId,holdProof,sourceManifest,scope,legacyApproval})))return false;
  if(!l||l.projectId!==owner.id||l.source?.kind!=='local-independent-source')return false;
  if(l.source.manifestSha===sourceManifest)return true;
  let manifest=l.source.manifestSha,receipt=l.receiptId,root=l.source.root;
  for(const x of [...(l.sourceRevisions||[])].reverse()){
   const prior=x.previousSource,proof=x.previousOriginProof;
   if(x.schema!=='rip.source-revision/1'||x.projectId!==owner.id||x.legacyApproval!==false||x.executionConfirmed!==false||x.scope!=='source_revision_only'||x.sourceManifestSha!==manifest||x.receiptId!==receipt||receipt!=='source-'+sha(JSON.stringify([owner.id,root,manifest]))||prior?.kind!=='local-independent-source'||proof?.legacyApproval!==false||proof.receiptSha!==prior.origin?.receipt_sha256||x.priorReceiptId!=='source-'+sha(JSON.stringify([owner.id,prior.root,prior.manifestSha])))return false;
   const exact=sourceInfo(prior.root);if(exact.manifestSha!==prior.manifestSha||exact.kind!==prior.kind)return false;
   if(prior.manifestSha===sourceManifest)return true;
   manifest=prior.manifestSha;receipt=x.priorReceiptId;root=prior.root;
  }
 }catch{}
 return false
}
function apply(dir,rows,{execution=false}={}){const links=load(dir),rv=reviews(dir);return decorate(rows).map(c=>{try{const hp=holdProof(c);c={...c,reviewEligible:true,reviewStatus:hp.status}}catch{}const review=rv[c.id],owner=review&&rows.find(x=>x.id===review.cleanId);if(review){try{const hp=holdProof(c),l=links[owner?.id];if(owner&&review.holdId===c.id&&review.legacyApproval===false&&review.scope==='review_only'&&hp.sha===review.holdProof.sha&&historicalReview(l,owner,review))return {...c,canonicalProjectId:owner.id,reviewOnly:true,reviewStatus:hp.status,...(execution?{root:null}:{})}}catch{};return {...c,reviewOnly:true,reviewStatus:'HOLD — associação histórica exige reconciliação',...(execution?{root:null}:{})} }const l=links[c.id];if(!l){const owners=Object.entries(links).filter(([k,v])=>k!==c.id&&rows.some(x=>x.id===k)&&(same(v.source?.root,c.root)||(v.sourceRevisionCandidates||[]).some(x=>x.status==='candidate_review_only'&&same(x.sourceRoot,c.root))||(v.sourceRevisions||[]).some(x=>same(x.previousSource?.root,c.root))));if(owners.length===1)return {...c,canonicalProjectId:owners[0][0],sourceAlias:true,...(execution?{root:null}:{})};return c;}if(l.projectId!==c.id||!same(l.installation,c.root))throw Error('Vínculo divergente.');const root=safeRoot(l.source.root);if(sha(fs.readFileSync(p.join(root,l.source.manifestName||'MANIFEST-GIT-ORIGEM.json')))!==l.source.manifestSha)throw Error('Manifesto alterado; vínculo requer revisão.');return {...c,installationRoot:c.root,sourceRoot:root,sourceLink:l,...(execution?{root}:{}),pastas:[...c.pastas,{rotulo:'Fonte vinculada (snapshot de trabalho)',caminho:root,existe:true}]}})}
function objectiveProgress(dir,rows,Q){
 const own=new Map();
 for(const c of rows){const f=p.join(dir,'project-dialogue-v1',sha(c.id)+'.json');
  try{if(!fs.existsSync(f)){own.set(c.id,[]);continue}const r=read(f,Q.MAX_BYTES);if(r.schema!=='rip.project-dialogue/1'||r.projectId!==c.id)throw Error('Conversa divergente.');own.set(c.id,Q.summary(Q.normalize(r)))}catch{own.set(c.id,null)}
 }
 return rows.map(c=>{const ids=rows.filter(x=>x.id===c.id||x.canonicalProjectId===c.id&&!x.reviewOnly).map(x=>x.id),all=ids.flatMap(i=>own.get(i)||[]),pending=all.filter(o=>o.open&&!o.archived),selected=pending.filter(o=>o.selected),focus=(pending.find(o=>o.busy)||selected[0]||pending[0]),proved=all.filter(o=>o.phase==='native_executed'&&o.lastReceipt?.executionConfirmed===true).length;
 return {...c,objectiveProgress:{error:ids.some(i=>own.get(i)===null),pending:pending.length,proved,phase:focus?.statusLabel||null,clarification:pending.filter(o=>o.phase==='native_clarification_required').length,reviewHolds:rows.filter(x=>x.reviewOnly&&x.canonicalProjectId===c.id).length}};
 });
}
module.exports={decorate,sourceInfo,assertBinding,bind,apply,load,same,objectiveProgress,verifyLocalOrigin,associationPreview,associateReview};
