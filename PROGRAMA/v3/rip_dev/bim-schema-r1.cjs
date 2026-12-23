'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto'),http=require('http');
const ID='bim-v3-r1',OBJECTIVE='BIM V3 - gerenciador local modular: primeira rodada de schema e manifesto',OP='bim.v3.compile.r1';
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
let active=false;
function request(port,token,route,payload){return new Promise((resolve,reject)=>{const b=payload===undefined?null:Buffer.from(JSON.stringify(payload));const req=http.request({host:'127.0.0.1',port,path:route,method:b?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json',...(b?{'Content-Length':b.length}:{})},timeout:5000},res=>{let chunks=[],size=0;res.on('data',c=>{size+=c.length;if(size>100000)req.destroy(Error('Resposta excede limite'));else chunks.push(c)});res.on('end',()=>{try{if(res.statusCode>=300)throw Error('New API HTTP '+res.statusCode);resolve(JSON.parse(Buffer.concat(chunks)))}catch(e){reject(e)}})});req.on('error',reject);req.on('timeout',()=>req.destroy(Error('Timeout')));req.end(b||undefined)})}
async function run(app,registry,d){
 const e=registry.read(app).find(x=>x.id===d.id),port=Number(process.env.RIP_BIM_PORT),token=process.env.RIP_BIM_TOKEN,digest=process.env.RIP_BIM_RECIPE_SHA;
 if(process.env.RIP_BIM_ENABLED!=='1'||!e||Object.keys(d).sort().join(',')!=='confirmed,id'||d.id!==ID||d.confirmed!==true||e.objective!==OBJECTIVE||e.provenance!=='RIP Bancada Dossiê Multimídia — candidata local'||!e.evidence.includes(digest)||!Number.isInteger(port)||port<1024||port>65535||!token||token.length<20||!/^[a-f0-9]{64}$/.test(digest)||fs.realpathSync(e.root)!==fs.realpathSync(process.env.RIP_BIM_ROOT))throw Error('Projeto BIM não autorizado ou referência divergente');
 const out=p.join(app.getPath('userData'),'bim-v3-r1-generated');
 if(e.status==='rip-bim-schema-verified'){for(const [n,h] of Object.entries(e.bim.files))if(sha(fs.readFileSync(p.join(out,n)))!==h)throw Error('Artefato divergente');return {...e.bim,idempotent:true}}
 if(e.status!=='queued'||active||fs.existsSync(out))throw Error('Projeto ainda não está na fila limpa');
 active=true;
 try{
  const q=await request(port,token,'/api/jobs',{operation:OP,input:{recipe_sha256:digest}});if(!/^[a-f0-9-]{12,80}$/.test(q.id))throw Error('Job inválido');
  let job;for(let i=0;i<120;i++){job=await request(port,token,'/api/jobs/'+q.id);if(!['queued','running'].includes(job.status))break;await new Promise(r=>setTimeout(r,125))}
  const x=job?.result;
  if(job?.status!=='completed'||x?.schema!=='bim.v3.compile-result.r1'||x.recipe_sha256!==digest||x.activated!==false||x.proof.db_count!==11||x.proof.migration_idempotent!==true||x.proof.ledger_append_only!==true||x.native_gate!==true||Object.keys(x.files).sort().join(',')!=='manifest.json,migration.py')throw Error('Recibo incompleto');
  for(const [n,s] of Object.entries(x.files))if(typeof s!=='string'||s.length>40000||sha(s)!==x.hashes[n])throw Error('Arquivo inválido');
  fs.mkdirSync(out);for(const [n,s] of Object.entries(x.files))fs.writeFileSync(p.join(out,n),s,{flag:'wx',encoding:'utf8'});
  const result={schema:'rip.bim.v3-r1-proof',job_id:q.id,recipe_sha256:digest,files:x.hashes,db_count:11,native_gate:true,migration_idempotent:true,ledger_append_only:true,activated:false,scope:'Generated schema and manifest only; no installation or autonomous general program generation.'};
  registry.recordBim(app,ID,result);return {...result,idempotent:false}
 }finally{active=false}
}
module.exports={ID,OBJECTIVE,run};
