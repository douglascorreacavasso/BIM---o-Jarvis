'use strict';
// Native-only grant audit. Never creates, dispatches, edits or reuses a grant.
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),ok=(x,m)=>{if(!x)throw Error(m)};
const PLAYER='local-4e7fa8b1061c6071da63b52e7ea431f5ffa85be3bf502c3e62afd4316beaad0e',CLEAN='local-21f9ca585a688e2f9fdd319bb68f81309db056addedbad13f59ea8482003018b',HOLD='local-009001df025f8cea99bdd54dacc75ddc5f0b0b838e7f4f6acb8ce1a2137770ac';
const KNOWN={
'5142e59a34673916bf940a8130f9748cf566eb1c730132d27fa6f38e3f5994eb':{key:'player',provider:'player_uv_reconcile',projectId:PLAYER,revision:16,receipt:true},
'e8db8dbabca698561aa08a0941ec215c363ddf148ce5debefa97d3b7be0a208e':{key:'megavisi',provider:'megavisi_clean_icon_fixture',projectId:HOLD,revision:4,receipt:false},
'f532b21e828d6b11820b2bea5c7638a8c8c4b044a0928a082ae55ce73bd7c5e8':{key:'megavisi',provider:'megavisi_clean_icon_fixture_v2',projectId:HOLD,revision:4,receipt:true}};
function read(f,pin){const st=fs.lstatSync(f);ok(st.isFile()&&!st.isSymbolicLink()&&fs.realpathSync(f).toLowerCase()===p.resolve(f).toLowerCase()&&st.size<4e6,'invalid authority file');const b=fs.readFileSync(f);if(pin)ok(sha(b)===pin,'authority pin mismatch');return b}
function authorityCore({native,profile,local=process.env.LOCALAPPDATA},details,mode){
 if(mode==='revision'){
  const L=require('./rip-project-links.cjs'),link=L.load(profile)[details.projectId];
  ok(link&&link.source?.kind==='local-independent-source'&&link.projectId===details.projectId&&details.projectId==='local-'+sha(p.resolve(link.installation).toLowerCase()),'unregistered revision authority');
  ok(link.receiptId===details.priorReceiptId&&link.source.manifestSha===details.priorManifestSha&&L.same(link.source.root,details.oldRoot),'stale revision authority');
 }else ok([PLAYER,CLEAN].includes(details.projectId),'unregistered relocation authority');
 const status=native.relocationAuthority();ok(Array.isArray(status.active)&&Array.isArray(status.bindings),'missing native ledger');
 const root=p.join(local,'RIP-R4-proativo-20261231','BIM-RIP-recuperacao-R1'),reg=p.join(root,'provider-registry-r2'),entry=p.join(root,'rip-recovery-entry.cjs');
 const pin='2dc09b78beb38e86f8696fc925cf8723176c6ec9fb2f468bc9a187976381f0ea';read(entry,pin);
 const registryPin='419a578f5ef363751b5a35818da4db008e64982383f44fe6db450369c4fb2912';read(p.join(reg,'rip-provider-registry.cjs'),registryPin);
 const gatewayPin='224198e1dc1522a00a1257bbb08da6e98346d4c88f2976aae6f38c43ce7c80df';read(p.join(__dirname,'rip-bim-provider-gateway-r2.cjs'),gatewayPin);
 const R=require(entry),names=d=>{const dir=p.join(reg,d);ok(fs.realpathSync(dir).toLowerCase()===p.resolve(dir).toLowerCase(),'redirected ledger');return fs.readdirSync(dir).sort()};
 const ids=Object.keys(KNOWN).sort(),expected=ids.map(id=>id+'.json');
 ok(JSON.stringify(names('grants'))===JSON.stringify(expected)&&JSON.stringify(names('claims'))===JSON.stringify(expected)&&JSON.stringify(names('receipts'))===JSON.stringify(ids.filter(id=>KNOWN[id].receipt).map(id=>id+'.json')),'unknown/incomplete provider ledger; manual audit required');
 const facts=[];
 for(const id of ids){const k=KNOWN[id],g=read(p.join(reg,'grants',id+'.json')),c=read(p.join(reg,'claims',id+'.json')),grant=R.unseal(JSON.parse(g)),claim=R.unseal(JSON.parse(c));
  ok(grant.schema==='bim-rip.provider-grant/2'&&grant.allowed===true&&grant.fixtureOnly===true&&grant.production===false&&grant.request.actionId===id&&grant.request.key===k.key&&grant.request.provider===k.provider&&R.hash(grant.request)===R.hash(claim),'authority scope/claim mismatch');
  let receiptSha=null;if(k.receipt){const b=read(p.join(reg,'receipts',id+'.json')),r=R.unseal(JSON.parse(b));ok(r.schema==='rip.provider-receipt/2'&&r.production===false&&r.objectiveComplete===false&&r.scope.projectId===k.projectId&&r.scope.revision===k.revision&&r.scope.fixtureOnly===true&&r.scope.production===false&&R.hash(r.request)===R.hash(claim),'invalid fixture receipt');receiptSha=sha(b)}
  // Even a claim without receipt is no-replay; old HOLD fixture is not this clean project.
  facts.push({id,projectId:k.projectId,revision:k.revision,fixtureOnly:true,claimed:true,receiptSha,grantSha:sha(g),claimSha:sha(c),reusable:false});
 }
 const qpath=p.join(profile,'project-dialogue-v1',sha(details.projectId)+'.json');
 let dialogue=null;if(fs.existsSync(qpath)){const b=read(qpath),q=JSON.parse(b);ok(q.projectId===details.projectId,'dialogue mismatch');dialogue={sha:sha(b),revision:q.revision,pending:q.pending?.phase||null};
  if(mode==='revision'){
   const Q=require('./rip-objective-queue.cjs');ok(q.schema==='rip.project-dialogue/1'&&Number.isSafeInteger(q.revision),'invalid native dialogue');Q.normalize(q);
   const open=q.objectives.filter(x=>!x.archived&&Q.OPEN.has(x.phase));
   if(details.kind==='baseline')ok(!open.length&&!q.pending,'active objective must be reconciled before new baseline');
   else {
    const a=q.pending,ref=details.requestRef;
    ok(details.kind==='candidate'&&a?.phase==='prepared'&&a.route==='improve'&&open.length===1&&q.selectedId===a.requestId&&ref?.requestId===a.requestId&&ref.objectiveSha===sha(a.text)&&!a.handoffId&&!a.planToken&&!a.opNonce&&!a.nativeRoot&&!open[0].handoffId&&!open[0].lastReceipt&&!open[0].receiptHistory?.length,'fresh selected native objective required; old grants cannot be reused');
   }
  }else if(details.projectId===PLAYER)ok(q.revision>16,'old fixture revision not superseded');}
 else ok(mode==='revision'?details.kind==='baseline':details.projectId!==PLAYER,'native dialogue absent');
 const fence=require('./rip-relocation-fence.cjs').status();const queue=require('./mesas/fila.cjs').estado();const clear=status.active.length===0&&status.bindings.length===0&&fence.pending===0&&queue.rodando.length===0&&queue.espera.length===0;
 return {clear,digest:sha(JSON.stringify({authorityVersion:2,status,facts,dialogue,details,fence,queue})),facts,dialogue,holdUnaffected:true};
}
function authority(ctx,details){return authorityCore(ctx,details,'legacy')}
function revisionAuthority(ctx,details){return authorityCore(ctx,details,'revision')}
module.exports={authority,revisionAuthority,PLAYER,CLEAN,HOLD};
