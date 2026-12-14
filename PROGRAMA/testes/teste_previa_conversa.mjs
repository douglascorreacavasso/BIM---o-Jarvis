import fs from 'node:fs';
import assert from 'node:assert/strict';
const src=fs.readFileSync(new URL('../conversa_orbital/orbital.js',import.meta.url),'utf8');
const vigente=Function(src.slice(src.indexOf('  function previaVigente('),src.indexOf('  async function abrirPrevia('))+';return previaVigente')();
assert.equal(vigente(1,1),true);
assert.equal(vigente(1,2),false);
assert.ok(src.includes('texto.textContent=r.texto'));
assert.ok(src.includes('if(!previaVigente(sessao,geracaoConversa))return'));
console.log('4 verificações da prévia aprovadas.');
