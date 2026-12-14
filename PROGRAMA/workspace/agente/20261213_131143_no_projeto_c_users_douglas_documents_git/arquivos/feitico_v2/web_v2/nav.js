/* efeito vidro: ligado pela janela do Windows (?janela=1), desligado com ?janela=0 */
(function(){try{var q=new URLSearchParams(location.search).get('janela');if(q==='1')localStorage.setItem('feitico_vidro','1');if(q==='0')localStorage.removeItem('feitico_vidro');if(localStorage.getItem('feitico_vidro')==='1')document.documentElement.classList.add('vidro');}catch(e){}})();
/* Barra de navegação comum, modo instrução (F1) e carga do guia (splash, tutorial, aula, dicas) — Claude, 01/12 e 02/12/2026 */
(function(){
  const L=[['/','Livro','O livro com as abas de cada tipo de ritual'],['/montar','Montar','Montar um feitiço com entrada, técnica e saída'],['/revisar','Revisar e gerar','Conferir o texto e gerar o áudio'],['/marcacoes','Marcações','Tutorial das marcações de fala: pausas, volume, sussurro, entonação, sons e muito mais'],
           ['/mesas','Mesas','Sigilos, estudos de ponto riscado e gráficos de radiestesia do Laboratório Esotérico, para levar ao seu feitiço'],
           ['/praticar','Praticar','Ouvir com respiração guiada e saída segura'],['/diario','Diário','Suas práticas e notas'],['/aprendizado','Aprendizado','O grafo do que funciona para você'],
           ['/vozes','Vozes','Ouvir e comparar as vozes do HIPNO·LAB'],['/categorias','Categorias','Organizar os tipos (abas do livro)'],['/outra-pessoa','Outra pessoa','Para alguém ouvir ou para a casa, com consentimento'],
           ['/configuracoes','Configurações','Ajustes da mixagem, pastas e cópia'],['/painel','Painel','Resumo: sugestão do grafo, últimas práticas e áudios']];
  const p=location.pathname==='/index.html'?'/':location.pathname;
  const n=document.createElement('nav');n.className='topo';
  n.innerHTML='<a class="marca" href="/" data-dica="Voltar ao livro (tela inicial)"><i></i>Feitiço Guiado</a>'+L.map(([h,t,d])=>`<a href="${h}" class="${h===p?'ativa':''}" data-dica="${d}">${t}</a>`).join('')+
   '<span class="esp"></span><a href="#" id="aulaBtn" data-dica="Modo aula (estilo jogo): missões com dados de exemplo, pontos e níveis. Nada do que fizer na aula vale de verdade.">✦ Aula</a>'+
   '<a href="#" id="manualBtn" data-dica="Abrir o manual em documento (o manualzinho do programa)">Manual</a>'+
   '<a href="#" id="tutBtn" data-dica="Refazer o tutorial guiado desta tela">Tutorial</a>'+
   '<a href="#" id="f1" data-dica="Mostrar ou esconder os balões numerados desta tela (F1)">Ajuda (F1)</a>'+
   '<label data-dica="Aumenta a letra de todas as telas"><input type="checkbox" id="grande"> texto maior</label> '+
   '<label data-dica="Para a mandala e as animações (conforto visual)"><input type="checkbox" id="semMov"> parar movimento</label>';
  document.body.prepend(n);
  const pref=(k,el,cls)=>{try{el.checked=localStorage.getItem(k)==='1';}catch(e){}const ap=()=>document.body.classList.toggle(cls,el.checked);ap();
    el.onchange=()=>{try{localStorage.setItem(k,el.checked?'1':'0');}catch(e){}ap();};};
  pref('feitico_grande',document.getElementById('grande'),'grande');
  pref('feitico_sem_mov',document.getElementById('semMov'),'sem-movimento');

  /* modo instrução: até 9 balões numerados sobre os elementos da tela; F1 liga e desliga em qualquer tela */
  const st=document.createElement('style');
  st.textContent='.bal{position:absolute;z-index:40;max-width:300px;background:#f2ecdf;color:#2b2440;border-radius:12px;padding:8px 12px 8px 40px;font:14px/1.4 "Segoe UI",sans-serif;box-shadow:0 2px 14px #0008}'+
   '.bal b{position:absolute;left:8px;top:8px;width:24px;height:24px;border-radius:50%;background:#6b5a96;color:#fff;text-align:center;line-height:24px;font-size:13px}'+
   '#veuF1{position:fixed;inset:0;background:#0006;z-index:35}';
  document.head.appendChild(st);
  let aberto=false;
  function fechar(){document.querySelectorAll('.bal,#veuF1').forEach(e=>e.remove());aberto=false;if(window.LeitorVoz)LeitorVoz.parar();}
  function abrir(){
    const lista=(window.INSTRUCAO_TELA&&window.INSTRUCAO_TELA[p])||[];
    const v=document.createElement('div');v.id='veuF1';v.onclick=fechar;document.body.appendChild(v);
    const colocados=[];
    lista.slice(0,9).forEach(([sel,txt],i)=>{
      const el=document.querySelector(sel);if(!el)return;
      const r=el.getBoundingClientRect();
      const b=document.createElement('div');b.className='bal';b.innerHTML='<b>'+(i+1)+'</b>'+txt;
      let top=window.scrollY+Math.max(8,r.top+6),left=Math.max(8,Math.min(window.innerWidth-320,r.left+10));
      b.style.left=left+'px';b.style.top=top+'px';b.onclick=fechar;document.body.appendChild(b);
      for(let k=0;k<40;k++){const q=b.getBoundingClientRect();let bate=false;
        colocados.forEach(o=>{if(!(q.right<o.left||q.left>o.right||q.bottom<o.top||q.top>o.bottom))bate=true;});
        if(!bate)break;top+=q.height+6;b.style.top=top+'px';}
      colocados.push(b.getBoundingClientRect());
    });
    aberto=true;if(window.Aula)Aula.missao('f1');
    if(window.LeitorVoz&&LeitorVoz.ativo())LeitorVoz.lerLista(lista.slice(0,9).map(([sel,txt],i)=>(i+1)+'. '+txt.replace(/<[^>]+>/g,'')));
  }
  function alternar(){aberto?fechar():abrir();}
  document.getElementById('manualBtn').onclick=async e=>{e.preventDefault();try{const r=await (await fetch('/api/v2/abrir_manual',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).json();if(r.erro)alert(r.erro);}catch(x){alert('Não consegui abrir o manual.');}};
  document.getElementById('f1').onclick=e=>{e.preventDefault();alternar();};
  document.addEventListener('keydown',e=>{if(e.key==='F1'){e.preventDefault();alternar();}});
  const add=src=>{const s=document.createElement('script');s.src=src;document.head.appendChild(s);return s;};
  add('/static/instrucao.js');{let falta=2;const pronto=()=>{if(--falta===0)add('/static/guia.js');};add('/static/tour.js').onload=pronto;add('/static/leitor_voz.js').onload=pronto;}
  if(new URLSearchParams(location.search).get('ajuda'))setTimeout(()=>{if(!aberto)abrir();},2500);   // para prints e demonstração
})();

/* celular (06/12/2026): só no acesso pela rede, liga o manifesto (tela inicial, paisagem) */
if(!/^(127\.0\.0\.1|localhost)$/.test(location.hostname)&&!document.querySelector("link[rel=manifest]")){var _m=document.createElement("link");_m.rel="manifest";_m.href="/manifest.webmanifest";document.head.appendChild(_m);}

/* celular (06/12/2026): botão "Celular" só no computador; mostra endereço, PIN da vez (novo a cada abertura) e QR. Nada de PIN fixo. */
(function(){
  if(!/^(127\.0\.0\.1|localhost)$/.test(location.hostname))return;
  const nav=document.querySelector('nav.topo');if(!nav)return;
  const a=document.createElement('a');a.href='#';a.id='celBtn';a.textContent='📱 Celular';a.setAttribute('data-dica','Abrir no celular pelo navegador, na rede de casa, com PIN');
  const ref=document.getElementById('aulaBtn');nav.insertBefore(a,ref);
  const st=document.createElement('style');
  st.textContent='#celCaixa{position:fixed;inset:0;z-index:60;background:#0008;display:flex;align-items:center;justify-content:center}'+
   '#celCaixa .c{background:#2a2118;color:#f0e6d2;border:1px solid #6b5a46;border-radius:14px;padding:20px 24px;max-width:460px;font:15px/1.5 "Segoe UI",sans-serif;box-shadow:0 6px 30px #000a}'+
   '#celCaixa h3{margin:0 0 8px;font-weight:600}#celCaixa .pin{font-size:34px;letter-spacing:8px;color:#e8d29a;margin:6px 0}#celCaixa .end{word-break:break-all;color:#cdbf9f}'+
   '#celCaixa svg{width:150px;height:150px;background:#fff;padding:6px;border-radius:8px}#celCaixa small{display:block;color:#b8a888;margin-top:6px}#celCaixa button{margin-top:12px;background:#4a3c2c;color:#f0e6d2;border:1px solid #7a6a52;border-radius:8px;padding:6px 14px;cursor:pointer}';
  document.head.appendChild(st);
  a.onclick=async e=>{e.preventDefault();
    const box=document.createElement('div');box.id='celCaixa';box.onclick=ev=>{if(ev.target===box)box.remove();};
    box.innerHTML='<div class="c"><h3>📱 Usar no celular</h3><p>Procurando…</p></div>';document.body.appendChild(box);
    let d;try{d=await (await fetch('/api/v2/celular_info')).json();}catch(x){d={ligado:false,enderecos:[],avisos:[]};}
    const c=box.querySelector('.c');
    if(!d.ligado){c.innerHTML='<h3>📱 Usar no celular</h3><p>O acesso pelo celular está <b>desligado</b> nesta abertura.</p><p>Feche o Feitiço e abra <b>INICIAR_CELULAR.bat</b>. A janela mostra aqui o endereço e o PIN (que muda toda vez que abrir).</p><button id="celX">Fechar</button>';}
    else{c.innerHTML='<h3>📱 Usar no celular</h3><p>No celular (mesmo wi-fi), abra:</p><div class="end">'+(d.enderecos||[]).map(u=>'<b>'+u+'</b>').join('<br>')+'</div><p>e digite o PIN desta abertura:</p><div class="pin">'+(d.pin||'—')+'</div>'+(d.qr_svg?d.qr_svg:'')+'<small>'+(d.avisos||[]).join('<br>')+'</small><button id="celX">Fechar</button>';}
    const x=c.querySelector('#celX');if(x)x.onclick=()=>box.remove();};
})();