import fs from 'node:fs';
import assert from 'node:assert/strict';
const js=fs.readFileSync(new URL('../conversa_orbital/orbital.js',import.meta.url),'utf8');
new Function(js);
const registrar=Function(js.slice(js.indexOf('  function registrarPedido('),js.indexOf('  function mensagem('))+';return registrarPedido')();
const hist=Array.from({length:15},(_,i)=>({quem:'bim',fala:String(i)}));
const anterior=registrar(hist,'pedido novo');
assert.equal(anterior.length,12);
assert.equal(anterior[0].fala,'3');
assert.equal(anterior.at(-1).fala,'14');
assert.equal(hist.at(-1).fala,'pedido novo');
assert.equal(registrar([],'primeiro').length,0);
console.log('5 verificações de contexto aprovadas.');

const resumo=Function(js.slice(js.indexOf('  function resumoContexto('),js.indexOf('  function atualizarContexto('))+';return resumoContexto')();
assert.equal(resumo(null).pct,null);
assert.equal(resumo({tokens_entrada:1000,tokens_saida:24,contexto_solicitado:4096}).pct,25);
assert.equal(resumo({tokens_entrada:0,tokens_saida:0,contexto_solicitado:4096}).pct,0);
assert.equal(resumo({tokens_entrada:4096,tokens_saida:200,contexto_solicitado:4096}).pct,100);
assert.equal(resumo({tokens_entrada:1000,contexto_solicitado:4096}).pct,null);
assert.equal(resumo({tokens_entrada:'100',tokens_saida:30,contexto_solicitado:4096}).pct,null);
assert.equal(resumo({tokens_entrada:100,tokens_saida:30,contexto_solicitado:0}).pct,null);
assert.equal(resumo({tokens_entrada:100,tokens_saida:30}).total,130);
console.log('8 verificações de métricas de contexto aprovadas.');

assert.equal(resumo({tentativas_modelo:3}).tentativas,3);
assert.equal(resumo({tentativas_modelo:0}).tentativas,0);
assert.equal(resumo({tentativas_modelo:-1}).tentativas,null);
assert.equal(resumo({tentativas_modelo:1.5}).tentativas,null);
assert.equal(resumo({tentativas_modelo:'2'}).tentativas,null);
assert.equal(resumo(null).tentativas,null);

const rotulo=Function(js.slice(js.indexOf('  function rotuloModoInformado('),js.indexOf('  function atualizarModoInformado('))+';return rotuloModoInformado')();
assert.equal(rotulo(null),'Não informado');
assert.equal(rotulo({rotulo:'Modo normal'}),'Modo normal');
assert.equal(rotulo({rotulo:'Modo profundo solicitado; não ativo'}),'Modo profundo solicitado; não ativo');
assert.equal(rotulo({rotulo:42}),'Não informado');
assert.equal(rotulo({rotulo:'a'.repeat(300)}).length,220);

const diag=Function(js.slice(js.indexOf('  function diagnosticoTentativa('),js.indexOf('  function atualizarDiagnostico('))+';return diagnosticoTentativa')();
assert.equal(diag(null).tentativas,null);
assert.equal(diag({tentativas_modelo:0,tempo_maestro_s:0}).segundos,0);
assert.equal(diag({tentativas_modelo:3,tempo_maestro_s:12.4}).tentativas,3);
assert.equal(diag({tempo_maestro_s:Infinity}).segundos,null);
assert.equal(diag({modelos_tentados:[null,{modelo:'A',ok:false},{modelo:'B',ok:true},{modelo:'C',ok:'sim'}]}).cadeia,'A (falhou) → B (OK)');
assert.equal(diag({modelos_tentados:[]}).cadeia,'—');
