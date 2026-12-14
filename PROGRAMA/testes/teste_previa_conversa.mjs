import fs from 'node:fs';
import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('../conversa_orbital/orbital.js',import.meta.url),'utf8');
const vigente=Function(src.slice(src.indexOf('  function previaVigente('),src.indexOf('  async function abrirPrevia('))+';return previaVigente')();
assert.equal(vigente(1,1),true);
assert.equal(vigente(1,2),false);
assert.ok(src.includes('texto.textContent=r.texto'));
assert.ok(src.includes('if(!previaVigente(sessao,geracaoConversa))return'));
console.log('4 verificações da prévia aprovadas.');

const valida=Function(src.slice(src.indexOf('  function paginaValida('),src.indexOf('  async function abrirPrevia('))+';return paginaValida')();
const p={ok:true,texto:'teste',versao:'v',inicio:0,fim:5,total_bytes:10,proximo:5};
assert.equal(valida(p,0),true);
assert.equal(valida({...p,proximo:0},0),false);
assert.equal(valida({...p,proximo:7},0),false);
assert.equal(valida(p,5),false);
assert.equal(valida({...p,inicio:5,fim:10,proximo:null},5),true);
assert.equal(valida({...p,versao:''},0),false);
console.log('6 verificações de paginação aprovadas.');
