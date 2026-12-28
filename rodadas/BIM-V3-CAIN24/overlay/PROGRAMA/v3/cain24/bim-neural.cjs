'use strict';
const Lab=require('./R17/motores/laboratory'),{ReceiverNeural}=require('./receiver-neural-v2.cjs');
const features=['receipt-count','coordination-goal','budget','state-dimension','horizon','action-count','prerequisite-density','target-dimension'];
function cold(d){if(!d||Object.keys(d).sort().join(',')!=='descriptor,project,saved'||!/^project-[a-f0-9]{40}$/.test(d.project))throw Error('scope');const n=new ReceiverNeural(Lab,{receiver:'bim',project:d.project,features,verify:()=>false,saved:d.saved});if(n.receipts.length||n.w.functionalGuard!==null)throw Error('cold-only');return {snapshot:n.export(),score:n.score(d.descriptor),training:n.train()};}
let s='';process.stdin.setEncoding('utf8');process.stdin.on('data',x=>{s+=x;if(s.length>100000)process.exit(2)});process.stdin.on('end',()=>{try{console.log(JSON.stringify(cold(JSON.parse(s))))}catch(e){console.error(String(e.message).slice(0,160));process.exitCode=1}});
