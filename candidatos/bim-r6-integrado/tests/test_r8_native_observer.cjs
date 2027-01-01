'use strict';
const {test}=require('node:test'),assert=require('node:assert/strict'),fs=require('node:fs'),p=require('node:path'),os=require('node:os'),crypto=require('node:crypto');
const {observe}=require('../ccs-chat-r4/bim_rip_clean_observer.cjs'),sha=b=>crypto.createHash('sha256').update(b).digest('hex'),hash=x=>sha(JSON.stringify(x));
const SRC=process.env.BIM_RIP_R3_FIXTURE;
const files=['app.py','engine.py','eco_documental.py','espelho_angular.py','feedback.py','gemeo_visual.py','media_engines.py','neurona_adaptativa.py','trilha_quadros.py','upstream_visual.py','trecho_visual.py','progress_ui.py','window_shell.py','vizi_icon.py','rank_order.py','neural_evidence.py','neural_evidence_r2.py','neurona_010.py','neurona_011.py','vigia_010.py','vigia_011.py','rank-pins.json'].sort();
function write(f,v){fs.writeFileSync(f,JSON.stringify(v))}
function setup(t){
 const d=fs.realpathSync(fs.mkdtempSync(p.join(os.tmpdir(),'bim-proactive-r8-'))),local=p.join(d,'Local'),profile=p.join(d,'Roaming','RIP'),inst=p.join(local,'Programs','MegaVisi-FonteLimpa'),work=p.join(local,'MegaVisi-FonteLimpa','fontes-de-trabalho'),old=p.join(work,'historical'),cand=p.join(work,'candidate'),mod=p.join(d,'module');
 t.after(()=>fs.rmSync(d,{recursive:true,force:true}));
 for(const x of [p.join(profile,'Projetos'),inst,old,mod,p.join(mod,'mesas')])fs.mkdirSync(x,{recursive:true});
 for(const f of ['rip-live-source-attestation.cjs','rip-linked-source-preflight.cjs','rip-project-links.cjs','rip-source-revision.cjs','rip-relocation-authority.cjs','rip-relocation-fence.cjs'])fs.copyFileSync(p.join(SRC,'candidate',f),p.join(mod,f));
 for(const f of ['admissao-bim.cjs','rip-objective-queue.cjs','mesas/fila.cjs'])fs.copyFileSync(p.join(SRC,'original',f),p.join(mod,f));
 const id='local-'+sha(inst.toLowerCase()),manifestFiles=files.map(name=>{const b=Buffer.from('# historical '+name+'\n');fs.writeFileSync(p.join(inst,name),b);fs.writeFileSync(p.join(old,name),b);return {path:name,size_bytes:b.length,sha256:sha(b)}});
 write(p.join(inst,'VALIDACAO.json'),{files:manifestFiles});
 write(p.join(old,'MANIFEST-ORIGEM.json'),{schema:'rip.authorized-source-snapshot/1',origin:{kind:'local-independent-source',scope:'source_only',label:'Synthetic fixture',legacy_hold_unchanged:true,receipt_file:'VALIDACAO.json',receipt_sha256:sha(fs.readFileSync(p.join(inst,'VALIDACAO.json')))},source_count:files.length,source_bytes:manifestFiles.reduce((n,x)=>n+x.size_bytes,0),sources:manifestFiles});
 const A=require(p.join(mod,'admissao-bim.cjs')),L=require(p.join(mod,'rip-project-links.cjs')),Q=require(p.join(mod,'rip-objective-queue.cjs'));
 const job='synthetic-review',admission=A.admit(profile,{id:job,label:'SyntheticReview',objective:'Review only synthetic task',security_hold:true});
 const clean={id,local:true,root:inst,final:{existe:true,caminho:inst},pastas:[]},hold={id:admission.project_id,local:true,root:p.join(profile,'Projetos','SyntheticReview'),objetivo:job,pastas:[]};
 const link=L.bind(profile,clean,L.sourceInfo(old),[clean],[]),review=L.associateReview(profile,hold,clean,[hold,clean]);
 const current=files.map(name=>{const b=Buffer.from('# current source '+name+'\n');fs.writeFileSync(p.join(inst,name),b);return {path:name,size_bytes:b.length,sha256:sha(b)}});
 // Synthetic policy only, real R3 status/attestation verifier and real native source/receipt modules.
 fs.writeFileSync(p.join(mod,'rip-vizi-live-source-policy.cjs'),'module.exports={policy:()=>('+JSON.stringify({projectId:id,baseLabel:'Synthetic R3 policy',files:current})+')};');
 const P=require(p.join(mod,'rip-vizi-live-source-policy.cjs')),S=require(p.join(mod,'rip-live-source-attestation.cjs')),R=require(p.join(mod,'rip-source-revision.cjs'));
 const modules={A,L,S,P,R,Q,verify:()=>{}};
 const registry=p.join(profile,'project-source-links-v1.json'),rv=p.join(profile,'project-review-associations-v1.json');
 const read=()=>JSON.parse(fs.readFileSync(registry));const set=fn=>{const j=read();fn(j.links[id],j);write(registry,j)};
 const manifest={schema:'rip.live-source-manifest/1',projectId:id,baseLabel:'Synthetic R3 policy',scope:'installed_source_only',paths:current,source_bytes:current.reduce((n,x)=>n+x.size_bytes,0)},manifestSha=hash(manifest),receiptId='attested-'+hash([id,inst,manifestSha,link.receiptId]);
 const attest=()=>set(l=>l.liveSourceAttestation={schema:'rip.live-source-attestation/1',projectId:id,originSourceReceiptId:link.receiptId,root:inst,manifest,manifestSha,receiptId,scope:'source_only_review_only',legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false,at:Date.now(),authorityDigest:'a'.repeat(64)});
 // Fixture attestation record only; actual modal was tested separately by R3. Production observer never writes.
 const req={requestId:'synthetic-req',route:'improve',text:'Refine the synthetic interface',phase:'prepared',at:1};
 const qfile=p.join(profile,'project-dialogue-v1',sha(id)+'.json');
 const objective=(phase='prepared')=>{fs.mkdirSync(p.dirname(qfile),{recursive:true});write(qfile,{schema:'rip.project-dialogue/1',projectId:id,handoffs:[],messages:[],pending:{...req,phase}})};
 const candidate=()=>{fs.mkdirSync(cand);const cf=files.map(name=>{const b=Buffer.from('# candidate '+name+'\n');fs.writeFileSync(p.join(cand,name),b);return {path:name,size_bytes:b.length,sha256:sha(b)}}),bytes=cf.reduce((n,x)=>n+x.size_bytes,0),objectiveSha=sha(req.text);
  write(p.join(cand,'MANIFEST-REVISAO-CANDIDATA.json'),{schema:'rip.source-revision-candidate/1',projectId:id,baseReceiptId:receiptId,baseManifestSha:manifestSha,requestId:req.requestId,objectiveSha,scope:'source_candidate_only',files:cf,source_bytes:bytes});
  const msha=sha(fs.readFileSync(p.join(cand,'MANIFEST-REVISAO-CANDIDATA.json')));
  set(l=>l.sourceRevisionCandidates=[{schema:'rip.source-candidate-admission/1',projectId:id,baseReceiptId:receiptId,baseManifestSha:manifestSha,baseKind:'live_attested_source_only',manifestSha:msha,sourceRoot:cand,files:cf.length,bytes,requestId:req.requestId,objectiveSha,receiptId:'candidate-'+hash([id,receiptId,msha,cand]),status:'candidate_review_only',authorityDigest:'b'.repeat(64),legacyApproval:false,productionPromotion:false,executionConfirmed:false,objectiveComplete:false}])
 };
 const observeNow=()=>{const before=[registry,rv,...(fs.existsSync(qfile)?[qfile]:[])].map(f=>sha(fs.readFileSync(f))),r=observe({profile,local,job,modules});assert.equal(r.executionAuthorized,false);assert.equal(r.legacyApproval,false);assert.equal(r.objectiveComplete,false);assert.deepEqual([registry,rv,...(fs.existsSync(qfile)?[qfile]:[])].map(f=>sha(fs.readFileSync(f))),before);assert.ok(!JSON.stringify(r).includes(d));return r};
 return {d,local,profile,inst,old,cand,id,review,hold,job,modules,registry,rv,attest,objective,candidate,observeNow,set,req,manifestSha,receiptId,qfile};
}
test('RIP closed/no Electron still verifies historical distinct HOLD and clean identity',t=>{const f=setup(t),v=f.observeNow();assert.equal(v.state,'not_attested');assert.equal(v.legacyHold,true);assert.equal(v.cleanId,f.id);assert.notEqual(v.cleanId,v.legacyId)});
test('opened UI flag does not change read-only evidence, no authority inferred',t=>{const f=setup(t),a=f.observeNow();process.env.BIM_TEST_RIP_OPEN='yes';t.after(()=>delete process.env.BIM_TEST_RIP_OPEN);assert.deepEqual(f.observeNow(),a)});
test('historical review only if no association',t=>{const f=setup(t);write(f.rv,{schema:'rip.project-review-associations/1',links:{}});assert.equal(f.observeNow().state,'historical_review_only')});
test('conflicting hold/clean identity rejected',t=>{const f=setup(t);const r=JSON.parse(fs.readFileSync(f.rv));r.links[f.hold.id].cleanId=f.hold.id;write(f.rv,r);assert.equal(f.observeNow().state,'evidence_unverified')});
test('generic identity not covered by R3, no fake capability',t=>{const f=setup(t);f.modules.P={policy:()=>({projectId:'local-'+'f'.repeat(64)})};assert.equal(f.observeNow().state,'capability_scope_missing')});
test('native R3 attestation verifies 22 fixture source entries and receipt only',t=>{const f=setup(t);f.attest();const v=f.observeNow();assert.equal(v.state,'base_attested_review_only');assert.equal(v.baseReceipt,f.receiptId);assert.equal(v.baseManifest,f.manifestSha)});
test('modified installed source invalidates attestation',t=>{const f=setup(t);f.attest();fs.appendFileSync(p.join(f.inst,'app.py'),'# modified');assert.equal(f.observeNow().state,'base_attestation_stale')});
test('corrupt historical manifest rejected',t=>{const f=setup(t);fs.appendFileSync(p.join(f.old,'app.py'),'# changed');assert.equal(f.observeNow().state,'base_attestation_unverified')});
test('prepared objective is not candidate admission or execution',t=>{const f=setup(t);f.attest();f.objective();const v=f.observeNow();assert.equal(v.state,'clean_objective_prepared');assert.equal(v.requestId,f.req.requestId);assert.ok(!JSON.stringify(v).includes(f.req.text))});
test('busy objective native operation is reconciled rather than duplicated',t=>{const f=setup(t);f.attest();f.objective('native_executing');assert.equal(f.observeNow().state,'pending_native_operation')});
test('candidate registered with native proof validates but never final',t=>{const f=setup(t);f.attest();f.objective();f.candidate();const v=f.observeNow();assert.equal(v.state,'candidate_review_only');assert.match(v.candidateReceipt,/^candidate-/)});
test('candidate changed bytes rejected',t=>{const f=setup(t);f.attest();f.objective();f.candidate();fs.appendFileSync(p.join(f.cand,'app.py'),'# changed');assert.equal(f.observeNow().state,'evidence_unverified')});
test('candidate wrong request or legacy promotion rejected or not accepted',t=>{const f=setup(t);f.attest();f.objective();f.candidate();f.set(l=>l.sourceRevisionCandidates[0].legacyApproval=true);assert.equal(f.observeNow().state,'evidence_unverified')});
test('pin checker errors do not produce proof',t=>{const f=setup(t);f.modules.verify=()=>{throw Error()};assert.equal(f.observeNow().state,'evidence_unverified')});
test('legacy admission invents execution flags denied',t=>{const f=setup(t),a=p.join(f.profile,'admissoes-bim-v1',f.job+'.json'),j=JSON.parse(fs.readFileSync(a));j.executed=true;write(a,j);assert.equal(f.observeNow().state,'evidence_unverified')});
test('exact production pinned native modules load only from canonical cloud fixture; mutation refused',t=>{
 const d=fs.realpathSync(fs.mkdtempSync(p.join(os.tmpdir(),'bim-pins-r8-')));t.after(()=>fs.rmSync(d,{recursive:true,force:true}));fs.mkdirSync(p.join(d,'mesas'));
 const {nativeModules,PINS}=require('../ccs-chat-r4/bim_rip_clean_observer.cjs');
 for(const name of Object.keys(PINS)){
  const src=fs.existsSync(p.join(SRC,'candidate',name))?p.join(SRC,'candidate',name):p.join(SRC,'original',name);
  fs.copyFileSync(src,p.join(d,name));assert.equal(sha(fs.readFileSync(p.join(d,name))),PINS[name])
 }
 const modules=nativeModules(d);modules.verify();assert.equal(typeof modules.S.status,'function');
 fs.appendFileSync(p.join(d,'rip-linked-source-preflight.cjs'),'\n// tamper');
 assert.throws(()=>modules.verify());assert.throws(()=>nativeModules(d));
});
