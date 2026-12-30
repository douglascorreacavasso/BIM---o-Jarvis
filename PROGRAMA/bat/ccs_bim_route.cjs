'use strict';
// Adapter-only, reuse installed and explicitly pinned CCS. No actions.
const fs=require('fs'),crypto=require('crypto');
const inp=JSON.parse(fs.readFileSync(0,'utf8'));
if(!inp||typeof inp.text!=='string'||inp.text.length>500||typeof inp.motor!=='string'||!/^[a-f0-9]{64}$/.test(inp.sha))throw Error('Entrada inválida');
const data=fs.readFileSync(inp.motor);
if(crypto.createHash('sha256').update(data).digest('hex')!==inp.sha)throw Error('CCS divergente');
const M=require(inp.motor);
const allowed=['greeting','thanks','farewell','ack','help','tasks','tools','history','computer','mission','status','unknown'];
const learned=Object.create(null);
for(const [phrase,id] of Object.entries(inp.aliases||{})){
 if(typeof phrase!=='string'||phrase.length>500||!allowed.includes(id)||!/^[-a-z0-9 ]+$/.test(phrase))throw Error('Alias inválido');
 learned[M.norm(phrase)]=id;
}
const falas=allowed.map(id=>({id:id==='unknown'?'nao_entendi':id,acao:'so_texto',texto:id,gatilhos:[]}));
const conv=M.criar({tipo:'interno',dados:{},falas,frases_aprendidas:learned});
const r=conv.responder(conv.inicio().estado,inp.text);
const hit=r.respostas.find(x=>allowed.includes(x.fala)&&x.acao==='so_texto'&&!x.naoEntendeu);
process.stdout.write(JSON.stringify({intent:hit?hit.fala:'unknown',engine:'CCS.motor.js'}));
