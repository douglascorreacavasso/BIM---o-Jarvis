/* GUIA do Feitiço Guiado (Claude, 02/12/2026) — o padrão comum pedido pelo doug para os programas:
   1) tela de abertura (splash) com o ícone e uma animação lenta da mandala;
   2) tutorial OBRIGATÓRIO na primeira vez de cada tela (pode ser falado com a voz feminina ou masculina do HIPNO·LAB);
   3) AULA estilo jogo: lições com missões, pontos e níveis. Ao entrar no modo aula, os dados da tela são trocados por
      dados de EXEMPLO (nada é gravado de verdade). Dá para pular para qualquer lição e voltar de onde parou. Sair da aula
      volta ao modo normal com os seus dados reais;
   4) balão de dica ao passar o mouse em todo controle.
   Cores suaves, nada piscando (conforto visual do doug). */
(function(){
  'use strict';
  const P=location.pathname==='/index.html'?'/':location.pathname;
  const Q=new URLSearchParams(location.search);
  const ls={get(k,d){try{const v=localStorage.getItem(k);return v===null?d:v;}catch(e){return d;}},set(k,v){try{localStorage.setItem(k,v);}catch(e){}}};
  const lj={get(k,d){try{return JSON.parse(ls.get(k,'null'))??d;}catch(e){return d;}},set(k,v){ls.set(k,JSON.stringify(v));}};
  const esc=s=>String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
  const css=document.createElement('style');
  css.textContent=`
#splash{position:fixed;inset:0;z-index:9800;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;background:radial-gradient(circle at 50% 45%,#2a2448 0%,#141325 65%);cursor:pointer;transition:opacity .6s}
#splash.sai{opacity:0}
#splash .disco{width:min(46vh,360px);height:min(46vh,360px);border-radius:50%;background:center/cover no-repeat;box-shadow:0 0 0 1px rgba(255,255,255,.15),0 20px 60px rgba(0,0,0,.6);animation:girar 90s linear infinite}
#splash h1{font:500 46px/1 "Cormorant Garamond",Georgia,serif;color:#f0dfb6;letter-spacing:.04em}
#splash p{color:#b7b0c9;margin:0;font-size:15px}
#splash .barra{width:220px;height:3px;border-radius:3px;background:rgba(255,255,255,.12);overflow:hidden}#splash .barra i{display:block;height:100%;width:0;background:#e2c98f;transition:width 2.2s ease}
@keyframes girar{to{transform:rotate(360deg)}}
.veu-obr{position:fixed;inset:0;z-index:9700;display:flex;align-items:center;justify-content:center;background:rgba(10,9,22,.72);backdrop-filter:blur(6px)}
.veu-obr .cx{max-width:520px;text-align:center}
.veu-obr .cx p{color:#d8d2e6}
#aulaFaixa{position:sticky;top:52px;z-index:19;display:none;align-items:center;gap:12px;padding:8px 22px;background:rgba(185,167,230,.18);border-bottom:1px solid rgba(185,167,230,.35);backdrop-filter:blur(10px);font-size:14px}
body.modo-aula #aulaFaixa{display:flex}
#aulaFaixa b{color:#e8ddff}#aulaFaixa .esp{flex:1}
#aulaPainel{position:fixed;right:18px;top:70px;bottom:18px;width:min(430px,calc(100vw - 36px));z-index:9600;display:none;flex-direction:column;gap:10px;overflow:auto}
#aulaPainel.on{display:flex}
#aulaPainel .lic{display:flex;gap:10px;align-items:center;padding:9px 10px;border-radius:12px;border:1px solid var(--linha);background:var(--painel2);cursor:pointer}
#aulaPainel .lic:hover{border-color:var(--ambar)}
#aulaPainel .lic .st{width:26px;height:26px;border-radius:50%;display:flex;align-items:center;justify-content:center;font-size:13px;background:rgba(255,255,255,.08)}
#aulaPainel .lic.feita .st{background:#9fcbad;color:#1b2a22}#aulaPainel .lic.atual{border-color:#b9a7e6}
.xp{height:10px;border-radius:6px;background:rgba(255,255,255,.1);overflow:hidden}.xp i{display:block;height:100%;background:linear-gradient(90deg,#b9a7e6,#e2c98f)}
.vozTut{display:flex;gap:6px;align-items:center;font-size:13px;color:#b7b0c9}
`;document.head.appendChild(css);

  /* ---------------------------------------------------------------- fala (vozes do HIPNO·LAB) */
  const player=new Audio();let botaoTocando=null;
  async function falar(pedido,botao){
    if(botaoTocando===botao&&!player.paused){player.pause();marcar(botao,false);return;}
    player.pause();if(botaoTocando)marcar(botaoTocando,false);
    botaoTocando=botao||null;if(botao){botao.dataset.rot=botao.dataset.rot||botao.textContent;botao.textContent='… preparando a voz';botao.disabled=true;}
    try{
      const r=await (await fetch('/api/v2/falar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(pedido)})).json();
      if(r.erro)throw new Error(r.erro);
      let s=r;
      if(s.estado!=='pronta'){if(botao){botao.disabled=false;botao.textContent=botao.dataset.rot;}aviso('A voz ('+(s.voz||'voz ajustada')+') ainda está sendo preparada ('+(s.na_fila||'?')+' trechos na fila). Tente de novo daqui a pouco; ela fala assim que o trecho ficar pronto.');return;}
      player.src='/api/v2/falar/'+r.id+'/audio?t='+(s.neural?'n':'w');if(window.LeitorVoz){LeitorVoz.parar();player.playbackRate=LeitorVoz.velocidade();}await player.play();
      if(botao){botao.disabled=false;marcar(botao,true);botao.dataset.dica='Tocando: '+(s.voz||'voz do HIPNO·LAB')+(s.neural?'':' (a voz neural fica pronta quando a placa de vídeo estiver livre)');}
      if(window.Aula)Aula.missao('ouviu');
      return s;
    }catch(e){if(botao){botao.disabled=false;botao.textContent=botao.dataset.rot;}aviso('Não consegui falar: '+e.message);}
  }
  /* LEITOR DE VOZ (peça comum _COMUM\LEITOR_VOZ, 06/12/2026): o tutorial, a ajuda F1 e a aula são lidos em voz feminina, sem executor e sem modelo externo.
     A fonte é a voz embutida do programa (/api/v2/falar: voz do Windows na hora, Nova do HIPNO·LAB quando a placa estiver livre); se falhar, vale a voz do aparelho. */
  const dorme=ms=>new Promise(z=>setTimeout(z,ms));
  async function fonteVoz(texto,genero){
    const r=await (await fetch('/api/v2/falar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texto,genero})})).json();
    if(r.erro)return null;
    let s=r;
    if(s.estado!=='pronta')return null;           // 06/12: voz ainda em preparo na fila da VOZ_PRONTA: fica em silêncio (nada de voz robótica); o texto está na tela
    return {url:'/api/v2/falar/'+r.id+'/audio?t='+(s.neural?'n':'w'),rotulo:s.voz};
  }
  const vozTut=()=>ls.get('feitico_voz_tutorial','feminina');
  if(window.LeitorVoz){
    LeitorVoz.iniciar({nome:'feitico',genero:vozTut()==='masculina'?'masculina':'feminina',fonteAudio:fonteVoz});
    if(vozTut()==='desligada')LeitorVoz.ligar(false);
    LeitorVoz.aoMudar(v=>{player.playbackRate=v;});
    player.playbackRate=LeitorVoz.velocidade();
  }
  function marcar(b,tocando){if(!b)return;b.disabled=false;b.textContent=tocando?'■ Parar':(b.dataset.rot||'Ouvir');}
  player.addEventListener('ended',()=>{if(botaoTocando)marcar(botaoTocando,false);});
  function aviso(t){const d=document.createElement('div');d.className='cx';d.style.cssText='position:fixed;left:50%;bottom:24px;transform:translateX(-50%);z-index:9900;max-width:520px';d.textContent=t;document.body.appendChild(d);setTimeout(()=>d.remove(),5200);}

  /* ---------------------------------------------------------------- balões ao passar o mouse */
  const bal=document.createElement('div');bal.className='dica-bal';document.body.appendChild(bal);
  let tm=null,alvoDica=null;
  function dicaPadrao(el){
    const t=(el.getAttribute('aria-label')||el.getAttribute('placeholder')||el.textContent||el.value||'').replace(/\s+/g,' ').trim().slice(0,70);
    if(!t)return '';
    if(el.tagName==='A')return '“'+t+'”: abre esta parte.';
    if(el.tagName==='SELECT')return 'Escolha uma opção: '+t.slice(0,40)+'…';
    if(el.tagName==='INPUT'||el.tagName==='TEXTAREA')return 'Campo: '+t;
    return '“'+t+'”: clique para fazer isto.';
  }
  function preparar(raiz){
    const mapa=(window.INSTRUCAO_TELA&&window.INSTRUCAO_TELA[P])||[];
    mapa.forEach(([sel,txt])=>{try{(raiz.querySelectorAll?raiz:document).querySelectorAll(sel).forEach(e=>{if(!e.dataset.dica)e.dataset.dica=txt.replace(/<[^>]+>/g,'');});}catch(e){}});
    const extra=(window.DICAS_EXTRA&&window.DICAS_EXTRA[P])||{};
    Object.entries(extra).forEach(([sel,txt])=>{try{document.querySelectorAll(sel).forEach(e=>{if(!e.dataset.dica)e.dataset.dica=txt;});}catch(e){}});
    (raiz.querySelectorAll?raiz:document).querySelectorAll('[title]').forEach(e=>{if(!e.dataset.dica)e.dataset.dica=e.title;e.removeAttribute('title');});
    (raiz.querySelectorAll?raiz:document).querySelectorAll('button,a,select,input,textarea,.chip,.aba,.lic,[data-acao]').forEach(e=>{if(!e.dataset.dica){const d=dicaPadrao(e);if(d)e.dataset.dica=d;}});
  }
  document.addEventListener('mouseover',e=>{
    const el=e.target.closest&&e.target.closest('[data-dica]');
    if(el===alvoDica)return;alvoDica=el;clearTimeout(tm);bal.classList.remove('on');
    if(!el||document.querySelector('.tour-capa'))return;
    tm=setTimeout(()=>{const r=el.getBoundingClientRect();bal.textContent=el.dataset.dica;
      const bw=Math.min(320,bal.offsetWidth||300);let x=Math.min(Math.max(8,r.left+r.width/2-bw/2),innerWidth-bw-8),y=r.bottom+8;
      if(y+60>innerHeight)y=r.top-bal.offsetHeight-8;bal.style.left=x+'px';bal.style.top=y+'px';bal.classList.add('on');},380);
  });
  document.addEventListener('mousedown',()=>{clearTimeout(tm);bal.classList.remove('on');});
  let tPrep=null;new MutationObserver(()=>{clearTimeout(tPrep);tPrep=setTimeout(()=>preparar(document),200);}).observe(document.body,{childList:true,subtree:true});

  /* ---------------------------------------------------------------- MODO AULA (estilo jogo, dados de exemplo) */
  const LICOES=[
    {id:'livro',pag:'/',titulo:'O livro e as abas',xp:20},{id:'ouvir',pag:'/',titulo:'Ouvir a instrução (voz feminina ou masculina)',xp:20},
    {id:'estilos',pag:'/',titulo:'Mandala e jeitos de ver o ritual',xp:20},{id:'montar',pag:'/montar',titulo:'Montar um feitiço',xp:30},
    {id:'revisar',pag:'/revisar',titulo:'Revisar e gerar o áudio',xp:30},{id:'praticar',pag:'/praticar',titulo:'Praticar com respiração e saída segura',xp:30},
    {id:'sentiu',pag:'/sentiu',titulo:'Ficha: o que você sentiu',xp:20},{id:'diario',pag:'/diario',titulo:'Diário das práticas',xp:20},
    {id:'aprendizado',pag:'/aprendizado',titulo:'Aprendizado: o grafo',xp:30},{id:'vozes',pag:'/vozes',titulo:'Vozes: ouvir e comparar às cegas',xp:20},
    {id:'categorias',pag:'/categorias',titulo:'Categorias (as abas do livro)',xp:20},{id:'casa',pag:'/outra-pessoa',titulo:'Outra pessoa e casa',xp:20},
    {id:'config',pag:'/configuracoes',titulo:'Configurações',xp:20}];
  const NIVEIS=[[0,'Aprendiz'],[80,'Iniciado'],[180,'Adepto'],[280,'Mestre do Livro']];
  const MISSOES={abriu_livro:'Abrir o livro',aba:'Escolher uma aba',ouviu:'Ouvir uma voz',estilo:'Trocar o estilo da mandala',modo:'Trocar o jeito de ver o ritual',f1:'Abrir a ajuda F1',genero:'Trocar a voz feminina/masculina'};
  const est=()=>lj.get('feitico_aula',{ativa:false,feitas:{},missoes:{},atual:0,passo:0});
  const gravar=e=>lj.set('feitico_aula',e);
  const pontos=e=>LICOES.reduce((s,l)=>s+(e.feitas[l.id]?l.xp:0),0)+Object.keys(e.missoes).length*5;
  const nivel=x=>{let n=NIVEIS[0];NIVEIS.forEach(v=>{if(x>=v[0])n=v;});return n;};

  /* dados de exemplo: no modo aula, as leituras do programa recebem isto e as gravações não chegam ao servidor */
  const EX_PRAT=[...Array(14)].map((_,i)=>({id:'ex'+i,item:'exemplo',titulo:['Esfera dourada','Círculo de proteção','Banho de lua','Corte de laços'][i%4]+' (exemplo)',categoria:['Proteção','Limpeza energética','Rituais lunares','Desamarrar'][i%4],
     inicio:'2026-11-'+String(10+i).padStart(2,'0')+'T21:'+String(10+i).padStart(2,'0')+':00',ate_o_fim:i%5!==0,voltou_ao_corpo:i===7,nitidez:1+(i*3)%5,nota:Math.round((0.35+((i*37)%60)/100)*100)/100,
     tijolos:['tij.entrada.0'+(i%3),'tij.nucleo.exemplo_'+(i%4),'tij.saida.0'+(i%2)],emocoes:['calma','leveza'].slice(0,1+i%2)}));
  const EX_PESOS={n_praticas:14,n_com_nota:12,media_geral:0.62,tijolos:{'tij.entrada.00':{n:6,media:.71,peso:.09,motivo:'exemplo: acima da média'},'tij.entrada.01':{n:5,media:.55,peso:-.07,motivo:'exemplo: abaixo da média'},
     'tij.entrada.02':{n:3,media:.6,peso:null,motivo:'exemplo: N menor que 5, sem tendência'},'tij.saida.00':{n:7,media:.66,peso:.04,motivo:'exemplo'},'tij.saida.01':{n:5,media:.58,peso:-.04,motivo:'exemplo'},
     'voz.xtts_nova':{n:8,media:.7,peso:.08,motivo:'exemplo'},'voz.xtts_aaron':{n:6,media:.6,peso:-.02,motivo:'exemplo'},'fundo.theta':{n:9,media:.64,peso:.02,motivo:'exemplo'},'cat.protecao':{n:4,media:.7,peso:null,motivo:'exemplo'},'hora.noite':{n:10,media:.66,peso:.04,motivo:'exemplo'}}};
  const fetchReal=window.fetch.bind(window);
  function respostaJSON(o){return Promise.resolve(new Response(JSON.stringify(o),{status:200,headers:{'Content-Type':'application/json'}}));}
  const GRAVACOES=['/api/v2/gerar','/api/v2/ficha','/api/v2/pratica/iniciar','/api/v2/pratica/fim','/api/v2/config','/api/v2/categorias/','/api/v2/casa/consentimento','/api/v2/copia','/api/v2/pronuncia','/api/v2/ab/voto','/api/v2/gep/sincronizar','/api/gerar','/api/remover','/api/editar'];
  window.fetch=function(url,op){
    const e=est();if(!e.ativa)return fetchReal(url,op);
    const u=String(url).split('?')[0];const metodo=((op&&op.method)||'GET').toUpperCase();
    if(metodo==='POST'&&GRAVACOES.some(g=>u.startsWith(g))){
      if(u==='/api/v2/gerar')return respostaJSON({ok:true,id:'aula1',aula:true});
      if(u==='/api/v2/pratica/iniciar')return respostaJSON({ok:true,pratica:'aula_pratica',tijolos:[]});
      if(u==='/api/v2/categorias/previa')return respostaJSON({roteiros:3,audios:1,aula:true});
      return respostaJSON({ok:true,aula:true,categorias:{categorias:[]}});
    }
    if(u==='/api/v2/diario')return respostaJSON({praticas:EX_PRAT,pesos_n:12});
    if(u==='/api/v2/aprendizado')return respostaJSON(EX_PESOS);
    return fetchReal(url,op);
  };
  const Aula={
    ativa:()=>est().ativa,
    entrar(i){const e=est();e.ativa=true;if(typeof i==='number'){e.atual=i;e.passo=0;}gravar(e);const l=LICOES[e.atual];
      if(l.pag!==P){location.href=l.pag+'?aula=1';return;}location.reload();},
    sair(){const e=est();e.ativa=false;gravar(e);if(Tour.ativo())Tour.sair();location.reload();},
    missao(id){const e=est();if(!e.missoes[id]&&MISSOES[id]){e.missoes[id]=1;gravar(e);if(e.ativa)aviso('✦ Missão cumprida: '+MISSOES[id]+' (+5 pontos)');}},
    concluir(id){const e=est();if(!e.feitas[id]){e.feitas[id]=1;gravar(e);}},
    falar
  };
  window.Aula=Aula;window.Guia={falar,aviso,preparar};
  function painel(){
    let pn=document.getElementById('aulaPainel');if(pn){pn.remove();return;}
    const e=est(),x=pontos(e),nv=nivel(x),prox=NIVEIS.find(v=>v[0]>x);
    pn=document.createElement('div');pn.id='aulaPainel';pn.className='cx on';
    pn.innerHTML=`<h2>✦ Aula do Feitiço Guiado</h2><div class="suave">Nível <b style="color:#f0dfb6">${nv[1]}</b> · ${x} pontos${prox?' · faltam '+(prox[0]-x)+' para '+prox[1]:''}</div>
      <div class="xp"><i style="width:${Math.min(100,x/3)}%"></i></div>
      <div class="suave">No modo aula a tela usa <b>dados de exemplo</b>: pode clicar à vontade, nada é gravado nem gera áudio de verdade. Escolha qualquer lição, mesmo uma mais adiante, para rever um detalhe.</div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">${e.ativa?'<button class="btn" id="aSair" data-dica="Volta ao modo normal, com os seus dados reais">Sair do modo aula</button>':''}
      <button class="btn ambar" id="aCont" data-dica="Abre a lição em que você parou, no mesmo passo">${e.ativa?'Continuar a lição':'Entrar no modo aula'} (${e.atual+1}. ${esc(LICOES[e.atual].titulo)})</button>
      <button class="btn" id="aOuvir" data-dica="Ouvir em voz alta a explicação da aula e a lista de lições">🔊 Ouvir a explicação</button>
      <button class="btn" id="aFechar">Fechar</button></div>
      <div>${LICOES.map((l,i)=>`<div class="lic ${e.feitas[l.id]?'feita':''} ${i===e.atual?'atual':''}" data-i="${i}" data-dica="Ir para a lição ${i+1}: ${esc(l.titulo)} (+${l.xp} pontos)"><span class="st">${e.feitas[l.id]?'✓':i+1}</span><span style="flex:1">${esc(l.titulo)}</span><span class="suave">+${l.xp}</span></div>`).join('')}</div>
      <h3 style="font-size:17px;color:#f0dfb6">Missões rápidas</h3><div class="suave">${Object.entries(MISSOES).map(([k,v])=>(e.missoes[k]?'✓ ':'○ ')+v).join('<br>')}</div>`;
    document.body.appendChild(pn);
    pn.querySelectorAll('.lic').forEach(d=>d.onclick=()=>Aula.entrar(+d.dataset.i));
    pn.querySelector('#aCont').onclick=()=>Aula.entrar(e.atual);pn.querySelector('#aFechar').onclick=()=>{if(window.LeitorVoz)LeitorVoz.parar();pn.remove();};
    const teoria=()=>'Aula do Feitiço Guiado. '+(pn.querySelector('.suave:nth-of-type(1)')?.textContent||'')+'. '+(pn.querySelectorAll('.suave')[1]?.textContent||'')+' Lições: '+LICOES.map((l,i)=>(i+1)+', '+l.titulo).join('; ')+'.';
    pn.querySelector('#aOuvir').onclick=()=>{if(window.LeitorVoz)LeitorVoz.ler(teoria(),{forcar:true});};
    if(window.LeitorVoz&&LeitorVoz.ativo()&&vozTut()!=='desligada')setTimeout(()=>LeitorVoz.ler(teoria()),400);
    const s=pn.querySelector('#aSair');if(s)s.onclick=()=>Aula.sair();
    preparar(pn);
  }
  document.getElementById('aulaBtn')?.addEventListener('click',ev=>{ev.preventDefault();painel();});
  const faixa=document.createElement('div');faixa.id='aulaFaixa';
  faixa.innerHTML='<b>✦ MODO AULA</b><span>dados de exemplo · nada aqui é gravado de verdade</span><span class="esp"></span><button class="btn" id="fxLic">Lições</button><button class="btn" id="fxRet">Repetir a lição</button><button class="btn ambar" id="fxSair">Sair do modo aula</button>';
  document.querySelector('nav.topo')?.after(faixa);
  faixa.querySelector('#fxLic').onclick=painel;faixa.querySelector('#fxSair').onclick=()=>Aula.sair();
  faixa.querySelector('#fxRet').onclick=()=>iniciarLicao(true);
  if(est().ativa)document.body.classList.add('modo-aula');

  /* ---------------------------------------------------------------- tutoriais (um por tela) e lições */
  function passosDaTela(){
    const extra=(window.TUTORIAL_TELA&&window.TUTORIAL_TELA[P])||null;
    if(extra)return extra;
    return ((window.INSTRUCAO_TELA&&window.INSTRUCAO_TELA[P])||[]).map(([sel,txt],i)=>{const t=txt.replace(/<[^>]+>/g,''),k=t.indexOf(':');return {alvo:sel,titulo:(i+1)+'. '+(k>0&&k<40?t.slice(0,k):t.split(/[.,]/)[0].slice(0,40)),texto:k>0&&k<40?t.slice(k+1).trim():t,semAlvo:'Esta parte aparece quando houver dados.'};});
  }
  function registrarTutorial(){
    const passos=passosDaTela();if(!passos.length)return false;
    Tour.registrar({nome:'tela'+P,titulo:'Tutorial desta tela',passos,
      aoMostrar:(p,i)=>{if(window.LeitorVoz&&LeitorVoz.ativo()&&vozTut()!=='desligada'){player.pause();const nx=passos[i+1];
          LeitorVoz.genero(vozTut()==='masculina'?'masculina':'feminina');
          LeitorVoz.ler((p.titulo||'')+'. '+(p.texto||''),{proximos:nx?[(nx.titulo||'')+'. '+(nx.texto||'')]:[]});}},
      aoSair:(ok)=>{player.pause();if(window.LeitorVoz)LeitorVoz.parar();const e=est();if(e.ativa){const l=LICOES[e.atual];if(ok){Aula.concluir(l.id);e.feitas[l.id]=1;e.passo=0;
          const prox=LICOES.findIndex((x,i)=>i>e.atual&&!e.feitas[x.id]);if(prox>=0)e.atual=prox;gravar(e);aviso('✦ Lição concluída: '+l.titulo+' (+'+l.xp+' pontos)');setTimeout(painel,600);}
          else{e.passo=Math.max(0,Tour.passo());gravar(e);}return;}
        if(ok)ls.set('feitico_tut_'+P,'1');else if(ls.get('feitico_tut_'+P,'0')!=='1')obrigatorio();}});
    return true;
  }
  function obrigatorio(){
    const v=document.createElement('div');v.className='veu-obr';
    v.innerHTML=`<div class="cx"><h2>Tutorial obrigatório na primeira vez</h2><p>Antes de usar esta tela, termine o tutorial (leva menos de 2 minutos). Depois ele não volta sozinho; o botão <b>Tutorial</b> no topo repete quando quiser.</p>
      <div class="vozTut" style="justify-content:center;margin:10px 0">Ouvir o tutorial em voz alta: <select id="vozTutSel" style="width:auto"><option value="feminina">voz feminina (padrão)</option><option value="masculina">voz masculina</option><option value="desligada">só ler, sem voz</option></select></div>
      <p class="suave" style="font-size:13px">O botão <b>×1</b> no canto de baixo muda a velocidade da leitura (×1,5, ×2, ×2,5 e volta ao ×1).</p>
      <button class="btn ambar" id="obrOk">Começar o tutorial</button></div>`;
    document.body.appendChild(v);const s=v.querySelector('#vozTutSel');s.value=vozTut();s.onchange=()=>{ls.set('feitico_voz_tutorial',s.value);if(window.LeitorVoz){LeitorVoz.genero(s.value==='masculina'?'masculina':'feminina');LeitorVoz.ligar(s.value!=='desligada');}Aula.missao('genero');};
    v.querySelector('#obrOk').onclick=()=>{v.remove();Tour.iniciar('tela'+P);};
    if(window.LeitorVoz&&LeitorVoz.ativo()&&vozTut()!=='desligada')LeitorVoz.ler('Tutorial obrigatório na primeira vez. Antes de usar esta tela, termine o tutorial; leva menos de dois minutos. O botão vezes um, no canto de baixo, muda a velocidade da leitura.');
  }
  function iniciarLicao(doComeco){const e=est();if(!registrarTutorial())return;Tour.iniciar('tela'+P,doComeco?0:Math.min(e.passo||0,passosDaTela().length-1));}
  document.getElementById('tutBtn')?.addEventListener('click',ev=>{ev.preventDefault();if(registrarTutorial())Tour.iniciar('tela'+P);});

  /* ---------------------------------------------------------------- splash + início */
  function depoisDoSplash(){
    preparar(document);
    if(Q.get('sem_tutorial')==='1'){return;}
    const e=est();
    if(e.ativa&&LICOES[e.atual].pag===P){setTimeout(()=>iniciarLicao(false),900);return;}
    if(window.ESPERAR_TELA_PRONTA)return;          // a tela chama Guia.telaPronta() quando terminar de montar
    telaPronta();
  }
  function telaPronta(){if(Q.get('sem_tutorial')==='1'||est().ativa)return;if(ls.get('feitico_tut_'+P,'0')!=='1'&&registrarTutorial())setTimeout(obrigatorio,500);}
  window.Guia.telaPronta=()=>{preparar(document);if(est().ativa){const e=est();if(LICOES[e.atual].pag===P)setTimeout(()=>iniciarLicao(false),700);return;}telaPronta();};
  const precisaSplash=P==='/'&&Q.get('sem_splash')!=='1'&&!sessionStorage.getItem('feitico_splash');
  if(precisaSplash){
    try{sessionStorage.setItem('feitico_splash','1');}catch(e){}
    const s=document.createElement('div');s.id='splash';
    s.innerHTML='<div class="disco" style="background-image:url(\'/api/v2/mandala?estilo=Mandala%20Lotus&paleta=Ametista&tam=520\')"></div><h1>Feitiço Guiado</h1><p>rituais de imaginação guiada · vozes do HIPNO·LAB</p><div class="barra"><i></i></div><p style="font-size:12px;opacity:.7">toque para entrar</p>';
    document.body.appendChild(s);requestAnimationFrame(()=>s.querySelector('.barra i').style.width='100%');
    let fim=false;const sair=()=>{if(fim)return;fim=true;s.classList.add('sai');setTimeout(()=>{s.remove();depoisDoSplash();},600);};
    s.onclick=sair;setTimeout(sair,2600);
  }else depoisDoSplash();
})();
