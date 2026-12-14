import fs from 'node:fs';
const src=fs.readFileSync(new URL('../conversa_orbital/orbital.js',import.meta.url),'utf8');
const helpers=src.slice(src.indexOf('  function tamanhoPedido'),src.indexOf('  async function enviar(texto)'));
Function(helpers+"let checks=0;for(const [n,ok] of [[1499,true],[1500,true],[1501,false]])for(const c of ['a','🌀']){if(pedidoCabe(c.repeat(n))!==ok)throw Error('limite');checks++}for(const n of [1,100,1400,1500,12000]){const a=montarPreviaAnexo('🌀'.repeat(200),'ç'.repeat(n));if(!pedidoCabe(a.pedido)||a.total!==n||a.lidos>n||a.parcial!==(a.lidos<n))throw Error('prévia');if(a.parcial&&!a.pedido.includes('não é o arquivo completo'))throw Error('aviso');checks++}console.log(JSON.stringify({checks}));")();
