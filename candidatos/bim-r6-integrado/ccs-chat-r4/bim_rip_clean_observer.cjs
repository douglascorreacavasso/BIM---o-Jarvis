'use strict';
// Read-only native RIP evidence bridge. Does not use Electron, IPC mutation, start, shell, or grant.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),hash=x=>sha(JSON.stringify(x));
const HEX=/^[a-f0-9]{64}$/,PID=/^local-[a-f0-9]{64}$/,JOB=/^[a-z][a-z0-9-]{2,63}$/;
const PINS=Object.freeze({
 'admissao-bim.cjs':'c7e2a8e7cb1f0ae0cbb5c789f086ce8cc23da2e0917c610db2a34bd41230d6f3',
 'rip-project-links.cjs':'e2b4e965c2d367cf154c258d1f11037ea89dce10df56f5e07feaefb85d71b208',
 'rip-live-source-attestation.cjs':'e0c9357b6819504a71a2d94083eb159ecad90c1a8a153c8940b631844cbdb9d4',
 'rip-vizi-live-source-policy.cjs':'280f7087abe89bd3e39724025c589415731b8bc66bed4b93ca8b013934f148c3',
 'rip-linked-source-preflight.cjs':'7bbfb96cc39c7c451722e6e8fed0d8ecaa403c76aa0b52e5c6b827c88ee7d529',
 'rip-relocation-authority.cjs':'52f00a5f6dbcb3e73d276df06ae360720c4fb88467ad63db35056a7ea0919af6',
 'rip-relocation-fence.cjs':'7c32c3fd94e8b6b55943df85e7f87c8c3165062cc0833438551d5344f9db4fba',
 'rip-source-revision.cjs':'4a6b93924e7e446e572e298499daad6306361c6ca57f4bc4eef70064df96538b',
 'rip-objective-queue.cjs':'6a914b08848f535dd61c67473200a10928b76799929923879e72d4e31f64ebeb',
 'mesas/fila.cjs':'27712363b618593cf75a89591efe2a19a7ec3ed38e60322b2138cc6e00911064'
});
const equal=(a,b)=>p.resolve(a).toLowerCase()===p.resolve(b).toLowerCase(),ok=x=>{if(!x)throw Error('unverified evidence')};
const inside=(a,b)=>{const r=p.relative(p.resolve(a),p.resolve(b));return !!r&&!p.isAbsolute(r)&&r!=='..'&&!r.startsWith('..'+p.sep)};
function canonical(f,dir=false){const a=fs.lstatSync(f);ok(p.isAbsolute(f)&&!a.isSymbolicLink()&&(dir?a.isDirectory():a.isFile()&&a.nlink===1)&&equal(fs.realpathSync(f),f));return p.resolve(f)}
function read(f,max=4e6){f=canonical(f);const a=fs.statSync(f);ok(a.size>0&&a.size<=max);const b=fs.readFileSync(f),z=fs.statSync(f);ok(a.ino===z.ino&&a.size===z.size&&b.length===z.size&&a.mtimeMs===z.mtimeMs);return {b,value:JSON.parse(b.toString('utf8').replace(/^\uFEFF/,'')),digest:sha(b)}}
const optional=f=>fs.existsSync(f)?read(f):null;
const ID=/^[a-zA-Z0-9:_-]{1,128}$/;
const STATES=new Set(['not_attested','base_attested_review_only','base_attestation_stale','base_attestation_unverified']);
const PHASE=new Set(['prepared','handoff_awaiting_native_ack','native_planning','native_clarification_required','native_planned','native_executing','native_execution_uncertain','native_verification_ready','native_verifying','native_verification_uncertain','native_abstained','native_executed','native_execution_not_confirmed','native_rolled_back','native_recommendation_verified','native_recommendation_abstained','cancelled','legacy_history_only']);
const receipt=(prefix,x)=>typeof x==='string'&&new RegExp('^'+prefix+'-[a-f0-9]{64}$').test(x);
function base(state,extra={}){return {schema:'bim.rip-clean-evidence/1',state,legacyApproval:false,executionAuthorized:false,executionConfirmed:false,objectiveComplete:false,sourceChanges:0,...extra}}
function nativeModules(root){
 const verify=()=>{canonical(root,true);for(const [f,h] of Object.entries(PINS)){const file=canonical(p.join(root,f));ok(sha(fs.readFileSync(file))===h)}};
 verify();
 const n={A:require(p.join(root,'admissao-bim.cjs')),L:require(p.join(root,'rip-project-links.cjs')),S:require(p.join(root,'rip-live-source-attestation.cjs')),P:require(p.join(root,'rip-vizi-live-source-policy.cjs')),R:require(p.join(root,'rip-source-revision.cjs')),Q:require(p.join(root,'rip-objective-queue.cjs')),verify};
 return n;
}
function observe({profile,local,job,modules}){
 try{
  ok(JOB.test(job)&&modules&&typeof modules.verify==='function');modules.verify();
  profile=canonical(profile,true);local=canonical(local,true);
  const {A,L,S,P,R,Q}=modules;const all=A.events(profile).filter(e=>e.admission?.request?.id===job);
  if(all.length!==1)return base('native_review_missing',{capabilityCurrent:true});
  const v=all[0],adm=v.admission,hold=adm.project_id;
  ok(PID.test(hold)&&hold==='local-'+sha(p.resolve(v.root).toLowerCase())&&adm.registered_in_rip===true&&adm.admitted_for_development===false&&adm.executed===false&&adm.files_received===0);
  const inventory=read(p.join(v.root,'RIP-ESTUDO','02-INVENTARIO-BIM.json')).value;
  ok(inventory.metadata_only===true&&inventory.files_received===0&&inventory.executed===false);
  const reviewFile=p.join(profile,'project-review-associations-v1.json'),linkFile=p.join(profile,'project-source-links-v1.json');
  const review=optional(reviewFile),links=optional(linkFile);
  const identity={capabilityCurrent:true,legacyHold:true,securityDetection:adm.request.security_hold===true,legacyId:hold,admissionReceipt:adm.receipt_id};
  const a=review?.value.links?.[hold];
  if(!a)return base('historical_review_only',identity);
  ok(review.value.schema==='rip.project-review-associations/1'&&links?.value.schema==='rip.project-source-links/1');
  const clean=a.cleanId,l=links.value.links?.[clean];
  ok(PID.test(clean)&&clean!==hold&&a.holdId===hold&&a.scope==='review_only'&&a.legacyApproval===false&&receipt('review-source',a.receiptId)&&
     Object.values(review.value.links).filter(x=>x.cleanId===clean).length===1&&!review.value.links[clean]&&!links.value.links[hold]&&l?.projectId===clean&&
     l.source?.kind==='local-independent-source'&&l.originProof?.legacyApproval===false);
  const install=canonical(l.installation,true),programs=p.join(local,'Programs'),work=p.join(local,p.basename(install),'fontes-de-trabalho'),source=canonical(l.source.root,true);
  ok(inside(programs,install)&&equal(p.dirname(install),programs)&&inside(work,source)&&clean==='local-'+sha(install.toLowerCase()));
  const rows=[{id:hold,local:true,root:v.root,objetivo:job,pastas:[]},{id:clean,local:true,root:install,pastas:[]}];
  const applied=L.apply(profile,rows,{execution:true}),legacy=applied.find(x=>x.id===hold),owner=applied.find(x=>x.id===clean);
  ok(legacy?.reviewOnly===true&&legacy.root===null&&legacy.canonicalProjectId===clean&&owner?.id===clean&&equal(owner.sourceRoot,source));
  const current={...identity,cleanId:clean,reviewReceipt:a.receiptId,sourceReceipt:l.receiptId,sourceManifest:l.source.manifestSha};
  ok(receipt('source',current.sourceReceipt)&&HEX.test(current.sourceManifest));
  const finalize=(state,more={})=>{
   ok(read(reviewFile).digest===review.digest&&read(linkFile).digest===links.digest);modules.verify();
   return base(state,{...current,...more});
  };
  // The R3 executable-independent attestation adapter is identity scoped, never inferred from label.
  if(P.policy().projectId!==clean)return finalize('capability_scope_missing');
  const at=S.status(profile,clean);
  ok(STATES.has(at.state)&&at.executionConfirmed===false&&at.objectiveComplete===false);
  if(at.state!=='base_attested_review_only')return finalize(at.state);
  ok(receipt('attested',at.receiptId)&&HEX.test(at.manifestSha));
  const baseInfo={baseReceipt:at.receiptId,baseManifest:at.manifestSha};
  const file=p.join(profile,'project-dialogue-v1',sha(clean)+'.json'),q0=optional(file);
  if(!q0)return finalize('base_attested_review_only',baseInfo);
  const q=Q.normalize(q0.value);ok(q.schema==='rip.project-dialogue/1'&&q.projectId===clean);
  const o=q.pending;
  if(!o)return finalize('base_attested_review_only',baseInfo);
  ok(ID.test(o.requestId)&&q.selectedId===o.requestId&&PHASE.has(o.phase)&&typeof o.text==='string'&&o.text.length<=4000);
  const request={...baseInfo,requestId:o.requestId,objectiveSha:sha(o.text),requestPhase:o.phase};
  function done(state,more={}){ok(read(file).digest===q0.digest);return finalize(state,{...request,...more})}
  if(o.phase!=='prepared'||o.route!=='improve')return done('pending_native_operation');
  const candidates=(l.sourceRevisionCandidates||[]).filter(x=>x.requestId===o.requestId&&x.baseReceiptId===at.receiptId&&x.baseManifestSha===at.manifestSha);
  if(!candidates.length)return done('clean_objective_prepared');
  ok(candidates.length===1);
  const c=candidates[0],candidate=canonical(c.sourceRoot,true);
  ok(c.schema==='rip.source-candidate-admission/1'&&c.projectId===clean&&c.status==='candidate_review_only'&&c.baseKind==='live_attested_source_only'&&c.objectiveSha===request.objectiveSha&&
     c.legacyApproval===false&&c.productionPromotion===false&&c.executionConfirmed===false&&c.objectiveComplete===false&&HEX.test(c.authorityDigest)&&
     inside(work,candidate)&&!inside(source,candidate)&&!inside(candidate,source)&&!inside(install,candidate)&&!inside(candidate,install));
  const m=R.inspectCandidate(candidate,{id:clean,baseReceipt:at.receiptId,baseManifest:at.manifestSha,requestId:o.requestId,objectiveSha:request.objectiveSha});
  const cm=read(p.join(candidate,'MANIFEST-REVISAO-CANDIDATA.json')).value;
  ok(m.manifestSha===c.manifestSha&&c.files===m.files&&c.bytes===m.bytes&&m.files===S.SCOPE.length&&hash(cm.files.map(x=>x.path).sort())===hash([...S.SCOPE].sort())&&
     c.receiptId==='candidate-'+hash([clean,at.receiptId,m.manifestSha,candidate]));
  return done('candidate_review_only',{candidateReceipt:c.receiptId,candidateManifest:c.manifestSha});
 }catch{return base('evidence_unverified')}
}
if(require.main===module){
 let b='';process.stdin.on('data',x=>{b+=x;if(b.length>1024)process.exit(2)});process.stdin.on('end',()=>{
  try{
   const q=JSON.parse(b);ok(Object.keys(q).join(',')==='job'&&JOB.test(q.job));
   const local=process.env.LOCALAPPDATA,roaming=process.env.APPDATA;
   ok(local&&roaming);const root=p.join(local,'Programs','RIP Studio Alpha10 Piloto','resources','app','src');
   let modules;try{modules=nativeModules(root)}catch{return console.log(JSON.stringify(base('capability_unverified')))}
   console.log(JSON.stringify(observe({profile:p.join(roaming,'RIP Studio Alpha10 Piloto'),local,job:q.job,modules})));
  }catch{console.log(JSON.stringify(base('evidence_unverified')))}
 });
}
module.exports={observe,nativeModules,PINS};
