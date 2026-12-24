// DOM contract test, not a real browser. Exact R16.3 panel function and native get/post executed.
const fs=require('node:fs'),vm=require('node:vm'),assert=require('node:assert/strict');
const base=process.argv[2],tasks=JSON.parse(fs.readFileSync(process.argv[3],'utf8'));
const src=fs.readFileSync('v3.js','utf8');
const io=src.slice(src.indexOf('async function get('),src.indexOf('function add('));
const panel=src.slice(src.indexOf('async function renderR163('),src.indexOf('async function renderManager('));
assert.ok(panel.startsWith('async function renderR163'));
const elements=new Map();
class Element {
  constructor(tag){this.tagName=tag;this.children=[];this._text='';this._id='';this.checked=false;this.disabled=false;}
  set id(x){this._id=x;elements.set(x,this)}get id(){return this._id}
  set textContent(x){this._text=String(x);this.children=[]}get textContent(){return this._text+this.children.map(x=>typeof x==='string'?x:x.textContent).join('')}
  append(...nodes){this.children.push(...nodes)}
  prepend(...nodes){this.children.unshift(...nodes)}
  setAttribute(){}
}
const document={createElement:t=>new Element(t),createTextNode:t=>String(t)}
const ctx=vm.createContext({document,fetch:(u,o={})=>fetch(base+u,{...o,headers:{...(o.headers||{}),...(o.method==='POST'?{Origin:base}:{})}})});
const root=new Element('root');
const gates=[];const check=(n,c)=>{assert.ok(c,n);gates.push(n)};
(async()=>{
 await vm.runInContext(io+panel+'; renderR163',ctx)(root);
 const E=x=>elements.get(x);
 check('frontend_dom_panel',E('r163Panel')&&root.textContent.includes('somente proposta'));
 check('frontend_dom_consent_disabled',E('r163Register').disabled&&E('r163Prioritize').disabled);
 E('r163Consent').checked=true;E('r163Consent').onchange();
 check('frontend_dom_accept_enables',!E('r163Register').disabled&&!E('r163Prioritize').disabled);
 E('r163File').files=[{size:JSON.stringify(tasks).length,text:async()=>JSON.stringify(tasks)}];await E('r163Register').onclick();
 check('frontend_actual_http_register',JSON.parse(E('r163Result').textContent).registered===tasks.length);
 E('r163Request').value='fixture-ui-dom-01';await E('r163Prioritize').onclick();
 let r=JSON.parse(E('r163Result').textContent);
 check('frontend_actual_http_batch',JSON.stringify(r.proposals.map(p=>p.id))===JSON.stringify(['b-short','c-short'])&&!r.dispatch_executed);
 check('frontend_render_text_only',E('r163Result').textContent.includes('<img src=x onerror=alert(1)>')&&E('r163Result').children.length===0&&!panel.includes('innerHTML'));
 await E('r163Prioritize').onclick();r=JSON.parse(E('r163Result').textContent);
 check('frontend_replay',r.idempotent===true);
 E('r163-seconds').value='9999';E('r163Request').value='fixture-ui-dom-02';await E('r163Prioritize').onclick();
 check('frontend_displays_negative',E('r163Result').textContent.includes('Budget bounds'));
 E('r163Consent').checked=false;E('r163Consent').onchange();
 check('frontend_disables_after_revoke',E('r163Register').disabled&&E('r163Prioritize').disabled);
 console.log(JSON.stringify({tests:gates.length,passed:gates.length,gates,method:'exact panel/native fetch handlers, Node DOM fixture + real loopback HTTP; not browser layout/rendering'},null,2));
})().catch(e=>{console.error(e);process.exit(1)});

