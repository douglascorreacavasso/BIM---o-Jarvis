'use strict';
// Staged native service. No automatic dispatch, install or execution. Host supplies explicit UI confirmation and exclusive guard.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto'),L=require('./rip-project-links.cjs');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),HEX=/^[a-f0-9]{64}$/,ID=/^local-[a-f0-9]{64}$/,SR=/^source-[a-f0-9]{64}$/,REQ=/^[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}$/;
const hash=o=>sha(Buffer.from(JSON.stringify(o))),assert=(x,m)=>{if(!x)throw Error(m)};
const reg=profile=>p.join(profile,'project-source-links-v1.json');
function plain(root){assert(typeof root==='string'&&p.isAbsolute(root),'Raiz absoluta obrigatória');const st=fs.lstatSync(root);assert(st.isDirectory()&&!st.isSymbolicLink()&&L.same(fs.realpathSync(root),root),'Raiz redirecionada');return p.resolve(root)}
function contains(a,b){const r=p.relative(p.resolve(a).toLowerCase(),p.resolve(b).toLowerCase());return !r||(!p.isAbsolute(r)&&r!=='..'&&!r.startsWith('..'+p.sep))}
function ownedRoot(base,root){const a=plain(base),b=plain(root);assert(!L.same(a,b)&&contains(a,b),'Raiz fora da área canônica autorizada');return b}
function fileBytes(f,max=4e6){const st=fs.lstatSync(f);assert(st.isFile()&&!st.isSymbolicLink()&&st.nlink===1&&st.size<=max&&L.same(fs.realpathSync(f),f),'Arquivo inválido/redirecionado');return fs.readFileSync(f)}
function jsonFile(f,max){return JSON.parse(fileBytes(f,max).toString('utf8'))}
function registry(profile){
 plain(profile);const f=reg(profile),b=fileBytes(f,4e6),r=JSON.parse(b.toString('utf8'));
 assert(r.schema==='rip.project-source-links/1'&&r.links&&typeof r.links==='object'&&!Array.isArray(r.links),'Registro inválido');
 return {f,sha:sha(b),r}
}
function oldLink(profile,id){
 assert(ID.test(id||''),'Identidade canônica inválida');
 const registryState=registry(profile),link=registryState.r.links[id];
 assert(link?.projectId===id&&SR.test(link.receiptId||'')&&link.source?.kind==='local-independent-source'&&HEX.test(link.source.manifestSha||''),'Vínculo independente ausente');
 const installation=plain(link.installation),source=plain(link.source.root);
 assert(id==='local-'+sha(Buffer.from(p.resolve(installation).toLowerCase())),'Identidade da instalação diverge');
 assert(!contains(installation,source)&&!contains(source,installation),'Raízes sobrepostas');
 const fresh=L.sourceInfo(source);
 assert(fresh.manifestSha===link.source.manifestSha&&fresh.kind===link.source.kind,'Fonte anterior não verificável');
 return {...registryState,link,installation,oldSource:fresh}
}
function collision(states,id,root){
 for(const [other,l] of Object.entries(states.r.links))if(other!==id){
  for(const q of [l?.source?.root,l?.installation,...(l?.sourceRevisionCandidates||[]).map(v=>v?.sourceRoot)])if(q&&p.isAbsolute(q))
   assert(!contains(q,root)&&!contains(root,q),'Raiz vinculada a outra identidade');
 }
}
function inspectCandidate(root,expected){
 root=plain(root);const name='MANIFEST-REVISAO-CANDIDATA.json',raw=fileBytes(p.join(root,name),2e6),m=JSON.parse(raw.toString('utf8'));
 assert(m.schema==='rip.source-revision-candidate/1'&&m.projectId===expected.id&&m.baseReceiptId===expected.baseReceipt&&m.baseManifestSha===expected.baseManifest&&m.requestId===expected.requestId&&m.objectiveSha===expected.objectiveSha&&HEX.test(m.objectiveSha||'')&&Array.isArray(m.files)&&m.files.length>0&&m.files.length<=500,'Manifesto de revisão candidata divergente');
 assert(m.scope==='source_candidate_only','Escopo candidato obrigatório');const seen=new Set([name.toLowerCase()]);let bytes=0,code=0;
 for(const x of m.files){
  const rel=x.path;
  assert(typeof rel==='string'&&rel.length<220&&rel.split('/').every(v=>v&&v!=='.'&&v!=='..'&&!/^[.]|[\\:<>|?*\x00-\x1f]|[. ]$/.test(v)&&! /^(?:credentials|secrets?|id_rsa|con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(v))&&
   /\.(?:py|js|cjs|mjs|ts|tsx|jsx|css|html|cs|java|cpp|go|rs|txt|md|json|toml|yml|yaml|png|ico|svg|webp)$/i.test(rel)&&!seen.has(rel.toLowerCase())&&HEX.test(x.sha256||'')&&Number.isSafeInteger(x.size_bytes)&&x.size_bytes>=0&&x.size_bytes<=8e6,'Entrada candidata inválida');
  seen.add(rel.toLowerCase());const b=fileBytes(p.join(root,...rel.split('/')),8e6);assert(b.length===x.size_bytes&&sha(b)===x.sha256,'Hash/tamanho da fonte candidata diverge');
  bytes+=b.length;assert(bytes<=50e6,'Limite candidato');if(/\.(py|js|cjs|mjs|ts|tsx|jsx|cs|java|cpp|go|rs|html)$/i.test(rel))code++;
 }
 let count=0;function walk(dir,rel=''){for(const e of fs.readdirSync(dir,{withFileTypes:true})){assert(++count<=1000,'Excesso de arquivos candidatos');const f=p.join(dir,e.name),n=rel+e.name;assert(!e.isSymbolicLink()&&L.same(fs.realpathSync(f),f),'Redirecionamento candidato');if(e.isDirectory())walk(f,n+'/');else assert(e.isFile()&&seen.has(n.toLowerCase()),'Arquivo fora do manifesto candidato')}}
 walk(root);assert(code>0&&m.source_bytes===bytes,'Candidato sem código ou total divergente');
 // Evidence references are metadata for review, not verified criteria receipts.
 const refs=m.evidenceRefs||[];assert(Array.isArray(refs)&&refs.length<=32&&refs.every(x=>x&&typeof x.kind==='string'&&/^[a-z0-9-]{2,64}$/.test(x.kind)&&HEX.test(x.sha256||'')),'Referências de evidência inválidas');
 return {root,manifestSha:sha(raw),files:m.files.length,bytes,code,objectiveSha:m.objectiveSha,evidenceRefs:refs.map(x=>({kind:x.kind,sha256:x.sha256}))}
}
function makeHost({profile,allowedWorkspaceRoot,inspectAuthority,confirmNative,withExclusive,now=Date.now}){
 assert(typeof inspectAuthority==='function'&&typeof confirmNative==='function'&&typeof withExclusive==='function','Host nativo de autorização e exclusividade exigido');
 const pending=new Map();
 const guard=details=>{const g=inspectAuthority(details);assert(g?.clear===true&&HEX.test(g.digest||''),'Operações/autoridade anteriores não reconciliadas');return g.digest}
 function readPreview(kind,projectId,root,requestRef=null){
  const s=oldLink(profile,projectId);root=ownedRoot(allowedWorkspaceRoot,root);
  collision(s,projectId,root);
  assert(!contains(s.installation,root)&&!contains(root,s.installation),'Raiz candidata/base sobrepõe instalação');
  assert(L.same(root,s.oldSource.root)||!contains(s.oldSource.root,root)&&!contains(root,s.oldSource.root),'Raiz sobrepõe fonte anterior');
  const old=s.link,extra={projectId,kind,priorReceiptId:old.receiptId,priorManifestSha:old.source.manifestSha,registrySha:s.sha,oldRoot:s.oldSource.root,newRoot:root};
  for(const x of [...(old.sourceRevisions||[]).map(e=>e?.previousSource?.root),...(old.sourceRevisionCandidates||[]).map(e=>e?.sourceRoot)]){
   if(typeof x!=='string'||!p.isAbsolute(x))continue;
   if(!L.same(x,root))assert(!contains(x,root)&&!contains(root,x),'Raiz sobrepõe revisão histórica');
  }
  if(kind==='candidate'){
   assert(requestRef&&REQ.test(requestRef.requestId||'')&&HEX.test(requestRef.objectiveSha||''),'Pedido nativo selecionado e objetivo verificado obrigatórios');
   extra.requestRef={requestId:requestRef.requestId,objectiveSha:requestRef.objectiveSha};
  }
  const authorityDigest=guard(extra),reviewFile=p.join(profile,'project-review-associations-v1.json');
  const reviewSha=fs.existsSync(reviewFile)?sha(fileBytes(reviewFile)):null;
  if(kind==='baseline'){
   const fresh=L.sourceInfo(root);assert(fresh.kind==='local-independent-source','Fonte de base não independente');
   const proof=L.verifyLocalOrigin({root:s.installation},fresh);assert(proof?.legacyApproval===false,'Recibo independente não comprovado');
   if(L.same(root,s.oldSource.root)&&fresh.manifestSha===old.source.manifestSha)return {...extra,authorityDigest,reviewSha,state:'already_current',receiptId:old.receiptId,files:fresh.files};
   assert(!L.same(root,s.oldSource.root),'Nunca sobrescrever a revisão histórica');
   assert(fresh.manifestSha!==old.source.manifestSha,'Use a revinculação existente para mover o mesmo snapshot');
   return {...extra,authorityDigest,reviewSha,state:'ready_for_confirmation',sourceManifestSha:fresh.manifestSha,files:fresh.files,bytes:fresh.bytes,originReceiptSha:proof.receiptSha,fresh,proof}
  }
  assert(kind==='candidate','Tipo de revisão inválido');
  const origin=L.verifyLocalOrigin({root:s.installation},s.oldSource);
  assert(origin?.legacyApproval===false&&origin.receiptSha===old.originProof?.receiptSha,'Base deve representar instalação atual antes de admitir candidato');
  assert(!L.same(root,s.oldSource.root),'Candidato deve ter origem separada da base');
  const v=inspectCandidate(root,{id:projectId,baseReceipt:old.receiptId,baseManifest:old.source.manifestSha,requestId:requestRef.requestId,objectiveSha:requestRef.objectiveSha});
  const prior=(old.sourceRevisionCandidates||[]).find(x=>x.baseReceiptId===old.receiptId&&x.manifestSha===v.manifestSha&&L.same(x.sourceRoot,root));
  if(prior)return {...extra,authorityDigest,reviewSha,state:'already_candidate',receiptId:prior.receiptId,files:v.files};
  assert(!(old.sourceRevisionCandidates||[]).some(x=>L.same(x.sourceRoot,root)),'Raiz candidata já possui outra revisão; preservar registro anterior');
  return {...extra,authorityDigest,reviewSha,state:'ready_for_confirmation',sourceManifestSha:v.manifestSha,files:v.files,bytes:v.bytes,objectiveSha:v.objectiveSha,evidenceRefs:v.evidenceRefs,candidate:v}
 }
 function preview(kind,projectId,root,requestRef=null){
  const x=readPreview(kind,projectId,root,requestRef);
  // Preview shown only to trusted host; no path in returned user-facing projection.
  if(x.state!=='ready_for_confirmation')return {state:x.state,receiptId:x.receiptId,files:x.files,projectId,executionConfirmed:false,objectiveComplete:false};
  const token=crypto.randomUUID();pending.set(token,{x,digest:hash(x),expires:now()+600000});
  if(pending.size>32)pending.delete(pending.keys().next().value);
  return {state:x.state,token,projectId,kind,priorReceiptId:x.priorReceiptId,priorManifestSha:x.priorManifestSha,sourceManifestSha:x.sourceManifestSha,files:x.files,bytes:x.bytes,objectiveSha:x.objectiveSha,evidenceRefs:x.evidenceRefs,executionConfirmed:false,objectiveComplete:false};
 }
 async function commit(token){
  const item=pending.get(token);pending.delete(token);assert(item&&now()<item.expires,'Prévia ausente ou expirada');
  return withExclusive(async()=>{
   const prior=item.x;
   const before=readPreview(prior.kind,prior.projectId,prior.newRoot,prior.requestRef);assert(hash(before)===item.digest,'Estado mudou; gere nova prévia');
   if(await confirmNative({kind:prior.kind,projectId:prior.projectId,priorManifestSha:prior.priorManifestSha,sourceManifestSha:prior.sourceManifestSha,files:prior.files,bytes:prior.bytes,oldRoot:prior.oldRoot,newRoot:prior.newRoot,requestRef:prior.requestRef,executionConfirmed:false,objectiveComplete:false})!==true)return {state:'cancelled',executionConfirmed:false,objectiveComplete:false};
   const f=reg(profile),lock=f+'.lock';let fd,tmp,committed=false;
   try{
    fd=fs.openSync(lock,'wx');
    const again=readPreview(prior.kind,prior.projectId,prior.newRoot,prior.requestRef);assert(hash(again)===item.digest,'Estado, autorização ou fonte mudou durante confirmação');
    const r=registry(profile);assert(r.sha===prior.registrySha,'CAS do registro mudou');
    const l=r.r.links[prior.projectId];let receiptId,event;
    if(prior.kind==='baseline'){
     receiptId='source-'+sha(Buffer.from(JSON.stringify([prior.projectId,again.fresh.root,again.fresh.manifestSha])));
     event={schema:'rip.source-revision/1',projectId:prior.projectId,previousSource:l.source,previousOriginProof:l.originProof,priorReceiptId:l.receiptId,sourceManifestSha:again.fresh.manifestSha,receiptId,at:now(),authorityDigest:again.authorityDigest,scope:'source_revision_only',legacyApproval:false,executionConfirmed:false};
     assert((l.sourceRevisions||[]).length<32,'Histórico de revisões cheio; revisar antes de acrescentar');
     r.r.links[prior.projectId]={...l,source:again.fresh,originProof:again.proof,receiptId,at:event.at,sourceRevisions:[...(l.sourceRevisions||[]),event]};
    }else{
     receiptId='candidate-'+hash([prior.projectId,l.receiptId,again.candidate.manifestSha,again.newRoot]);
     event={schema:'rip.source-candidate-admission/1',projectId:prior.projectId,baseReceiptId:l.receiptId,baseManifestSha:l.source.manifestSha,manifestSha:again.candidate.manifestSha,sourceRoot:again.candidate.root,files:again.candidate.files,bytes:again.candidate.bytes,requestId:again.requestRef.requestId,objectiveSha:again.candidate.objectiveSha,evidenceRefs:again.candidate.evidenceRefs,receiptId,at:now(),authorityDigest:again.authorityDigest,status:'candidate_review_only',legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false};
     assert((l.sourceRevisionCandidates||[]).length<32,'Fila candidata cheia; revisar antes de acrescentar');
     r.r.links[prior.projectId]={...l,sourceRevisionCandidates:[...(l.sourceRevisionCandidates||[]),event]};
    }
    const tempPath=f+'.'+crypto.randomUUID()+'.tmp',out=fs.openSync(tempPath,'wx');tmp=tempPath;
    try{fs.writeFileSync(out,JSON.stringify(r.r,null,2));fs.fsyncSync(out)}finally{fs.closeSync(out)}
    fs.renameSync(tmp,f);tmp=null;committed=true;
    const after=registry(profile),updated=after.r.links[prior.projectId],reviewFile=p.join(profile,'project-review-associations-v1.json');
    assert((fs.existsSync(reviewFile)?sha(fileBytes(reviewFile)):null)===prior.reviewSha,'Associação de revisão mudou; reconciliação obrigatória');
    assert(prior.kind==='baseline'?updated.receiptId===receiptId&&updated.source.manifestSha===again.sourceManifestSha&&updated.sourceRevisions.at(-1).priorReceiptId===prior.priorReceiptId:updated.receiptId===prior.priorReceiptId&&updated.source.manifestSha===prior.priorManifestSha&&updated.sourceRevisionCandidates.at(-1).receiptId===receiptId,'Registro não confirmado; reconciliar');
    if(prior.kind==='baseline'){
     const exact=L.sourceInfo(updated.source.root);assert(exact.manifestSha===updated.source.manifestSha&&L.verifyLocalOrigin({root:updated.installation},exact),'Fonte mudou após registro; reconciliação obrigatória');
    }else{
     const v=inspectCandidate(again.newRoot,{id:prior.projectId,baseReceipt:prior.priorReceiptId,baseManifest:prior.priorManifestSha,requestId:again.requestRef.requestId,objectiveSha:again.requestRef.objectiveSha});assert(v.manifestSha===again.sourceManifestSha,'Candidato mudou após registro; reconciliação obrigatória');
    }
    return {state:prior.kind==='baseline'?'baseline_revision_registered':'candidate_revision_registered',projectId:prior.projectId,receiptId,sourceManifestSha:again.sourceManifestSha,legacyApproval:false,executionConfirmed:false,objectiveComplete:false};
   }catch(e){if(committed)return {state:'registration_uncertain',projectId:prior.projectId,executionConfirmed:false,objectiveComplete:false,reason:'Registro exige reconciliação nativa; não reaplicar automaticamente.'};throw e}finally{if(tmp&&fs.existsSync(tmp))fs.unlinkSync(tmp);if(fd!==undefined){fs.closeSync(fd);fs.unlinkSync(lock)}}
  })
 }
 return {preview,commit}
}
module.exports={makeHost,inspectCandidate};
