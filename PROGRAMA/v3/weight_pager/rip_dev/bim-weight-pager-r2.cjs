'use strict';
const fs=require('fs'),p=require('path'),crypto=require('crypto'),http=require('http');
const ID='bim-v3-r1',OP='bim.v3.weight-pager.contract.r2',sha=x=>crypto.createHash('sha256').update(x).digest('hex');
let active=false;
function request(port,token,path,data){return new Promise((resolve,reject)=>{const b=data===undefined?null:Buffer.from(JSON.stringify(data));const req=http.request({host:'127.0.0.1',port,path,method:b?'POST':'GET',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json',...(b?{'Content-Length':b.length}:{})},timeout:5000},res=>{const chunks=[];let n=0;res.on('data',b=>{n+=b.length;if(n>100000)req.destroy(Error('Resposta extensa'));else chunks.push(b)});res.on('end',()=>{try{if(res.statusCode>=300)throw Error('HTTP '+res.statusCode);resolve(JSON.parse(Buffer.concat(chunks)))}catch(e){reject(e)}})});req.on('error',reject);req.on('timeout',()=>req.destroy(Error('Timeout')));req.end(b||undefined)})}
async function run(app,registry,d){
 const row=registry.read(app).find(x=>x.id===ID),hash=process.env.RIP_BIM_PAGER_HASH,port=Number(process.env.RIP_BIM_PAGER_PORT),token=process.env.RIP_BIM_PAGER_TOKEN;
 if(process.env.RIP_BIM_PAGER_ENABLED!=='1'||!row||Object.keys(d).sort().join(',')!=='confirmed,id,recipe_sha256'||d.id!==ID||d.confirmed!==true||d.recipe_sha256!==hash||!token||token.length<20||!Number.isInteger(port)||port<1024||port>65535||!row.bim||row.bim.schema!=='rip.bim.v3-r1-proof'||fs.realpathSync(row.root)!==fs.realpathSync(process.env.RIP_BIM_PAGER_ROOT))throw Error('Contrato R2 não confirmado ou R1 ausente');
 const output=p.join(app.getPath('userData'),'bim-v3-r2-pager-contract');
 if(row.status==='rip-bim-pager-contract-verified'){for(const [n,h] of Object.entries(row.pager.files))if(sha(fs.readFileSync(p.join(output,n)))!==h)throw Error('Recibo divergente');return {...row.pager,idempotent:true}}
 if(row.status!=='rip-bim-schema-verified'||active||fs.existsSync(output))throw Error('R1 precisa estar completo no escopo de schema');
 active=true;try{
 const q=await request(port,token,'/api/jobs',{operation:OP,input:{recipe_sha256:hash}});if(!/^[a-f0-9-]{12,80}$/.test(q.id))throw Error('Job inválido');
 let job;for(let i=0;i<240;i++){job=await request(port,token,'/api/jobs/'+q.id);if(!['queued','running'].includes(job.status))break;await new Promise(r=>setTimeout(r,125))}
 const x=job?.result;if(job?.status!=='completed'||x?.schema!=='bim.weight-pager.compile-result.r2'||x.recipe_sha256!==hash||x.backend_available!==false||x.tensor_paging_proven!==false||x.physical_ab_verified!==false||x.original_recovered!==false||x.native_gate!==true||x.tests<20||Object.keys(x.files).sort().join(',')!=='weight-pager-contract.json,weight_pager_gate.py')throw Error('Recibo incompatível');
 for(const [n,s] of Object.entries(x.files))if(typeof s!=='string'||s.length>40000||sha(s)!==x.hashes[n])throw Error('Hash divergente');
 fs.mkdirSync(output);for(const [n,s] of Object.entries(x.files))fs.writeFileSync(p.join(output,n),s,{flag:'wx',encoding:'utf8'});
 const result={schema:'rip.bim.weight-pager.contract.r2',job_id:q.id,recipe_sha256:hash,files:x.hashes,logical_tests:x.tests,native_gate:true,backend_available:false,tensor_paging_proven:false,physical_ab_verified:false,original_recovered:false,model_inference_executed_by_this_job:false,scope:'Contract and refusal gates only; no model weight paging, no heavy run, no install'};
 registry.recordBimPager(app,ID,result);return {...result,idempotent:false};
 }finally{active=false}
}
module.exports={run,ID};
