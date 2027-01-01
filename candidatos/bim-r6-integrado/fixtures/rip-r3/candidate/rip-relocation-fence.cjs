'use strict';
const crypto=require('node:crypto'),p=require('node:path'),L=require('./rip-project-links.cjs');
const pending=new Set();let migration=false;
function action(){if(migration)throw Error('Revinculo em andamento; aguarde.');const id=crypto.randomUUID();pending.add(id);return ()=>pending.delete(id)}
function relocation(){if(migration||pending.size)throw Error('Outra operacao nativa em andamento; aguarde.');migration=true;return ()=>{migration=false}}
function status(){return {pending:pending.size}}
function assertCurrentRoot(profile,root){if(!root)return;for(const link of Object.values(L.load(profile)))for(const ev of [...(link.relocations||[]),...(link.sourceRevisions||[]).map(x=>({oldRoot:x.previousSource?.root})).filter(x=>x.oldRoot),...(link.sourceRevisionCandidates||[]).filter(x=>x.status==='candidate_review_only').map(x=>({oldRoot:x.sourceRoot}))]){const r=p.relative(ev.oldRoot,root);if(!r||r!=='..'&&!r.startsWith('..'+p.sep)&&!p.isAbsolute(r))throw Error('Fonte anterior revinculada; selecione o projeto novamente antes de operar.');}}
module.exports={action,relocation,status,assertCurrentRoot};
