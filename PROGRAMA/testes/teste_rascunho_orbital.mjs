import fs from 'node:fs';
const src=fs.readFileSync(new URL('../conversa_orbital/orbital.js',import.meta.url),'utf8');
Function(src.slice(src.indexOf('  function recuperarRascunho'),src.indexOf('  async function enviar(texto)'))+"let n=0;for(const [atual,texto,esperado] of [['','pedido','pedido'],['   ','pedido','pedido'],['rascunho','pedido','rascunho'],['  rascunho  ','pedido','  rascunho  '],['','ação 🌀','ação 🌀']]){if(recuperarRascunho(atual,texto)!==esperado)throw Error('rascunho perdido');n++}console.log(JSON.stringify({checks:n}));")();
