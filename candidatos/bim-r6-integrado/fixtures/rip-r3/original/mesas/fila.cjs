'use strict'
/* RIP · no máximo 3 trabalhos pesados ao mesmo tempo (Continuar, Ajustes e Melhorias dividem as mesmas vagas).
   O mesmo projeto nunca roda duas vezes junto: o segundo pedido é recusado na hora. */
const LIMITE=3
function criar(limite=LIMITE){
 const rodando=new Map(),espera=[]
 const anda=()=>{while(rodando.size<limite&&espera.length){const x=espera.shift();rodando.set(x.chave,x);x.ir()}espera.forEach((x,i)=>x.aviso&&x.aviso(i+1))}
 async function entrar(chave,fn,{aviso,nome}={}){
  if(rodando.has(chave)||espera.some(x=>x.chave===chave))throw Error('Este projeto já está rodando. Espere terminar.')
  await new Promise(ir=>{espera.push({chave,nome:nome||chave,aviso,ir});anda()})
  try{return await fn()}finally{rodando.delete(chave);anda()}
 }
 return {entrar,estado:()=>({limite,rodando:[...rodando.values()].map(x=>({chave:x.chave,nome:x.nome})),espera:espera.map(x=>({chave:x.chave,nome:x.nome}))})}
}
module.exports={...criar(),criar,LIMITE}
