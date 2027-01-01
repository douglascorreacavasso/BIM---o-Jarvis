'use strict';
const fs=require('node:fs'),p=require('node:path'),crypto=require('node:crypto');
const schema='rip.bim-task-admission/1';
function plain(dir){const s=fs.lstatSync(dir);if(!s.isDirectory()||s.isSymbolicLink()||p.resolve(fs.realpathSync(dir)).toLowerCase()!==p.resolve(dir).toLowerCase())throw Error('invalid directory');return dir}
function read(f){const s=fs.lstatSync(f);if(!s.isFile()||s.isSymbolicLink()||s.size>65536)throw Error('invalid record');return JSON.parse(fs.readFileSync(f,'utf8'))}
function atomic(f,x){const tmp=f+'.'+crypto.randomUUID()+'.tmp';fs.writeFileSync(tmp,JSON.stringify(x,null,2),{flag:'wx'});fs.renameSync(tmp,f)}
function valid(x){return x&&Object.keys(x).sort().join(',')==='id,label,objective,security_hold'&&typeof x.id==='string'&&/^[a-z][a-z0-9-]{2,63}$/.test(x.id)&&typeof x.label==='string'&&/^[A-Za-z][A-Za-z0-9 -]{1,59}$/.test(x.label)&&!/[. ]$/.test(x.label)&&!(/^(con|prn|aux|nul|com[1-9]|lpt[1-9])$/i.test(x.label))&&typeof x.objective==='string'&&x.objective.length>5&&x.objective.length<=500&&!(/[\x00-\x1f]/.test(x.objective))&&typeof x.security_hold==='boolean'}
function events(dir){
 const base=p.join(dir,'Projetos'),ledger=p.join(dir,'admissoes-bim-v1');if(!fs.existsSync(ledger))return [];
 plain(base);plain(ledger);const out=[];
 for(const f of fs.readdirSync(ledger).filter(x=>/^[a-z][a-z0-9-]{2,63}\.json$/.test(x)).slice(0,128))try{
  const r=read(p.join(ledger,f));if(r.schema!==schema||!valid(r.request)||r.request.id+'.json'!==f||r.admitted_for_development!==false)continue;
  const root=p.join(base,r.request.label);plain(root);const ficha=read(p.join(root,'RIP-ESTUDO','01-FICHA-BIM.json'));
  if(ficha.entries?.[0]?.id!==r.request.id||ficha.entries[0].objetivo!==r.request.objective)continue;
  out.push({root,op:'Projeto recebido do BIM para revisão',at:r.at,origin:'BIM',admission:r});
 }catch{}
 return out.sort((a,b)=>b.at-a.at);
}
function merged(dir,history){return [...events(dir),...history]}
function admit(dir,x){
 if(!valid(x))throw Error('invalid task metadata');
 plain(dir);const base=plain(p.join(dir,'Projetos'));const ledger=p.join(dir,'admissoes-bim-v1');fs.mkdirSync(ledger,{recursive:true});plain(ledger);
 const record=p.join(ledger,x.id+'.json'),root=p.join(base,x.label);
 if(fs.existsSync(record)){const old=read(record);if(JSON.stringify(old.request)!==JSON.stringify(x)||!events(dir).some(e=>e.admission.receipt_id===old.receipt_id))throw Error('conflicting task');return old}
 if(fs.existsSync(root))throw Error('project label already exists; no overwrite');
 const at=Date.now();const rid=crypto.randomUUID();fs.mkdirSync(root);
 const study=p.join(root,'RIP-ESTUDO');fs.mkdirSync(study);
 atomic(p.join(study,'01-FICHA-BIM.json'),{entries:[{id:x.id,programa:x.label,objetivo:x.objective,origem:'BIM',status:x.security_hold?'aguardando revisão de segurança':'aguardando revisão técnica',admitted_for_development:false}]});
 atomic(p.join(study,'02-INVENTARIO-BIM.json'),{metadata_only:true,files_received:0,executed:false});
 fs.writeFileSync(p.join(root,'TAREFA.md'),'# '+x.label+'\n\n'+x.objective+'\n\nRegistro de tarefa: nenhum arquivo executável recebido, executado ou liberado. Revisão de fonte e proveniência pendente.\n',{flag:'wx'});
 const r={schema,receipt_id:rid,at,request:x,project_id:'local-'+crypto.createHash('sha256').update(p.resolve(root).toLowerCase()).digest('hex'),status:'pending_review',registered_in_rip:true,admitted_for_development:false,files_received:0,executed:false};
 atomic(record,r);
 if(!events(dir).some(e=>e.admission.receipt_id===rid))throw Error('native admission readback failed');
 return r;
}
module.exports={admit,events,merged};
if(require.main===module){
 try{if(process.argv.length!==2)throw Error('no arbitrary paths');const dir=p.join(process.env.APPDATA,'RIP Studio Alpha10 Piloto');const b=fs.readFileSync(0,'utf8');if(b.length>4000)throw Error('request too large');
 const r=admit(dir,JSON.parse(b));console.log(JSON.stringify(r));}
 catch(e){console.error(String(e.message));process.exitCode=1}
}
