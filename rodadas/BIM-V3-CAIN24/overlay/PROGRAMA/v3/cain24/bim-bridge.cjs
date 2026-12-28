"use strict";
const R19=require("./R19/engine/contract"),R24=require("./R24/engine/planner"),R22=require("./R22/engine/planner"),W=require("./receiver");
let s="";
process.stdin.setEncoding("utf8");process.stdin.on("data",c=>{s+=c;if(s.length>180000)process.exit(2)});process.stdin.on("end",()=>{
 try{
  const x=JSON.parse(s);if(!x||!["adaptive","legacy"].includes(x.mode)||!x.request||!x.flags||!["authorized","verified","proposalOnly"].every(k=>x.flags[k]===true))throw Error("gate contract");
  // R19 accepts Boolean requests only. The actual planning fallback is independent A*,
  // wrapped with R24 accounting, not a claim that R19 understands v3 plans.
  const gate=R19.create().request({version:2,id:"bim-gate",goal:"metacriar",context:{n:3,examples:Array.from({length:8},(_,row)=>({row,value:Number(row===7)}))},constraints:{budget:100000,maxNodes:31}});
  const a=gate.alternatives.find(z=>z.mask===128);if(!a)throw Error("R19 eligibility abstained");
  const q=R22.validate(x.request);
  let r=x.mode==="adaptive"?R24.create(x.memory||{}).request(q):{...R24.accountBase(q,W.astar),route:"legacy_r19_guarded_bim_baseline"};
  console.log(JSON.stringify({ok:true,result:r,gate:{mask:a.mask,ast:a.ast,used:gate.used,method:gate.method},scope:"typed proposal only"}))
 }catch(e){console.log(JSON.stringify({ok:false,error:String(e.message||e).slice(0,160)}));process.exitCode=1}
});
