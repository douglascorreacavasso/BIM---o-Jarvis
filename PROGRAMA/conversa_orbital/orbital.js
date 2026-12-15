(function(){
  'use strict';
  var porta=parseInt(location.port,10)||8470,PONTE='http://127.0.0.1:'+(porta+1),$=function(s){return document.querySelector(s)};
  function post(rota,obj){return fetch(PONTE+rota,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(obj||{})}).then(function(r){return r.json()})}
  function get(rota){return fetch(PONTE+rota).then(function(r){return r.json()})}
  /* 07/12 (ordem do doug: esta é a ÚNICA tela do BIM): ajustes que ele pede por voz ou texto (bat\bim_tela.py) valem aqui.
     CSS conferido no servidor + parâmetros da esfera (tamanho, tema, brilho, velocidade, raios, mostrar). */
  var estiloAj=document.createElement('style');estiloAj.id='bim-ajustes';document.head.appendChild(estiloAj);
  var ORB_BASE=null;
  function aplicarTela(t){if(!t||!t.ok)return;estiloAj.textContent=t.css||'';var p=t.parametros||{},O=window.BIMOrb;
    var palco=document.getElementById('orbePalco');if(palco)palco.style.display=(p.mostrar_esfera===false)?'none':'';
    if(!O||!O.config)return;if(!ORB_BASE){var c=O.config();ORB_BASE={sphereSize:c.sphereSize,coreGlow:c.coreGlow,rimGlow:c.rimGlow,geyserSpeed:c.geyserSpeed,spawnRate:c.spawnRate}}
    O.config({sphereSize:ORB_BASE.sphereSize*(p.tamanho_da_esfera||1),coreGlow:ORB_BASE.coreGlow*(p.brilho_da_esfera||1),rimGlow:ORB_BASE.rimGlow*(p.brilho_da_esfera||1),
      geyserSpeed:ORB_BASE.geyserSpeed*(p.velocidade_da_esfera||1),spawnRate:ORB_BASE.spawnRate*(p.quantidade_de_raios||1)});
    O.tema(p.tema_da_esfera||'prism')}
  function carregarTela(){get('/api/tela/ajustes').then(aplicarTela).catch(function(){})}
  window.BIMTela={aplicar:aplicarTela,carregar:carregarTela};
  var palco=$('#orbePalco'),canvas=$('#orbe'),ctx=window.BIMOrb?null:canvas.getContext('2d',{alpha:true}),estadoOrb='repouso',nivel=0,historico=[],ocupado=false,audioAtual=null,modoVoz=false,reconhecimento=null;
  var particulas=Array.from({length:110},function(_,i){return{a:i*2.399,r:.12+(i%23)/31,v:.00015+(i%9)*.000018,s:1+(i%4)*.55,f:(i%7)*.9}});
  function estado(nome,texto){estadoOrb=nome;palco.dataset.estado=nome;$('#estado').textContent=texto||nome;$('#estadoTopo').textContent=nome;if(window.BIMOrb)window.BIMOrb.setMode(nome)}
  // Fluxo externo e etapas internas confirmadas pela ponte NDJSON.
  function transicaoFluxo(s,evento,detalhe){
    if(evento==='pedido'&&s.etapa===0)return {etapa:1,erro:false,detalhe:'Pedido recebido pela interface'};
    if(s.erro||s.etapa===4)throw Error('Fluxo encerrado');
    if(evento==='erro'&&s.etapa>=1)return {etapa:s.etapa,erro:true,detalhe:String(detalhe||'Falha')};
    var esperado=['pedido','ponte','retorno','resposta'][s.etapa];
    if(evento!==esperado)throw Error('Transição inesperada: '+evento);
    return {etapa:s.etapa+1,erro:false,detalhe:String(detalhe||'')};
  }
  function rotaConfirmada(r){
    if(r.tour)return 'Tour guiado: '+String(r.tour);
    if(r.habilidade&&r.habilidade.nome)return String(r.habilidade.nome);
    if(r.acao&&r.acao.acao)return 'Ação retornada: '+String(r.acao.acao);
    return 'Resposta do núcleo (rota específica não informada)';
  }
  var fluxo={etapa:0,erro:false,detalhe:'Aguardando pedido'};
  function reiniciarFluxo(){fluxo={etapa:0,erro:false,detalhe:'Aguardando pedido'};$('#fluxoInterno').textContent='';document.querySelectorAll('#etapasNucleo li').forEach(function(li){li.dataset.estado='aguarda';li.querySelector('small').textContent='Aguardando confirmação'})}
  function mostrarFluxo(evento,detalhe){
    fluxo=transicaoFluxo(fluxo,evento,detalhe);
    document.querySelectorAll('#fluxoReal li').forEach(function(li,i){li.dataset.estado=i<fluxo.etapa-1?'feito':i===fluxo.etapa-1?(fluxo.erro?'erro':fluxo.etapa===4?'feito':'ativo'):'aguarda'});
    $('#fluxoDetalhe').textContent=fluxo.detalhe;
  }
  function medir(){if(!ctx)return;var d=Math.min(2,devicePixelRatio||1),r=canvas.getBoundingClientRect();canvas.width=Math.max(1,Math.round(r.width*d));canvas.height=Math.max(1,Math.round(r.height*d));ctx.setTransform(d,0,0,d,0,0)}
  addEventListener('resize',medir);medir();
  function curva(g,cx,cy,R,t,k,cor,alfa,largura){g.beginPath();for(var i=0;i<=120;i++){var a=i/120*Math.PI*2,x=Math.cos(a),y=Math.sin(a);var ond=Math.sin(a*(2+k%3)+t*.0007+k)*.10+Math.sin(a*5-t*.00042+k*1.7)*.045;var rr=R*(.48+ond);var rot=t*.00008*(k%2?1:-1)+k;var px=cx+(x*Math.cos(rot)-y*Math.sin(rot))*rr;var py=cy+(x*Math.sin(rot)+y*Math.cos(rot))*rr*.68;if(!i)g.moveTo(px,py);else g.lineTo(px,py)}g.closePath();g.strokeStyle=cor.replace('ALFA',alfa);g.lineWidth=largura;g.stroke()}
  function quadro(t){if(!ctx)return;var r=canvas.getBoundingClientRect(),w=r.width,h=r.height,cx=w/2,cy=h/2,R=Math.min(w,h)*.38;ctx.clearRect(0,0,w,h);var alvo=estadoOrb==='falando'?.78:estadoOrb==='pensando'?.55:estadoOrb==='ouvindo'?.38:.18;nivel+=(alvo-nivel)*.035;var pulso=1+Math.sin(t*.0017)*(.014+nivel*.025);R*=pulso;
    ctx.save();ctx.beginPath();ctx.arc(cx,cy,R,0,7);ctx.clip();var fundo=ctx.createRadialGradient(cx-R*.32,cy-R*.38,R*.03,cx,cy,R);fundo.addColorStop(0,'rgba(222,249,255,.98)');fundo.addColorStop(.09,'rgba(88,193,230,.88)');fundo.addColorStop(.34,'rgba(58,73,190,.92)');fundo.addColorStop(.68,'rgba(114,47,158,.94)');fundo.addColorStop(1,'rgba(17,27,66,.98)');ctx.fillStyle=fundo;ctx.fillRect(cx-R,cy-R,R*2,R*2);ctx.globalCompositeOperation='screen';
    for(var k=0;k<9;k++)curva(ctx,cx,cy,R,t,k,k%3===0?'rgba(103,225,244,ALFA)':k%3===1?'rgba(184,91,217,ALFA)':'rgba(247,132,196,ALFA)',.12+nivel*.11,1.1+k%2);
    particulas.forEach(function(p){p.a+=p.v*(1+nivel*3)*16.7;var rr=R*p.r*(1+.12*Math.sin(t*.001+p.f)),x=cx+Math.cos(p.a)*rr,y=cy+Math.sin(p.a*1.13)*rr*.72;ctx.globalAlpha=.18+nivel*.35;ctx.fillStyle=p.f%2?'#9eeaff':'#efa9e2';ctx.beginPath();ctx.arc(x,y,p.s,0,7);ctx.fill()});
    var fuma=ctx.createRadialGradient(cx+Math.sin(t*.00031)*R*.22,cy+Math.cos(t*.00027)*R*.18,0,cx,cy,R*.88);fuma.addColorStop(0,'rgba(241,169,255,'+(.10+nivel*.12)+')');fuma.addColorStop(.45,'rgba(65,188,239,'+(.06+nivel*.08)+')');fuma.addColorStop(1,'rgba(0,0,0,0)');ctx.fillStyle=fuma;ctx.fillRect(cx-R,cy-R,R*2,R*2);ctx.restore();
    ctx.beginPath();ctx.arc(cx,cy,R,0,7);var borda=ctx.createLinearGradient(cx-R,cy-R,cx+R,cy+R);borda.addColorStop(0,'rgba(220,251,255,.95)');borda.addColorStop(.38,'rgba(83,205,238,.7)');borda.addColorStop(.68,'rgba(221,90,205,.75)');borda.addColorStop(1,'rgba(84,107,231,.6)');ctx.strokeStyle=borda;ctx.lineWidth=2.2;ctx.stroke();
    ctx.globalCompositeOperation='screen';var brilho=ctx.createRadialGradient(cx-R*.35,cy-R*.42,0,cx-R*.35,cy-R*.42,R*.72);brilho.addColorStop(0,'rgba(255,255,255,.72)');brilho.addColorStop(.12,'rgba(206,247,255,.16)');brilho.addColorStop(.42,'rgba(255,255,255,0)');ctx.fillStyle=brilho;ctx.beginPath();ctx.arc(cx,cy,R*.98,0,7);ctx.fill();ctx.globalCompositeOperation='source-over';requestAnimationFrame(quadro)}requestAnimationFrame(quadro);
  var ultimasMedidas=null;
  function resumoContexto(m){
    var valido=function(v){return typeof v==='number'&&Number.isFinite(v)&&v>=0};
    var entrada=m&&valido(m.tokens_entrada)?m.tokens_entrada:null;
    var saida=m&&valido(m.tokens_saida)?m.tokens_saida:null;
    var limite=m&&valido(m.contexto_solicitado)&&m.contexto_solicitado>0?m.contexto_solicitado:null;
    var total=entrada!==null&&saida!==null?entrada+saida:null;
    return {entrada:entrada,saida:saida,limite:limite,total:total,pct:total!==null&&limite!==null?Math.min(100,Math.round(total/limite*100)):null,
      velocidade:m&&valido(m.tokens_por_s)?m.tokens_por_s:null,segundos:m&&valido(m.segundos)?m.segundos:null,
      tentativas:m&&Number.isInteger(m.tentativas_modelo)&&m.tentativas_modelo>=0?m.tentativas_modelo:null};
  }
  function rotuloModoInformado(m){
    if(!m||typeof m.rotulo!=='string'||!m.rotulo.trim())return 'Não informado';
    return m.rotulo.slice(0,220);
  }
  function atualizarModoInformado(m){$('#ctxModo').textContent=rotuloModoInformado(m)}
  function diagnosticoTentativa(r){
    var n=r&&Number.isInteger(r.tentativas_modelo)&&r.tentativas_modelo>=0?r.tentativas_modelo:null;
    var s=r&&typeof r.tempo_maestro_s==='number'&&Number.isFinite(r.tempo_maestro_s)&&r.tempo_maestro_s>=0?r.tempo_maestro_s:null;
    var cadeia=r&&Array.isArray(r.modelos_tentados)?r.modelos_tentados.filter(function(x){return x&&typeof x.modelo==='string'&&typeof x.ok==='boolean'}).slice(0,3).map(function(x){return x.modelo.slice(0,160)+(x.ok?' (OK)':' (falhou)')}):[];
    return {tentativas:n,segundos:s,cadeia:cadeia.join(' → ')||'—'};
  }
  // Exportação manual por lista explícita: não inclui conversa, chaves, anexos ou caminhos.
  function montarDiagnosticoLocal(m,r,fluxo){
    var num=function(v){return typeof v==='number'&&Number.isFinite(v)&&v>=0?v:null};
    var modelos=r&&Array.isArray(r.modelos_tentados)?r.modelos_tentados.filter(function(x){return x&&typeof x.modelo==='string'&&typeof x.ok==='boolean'}).slice(0,3).map(function(x){return {modelo:x.modelo.slice(0,160),ok:x.ok}}):[];
    return {formato:'bim-diagnostico-v1',fluxo:{etapa:fluxo&&Number.isInteger(fluxo.etapa)&&fluxo.etapa>=0&&fluxo.etapa<=4?fluxo.etapa:null,erro:Boolean(fluxo&&fluxo.erro)},modelo:{nome:m&&typeof m.modelo==='string'?m.modelo.slice(0,160):null,tokens_entrada:num(m&&m.tokens_entrada),tokens_saida:num(m&&m.tokens_saida),contexto_solicitado:num(m&&m.contexto_solicitado),tokens_por_s:num(m&&m.tokens_por_s),segundos:num(m&&m.segundos)},maestro:{tentativas:r&&Number.isInteger(r.tentativas_modelo)&&r.tentativas_modelo>=0?r.tentativas_modelo:null,segundos:num(r&&r.tempo_maestro_s),modelos:modelos}};
  }
  var ultimoDiagnostico=null;
  function exportarDiagnosticoLocal(){
    var dados=montarDiagnosticoLocal(ultimasMedidas,ultimoDiagnostico,fluxo),url=null,a=null;
    try{url=URL.createObjectURL(new Blob([JSON.stringify(dados,null,2)],{type:'application/json'}));a=document.createElement('a');a.href=url;a.download='bim-diagnostico.json';document.body.appendChild(a);a.click();$('#statusDiagnostico').textContent='Exportação solicitada. Confira a pasta de downloads.'}
    catch(e){$('#statusDiagnostico').textContent='Não foi possível exportar o diagnóstico nesta janela.'}
    finally{if(a)a.remove();if(url)setTimeout(function(){URL.revokeObjectURL(url)},1000)}
  }
  function atualizarDiagnostico(r){
    ultimoDiagnostico=r?{tentativas_modelo:r.tentativas_modelo,tempo_maestro_s:r.tempo_maestro_s,modelos_tentados:Array.isArray(r.modelos_tentados)?r.modelos_tentados.slice(0,3).map(function(x){return x&&{modelo:x.modelo,ok:x.ok}}):[]}:null;
    var d=diagnosticoTentativa(r);
    $('#diagTentativas').textContent=d.tentativas===null?'—':String(d.tentativas);
    $('#diagTempo').textContent=d.segundos===null?'—':d.segundos.toLocaleString('pt-BR')+' s';
    $('#diagModelos').textContent=d.cadeia;
  }
  function atualizarContexto(){
    var r=resumoContexto(ultimasMedidas),fmt=function(v){return v===null?'—':v.toLocaleString('pt-BR')};
    $('#contextoPct').textContent=r.pct===null?'—':r.pct+'%';
    $('#contextoBarra').style.width=(r.pct===null?0:r.pct)+'%';
    $('#contextoTokens').textContent=r.limite===null?'Janela solicitada não informada':fmt(r.limite)+' tokens de janela solicitada ao Ollama';
    $('#ctxEntrada').textContent=fmt(r.entrada);$('#ctxSaida').textContent=fmt(r.saida);
    $('#ctxVelocidade').textContent=r.velocidade===null?'—':fmt(r.velocidade)+' tokens/s';
    $('#ctxTempo').textContent=r.segundos===null?'—':fmt(r.segundos)+' s';
    $('#ctxTentativas').textContent=fmt(r.tentativas);
    $('#ctxMensagens').textContent=historico.length+' mensagens';
    $('#ctxAtivo').textContent=Math.min(12,historico.length)+' de até 12 mensagens anteriores';
  }
  function limparMedidas(){ultimasMedidas=null;atualizarDiagnostico(null);$('#modelo').textContent='Última resposta: —';$('#ctxModelo').textContent='—';atualizarContexto()}

  function registrarPedido(hist,texto){var contexto=hist.slice(-12);hist.push({quem:'doug',fala:texto});return contexto}
  function mensagem(tipo,texto,erro){var d=document.createElement('div');d.className='mensagem '+tipo+(erro?' erro':'');var b=document.createElement('div');b.className='bolha';b.textContent=texto;d.appendChild(b);$('#mensagens').appendChild(d);$('#conversa').scrollTop=$('#conversa').scrollHeight;atualizarContexto();return d}
  function digitando(){var d=mensagem('bim','');d.classList.add('esperando');d.querySelector('.bolha').innerHTML='<span class="digitando"><i></i><i></i><i></i></span>';return d}
  var contextoAudio=null;
  function acompanharAmplitude(a){if(!window.BIMOrb||!window.BIMOrb.setAudioLevel||!(window.AudioContext||window.webkitAudioContext))return null;try{contextoAudio=contextoAudio||new (window.AudioContext||window.webkitAudioContext)();if(contextoAudio.state!=='running')return null;var fonte=contextoAudio.createMediaElementSource(a),an=contextoAudio.createAnalyser(),dados=new Uint8Array(128);an.fftSize=256;an.smoothingTimeConstant=.68;fonte.connect(an);an.connect(contextoAudio.destination);var ativo=true;function ler(){if(!ativo)return;an.getByteTimeDomainData(dados);var soma=0;for(var i=0;i<dados.length;i++){var x=(dados[i]-128)/128;soma+=x*x}var rms=Math.sqrt(soma/dados.length),nivel=rms<.012?0:Math.min(1.35,Math.pow(rms*4.8,.78));window.BIMOrb.setAudioLevel(nivel);requestAnimationFrame(ler)}requestAnimationFrame(ler);return function(){ativo=false;window.BIMOrb.setAudioLevel(0);try{fonte.disconnect();an.disconnect()}catch(e){}}}catch(e){return null}}
  // Libera o estado de áudio mesmo quando o WebView não entrega ended/error.
  function vigiarReproducao(audio,aoFalhar,agendar=setTimeout,cancelar=clearTimeout,limite=20000){
    var timer=null,encerrado=false,ultimo=-1;
    function armar(){if(encerrado)return;if(timer!==null)cancelar(timer);timer=agendar(function(){if(encerrado)return;encerrado=true;timer=null;aoFalhar()},limite)}
    function progresso(){if(encerrado)return;var t=Number(audio.currentTime);if(Number.isFinite(t)&&t>ultimo+.01){ultimo=t;armar()}}
    function parar(){encerrado=true;if(timer!==null)cancelar(timer);timer=null}
    armar();return {progresso:progresso,parar:parar};
  }
  // Limite de espera do cliente: não repete pedidos nem afirma cancelar o trabalho no servidor.
  async function esperarSintese(enviar,limite=120000,agendar=setTimeout,cancelar=clearTimeout,criarControle=()=>new AbortController()){
    var controle=criarControle(),timer=null;
    try{
      var prazo=new Promise(function(_,falhar){timer=agendar(function(){falhar(Error('Tempo limite da síntese atingido. O texto está disponível; a geração de áudio pode continuar no servidor.'));controle.abort()},limite)});
      return await Promise.race([Promise.resolve().then(function(){return enviar(controle.signal)}),prazo]);
    }finally{if(timer!==null)cancelar(timer)}
  }
  // Somente falas vinculadas a um passo do tour têm validade temporária.
  function vigiarValidadeVoz(valido,aoInvalidar,agendar=setInterval,cancelar=clearInterval){
    var timer=null,encerrado=false;
    function parar(){encerrado=true;if(timer!==null){cancelar(timer);timer=null}}
    function verificar(){if(!encerrado&&!valido()){parar();aoInvalidar()}}
    timer=agendar(verificar,100);verificar();
    return parar;
  }
  function suspenderEscuta(){
    if(!reconhecimento)return;
    var rec=reconhecimento;reconhecimento=null;
    try{rec.abort()}catch(e){}
  }
  function falar(texto,tom,valido){
    var vigente=typeof valido==='function'?valido:function(){return true},cancelada=false;
    if(!vigente())return Promise.resolve(false);
    suspenderEscuta();
    return esperarSintese(function(signal){return fetch(PONTE+'/api/conversa/falar',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({texto:texto,tom:tom||'calmo'}),signal:signal}).then(function(r){return r.json()})}).then(function(v){
      if(!vigente())return false;
      if(!v||!v.ok||typeof v.wav_b64!=='string'||!v.wav_b64){mensagem('bim','A voz não respondeu: '+((v&&v.erro)||'áudio indisponível'),true);return false}
      return new Promise(function(ok){
        var a=new Audio('data:audio/wav;base64,'+v.wav_b64),finalizado=false,pararAmplitude=null,pulsar=null,iniciou=false,pararValidade=null;
        audioAtual=a;
        var vigia=vigiarReproducao(a,function(){fim(false);try{a.pause()}catch(e){}});
        function fim(sucesso){
          if(finalizado)return;finalizado=true;vigia.parar();if(pararValidade)pararValidade();a.ontimeupdate=null;a.onplaying=null;a.onended=null;a.onerror=null;a.onpause=null;
          if(pulsar!==null)clearInterval(pulsar);
          if(pararAmplitude)pararAmplitude();
          if(audioAtual===a)audioAtual=null;
          if(estadoOrb==='falando')estado(ocupado?'pensando':'repouso',ocupado?'Finalizando resposta…':'Pronto para conversar');
          ok(sucesso);
        }
        a.onplaying=function(){
          if(finalizado||iniciou)return;if(!vigente()){interromper();return}iniciou=true;
          estado('falando','BIM falando…');if(window.BIMOrb)window.BIMOrb.pulse(1);
          pararAmplitude=acompanharAmplitude(a);
          if(!pararAmplitude)pulsar=setInterval(function(){if(window.BIMOrb)window.BIMOrb.pulse(.55+Math.random()*.4)},260);
        };
        a.ontimeupdate=vigia.progresso;
        a.onended=function(){fim(true)};
        a.onerror=function(){fim(false)};
        a.onpause=function(){if(!a.ended)fim(false)};
        function interromper(){cancelada=true;fim(false);try{a.pause()}catch(e){}}
        if(typeof valido==='function')pararValidade=vigiarValidadeVoz(vigente,interromper);
        if(finalizado)return;
        try{Promise.resolve(a.play()).catch(function(){fim(false)})}catch(e){fim(false)}
      }).then(function(sucesso){if(!sucesso&&!cancelada&&vigente())mensagem('bim','Não foi possível reproduzir a voz. O texto continua disponível.',true);return sucesso});
    }).catch(function(e){if(vigente())mensagem('bim','A voz não respondeu: '+e.message,true);return false});
  }

  /* 06/12: o que já existia na tela 488 e faltava aqui. (a) o tour guiado fala cada balão com a voz do BIM; (b) lembrete da agenda quando a hora chega;
     (c) resumo periódico do gerente do desenvolvimento (bim_config.json, gerente.aviso_horas). Nada disso fala por cima de uma conversa em andamento. */
  async function aguardarVozLivre(livre,valido,esperar,limite=2400){
    for(var i=0;i<=limite;i++){
      if(!valido())return false;
      if(livre())return true;
      if(i<limite)await esperar(250);
    }
    return false;
  }
  window.BIMVivo={falar:async function(texto,tom,valido){
    texto=String(texto||'').trim();valido=typeof valido==='function'?valido:function(){return true};
    if(!texto)return false;
    var livre=await aguardarVozLivre(function(){return reservarTurno(function(){return !ocupado&&!audioAtual},function(){ocupado=true})},valido,function(ms){return new Promise(function(ok){setTimeout(ok,ms)})});
    if(!livre)return false;
    try{if(!valido())return false;return await falar(texto,tom||'calmo',valido)}finally{ocupado=false;estado('repouso','Pronto para conversar');if(modoVoz)setTimeout(function(){if(modoVoz)iniciarEscuta()},550)}
  },
    ocupado:function(){return ocupado||estadoOrb==='falando'||estadoOrb==='pensando'}};
  function falarAvisos(fs){
    var itens=prepararFalas(fs,function(f){historico.push({quem:'bim',fala:f.fala});return mensagem('bim',f.fala)});
    return narrarFalas(itens,falar,function(m){m.classList.add('falada')});
  }
  function avisosAutomaticos(){
    if(ocupado||audioAtual||estadoOrb!=='repouso'||(window.Tour&&window.Tour.ativo()))return;
    ocupado=true;
    post('/api/agenda/vencidos',{}).then(function(a){
      if(a&&a.ok&&a.vencidos&&a.vencidos.length){$('#conversa').classList.add('com-mensagens');return falarAvisos(a.vencidos.slice(0,3).map(function(v){return{fala:'Lembrete: '+v.texto+'.',tom:'curioso'}}))}
      return post('/api/claude/respostas',{}).then(function(c){
        if(c&&c.ok&&c.falas&&c.falas.length){$('#conversa').classList.add('com-mensagens');return falarAvisos(c.falas)}
        return post('/api/gerente/aviso',{}).then(function(g){if(g&&g.ok&&g.falas&&g.falas.length){$('#conversa').classList.add('com-mensagens');return falarAvisos(g.falas)}
          if(Date.now()-ultimoAvisoConselho<180000)return;
          return get('/api/conselho/estado').then(function(c){if(!c||!c.ok||!c.avisos||!c.avisos.length)return;ultimoAvisoConselho=Date.now();
            return post('/api/conselho/avisos',{}).then(function(a){if(a&&a.ok&&a.avisos&&a.avisos.length){$('#conversa').classList.add('com-mensagens');return falarAvisos([{fala:'Ideia do conselho: '+a.avisos[a.avisos.length-1].texto,tom:'curioso'}])}})})})})
    }).catch(function(){}).then(function(){ocupado=false;if(estadoOrb==='falando')estado('repouso','Pronto para conversar');if(modoVoz)setTimeout(function(){if(modoVoz)iniciarEscuta()},550)})}
  setInterval(avisosAutomaticos,15000);
  /* Entrada local usada por atalhos e pela prova assistida. O texto aparece
     como mensagem do Douglas e percorre exatamente o mesmo enviar(). */
  // Vincula a consulta assíncrona ao contexto existente quando ela começou.
  function receberComandoConsultado(r,sessao,atual,enviar,recuperar){
    if(!r||r.ok!==true||typeof r.texto!=='string'||!r.texto.trim())return;
    if(sessao!==atual)return recuperar(r.texto);
    return enviar(r.texto);
  }
  var consultaComando=false;setInterval(function(){if(ocupado||audioAtual||consultaComando)return;consultaComando=true;var sessao=geracaoConversa;get('/api/ui/comando').then(function(r){return receberComandoConsultado(r,sessao,geracaoConversa,enviar,function(texto){pedidoNaoEnviado(texto,'A conversa mudou durante a consulta do comando. ')})}).catch(function(){}).finally(function(){consultaComando=false})},1000);
  function validarEventoInterno(anterior,e){
    if(!e||typeof e!=='object')throw Error('Evento inválido da ponte');
    if(e.tipo==='resultado'){if(anterior<0||anterior===3||!e.resultado||typeof e.resultado!=='object'||Array.isArray(e.resultado)||typeof e.resultado.ok!=='boolean')throw Error('Resultado inválido ou duplicado');if(e.etapas!==undefined&&(!Array.isArray(e.etapas)||e.etapas.length!==anterior+1||e.etapas.some(function(x,i){return x!==['pedido','plano','execucao'][i]})))throw Error('Resumo de etapas divergente');return 3}
    if(e.tipo!=='etapa'||anterior>=2||e.etapa!==['pedido','plano','execucao'][anterior+1]||typeof e.detalhe!=='string')throw Error('Evento interno fora de ordem');
    return anterior+1;
  }
  function estadoEtapasNucleo(indice,final,ok){
    return [0,1,2].map(function(i){if(i>indice)return final?'nao-confirmado':'aguarda';if(i<indice)return 'feito';return final?(ok?'feito':'erro'):'ativo'});
  }
  function pintarEtapasNucleo(indice,final,ok){
    var estados=estadoEtapasNucleo(indice,final,ok);
    document.querySelectorAll('#etapasNucleo li').forEach(function(li,i){
      li.dataset.estado=estados[i];
      if(estados[i]==='nao-confirmado')li.querySelector('small').textContent='Não informada nesta rota';
    });
  }
  // Leitura incremental: UTF-8 estrito, limites por registro e resultado único.
  function criarLeitorNDJSON(aoEvento,limite=16*1024*1024){
    var decoder=new TextDecoder('utf-8',{fatal:true}),pendente='',encerrado=false;
    function linha(s){if(s.length>limite)throw Error('Registro da ponte excede o limite');if(s.trim())aoEvento(JSON.parse(s))}
    return {receber:function(bytes,final=false){
      if(encerrado)throw Error('Fluxo já encerrado');
      pendente+=decoder.decode(bytes,{stream:!final});
      var linhas=pendente.split('\n');pendente=linhas.pop();linhas.forEach(linha);
      if(pendente.length>limite)throw Error('Registro da ponte excede o limite');
      if(final){encerrado=true;linha(pendente);pendente=''}
    }};
  }
  // O último evento confirmado determina o prazo de inatividade do transporte.
  function vigiarFluxo(aoExpirar,limite=600000,agendar=setTimeout,cancelar=clearTimeout){
    var timer=null,encerrado=false,geracao=0;
    function parar(){encerrado=true;geracao++;if(timer!==null)cancelar(timer);timer=null}
    function renovar(){if(encerrado)return false;if(timer!==null)cancelar(timer);var g=++geracao;timer=agendar(function(){if(encerrado||g!==geracao)return;parar();aoExpirar()},limite);return true}
    renovar();return {renovar:renovar,parar:parar};
  }
  // O evento final é o limite lógico do protocolo; não depende de EOF do servidor.
  async function consumirFluxo(reader,leitor,concluido){
    while(!concluido()){
      var r=await reader.read();
      leitor.receber(r.value,r.done);
      if(r.done)break;
    }
    if(!concluido())throw Error('Ponte encerrou sem resultado final');
  }
  // Confirma o resultado somente após validar todos os eventos recebidos no quadro final.
  function criarEstadoFluxoRecebido(){
    var indice=-1,final=null,confirmado=-1;
    return {
      receber(e){var anterior=indice;indice=validarEventoInterno(indice,e);if(e.tipo==='resultado'){final=e;confirmado=anterior}else confirmado=indice;return indice},
      terminou(){return indice===3},
      ultimo(){return confirmado},
      resultado(){if(indice!==3||!final)throw Error('Resultado final ausente');return final}
    }
  }
  async function postFluxo(obj){
    var controle=new AbortController(),expirou=false,indice=-1,reader=null,recebido=criarEstadoFluxoRecebido();
    var vigia=vigiarFluxo(function(){expirou=true;controle.abort()});
    try{
    var res=await fetch(PONTE+'/api/conversa/texto/fluxo',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(obj),signal:controle.signal});
    if(!res.ok){var erro=await res.json();throw Error(erro.erro||'Ponte indisponível')}
    if(!res.body||!(res.headers.get('Content-Type')||'').includes('application/x-ndjson'))throw Error('Ponte sem fluxo compatível. Atualize o programa.');
    reader=res.body.getReader();
    function evento(e){indice=recebido.receber(e);vigia.renovar();if(e.tipo==='resultado')return;pintarEtapasNucleo(indice,false,false);var detalhe=e.detalhe+(Number.isFinite(e.ms)?' · '+(e.ms/1000).toFixed(2)+' s':'');document.querySelectorAll('#etapasNucleo li')[indice].querySelector('small').textContent=detalhe;$('#fluxoInterno').textContent=e.etapa.toUpperCase()+' · '+detalhe}
    var leitor=criarLeitorNDJSON(evento);
    await consumirFluxo(reader,leitor,function(){return recebido.terminou()});var final=recebido.resultado();pintarEtapasNucleo(recebido.ultimo(),true,final.resultado.ok===true);$('#fluxoInterno').textContent='Núcleo retornou'+(Number.isFinite(final.ms)?' · '+(final.ms/1000).toFixed(2)+' s':'');return final.resultado
    }catch(e){pintarEtapasNucleo(recebido.ultimo(),true,false);$('#fluxoInterno').textContent='Fluxo não confirmado: '+e.message;if(expirou)throw Error('Sem eventos da ponte por 10 minutos. A execução pode continuar no servidor; não reenvie automaticamente.');throw e}
    finally{vigia.parar();if(reader)try{Promise.resolve(reader.cancel()).catch(function(){})}catch(e){}}
  }
  // Limite já aplicado pelo Maestro: não deixar a interface fingir que enviou o texto inteiro.
  function tamanhoPedido(texto){return Array.from(String(texto||'').trim()).length}
  function pedidoCabe(texto){return tamanhoPedido(texto)<=1500}
  function montarPreviaAnexo(nome,texto){
    var n=Array.from(String(nome||'arquivo')).slice(0,160).join(''),conteudo=Array.from(String(texto||''));
    var inicio='Arquivo '+n+':\n',fim='\n\nResuma em até 3 frases o conteúdo.';
    var limite=1500-Array.from(inicio+fim).length,parcial=conteudo.length>limite;
    if(parcial){inicio='Prévia do arquivo '+n+' (não é o arquivo completo):\n';fim='\n\nResuma somente o trecho apresentado.';limite=1500-Array.from(inicio+fim).length}
    var lidos=Math.min(conteudo.length,limite);
    return {pedido:inicio+conteudo.slice(0,lidos).join('')+fim,parcial:parcial,lidos:lidos,total:conteudo.length};
  }
  // A resposta inteira fica disponível antes de solicitar qualquer áudio.
  function prepararFalas(falas,registrar){
    return falasValidas(falas).map(function(f){return {fala:f,elemento:registrar(f)}});
  }
  function falasValidas(falas){return (Array.isArray(falas)?falas:[]).filter(function(f){return f&&typeof f.fala==='string'&&f.fala.trim()})}
  function respostaApresentavel(r,tourDisponivel){
    if(!r||r.ok!==true)return false;
    if(r.vazio)return true;
    return falasValidas(r.falas).length>0||Boolean(tourDisponivel&&['iniciar','proximo','voltar','repetir','pausar','continuar','sair'].includes(r.tour));
  }
  async function narrarFalas(itens,narrar,marcar){
    for(var i=0;i<itens.length;i++){
      var item=itens[i];
      if(await narrar(item.fala.fala,item.fala.tom))marcar(item.elemento);
    }
  }
  function recuperarRascunho(atual,texto){return String(atual||'').trim()?String(atual):String(texto||'')}
  function pedidoNaoEnviado(texto,motivo){
    var campo=$('#entrada'),anterior=campo.value;
    campo.value=recuperarRascunho(anterior,texto);
    campo.dispatchEvent(new Event('input'));
    mensagem('bim','Pedido não enviado. '+(motivo||'')+(anterior.trim()?'Seu rascunho foi preservado; copie o pedido abaixo para reenviar.':'O pedido foi devolvido ao campo de digitação.')+'\n'+texto,true);
  }
  // A espera pertence à conversa que originou o pedido.
  // Reserva síncrona: o turno não pode ser tomado por outra promessa após a confirmação.
  function reservarTurno(livre,reservar){if(!livre())return false;reservar();return true}
  async function aguardarTurno(livre,vigente,esperar,limite=200){
    for(var w=0;w<=limite;w++){
      if(!vigente())return 'obsoleto';
      if(livre())return 'livre';
      if(w<limite)await esperar(300);
    }
    return 'ocupado';
  }
  async function enviar(texto){texto=String(texto||'').trim();if(!texto)return;if(!pedidoCabe(texto)){mensagem('bim','O núcleo aceita até 1.500 caracteres por pedido. Divida o texto para evitar cortes.',true);return}
    /* 07/12: antes, uma mensagem escrita enquanto eu falava um aviso (agenda, Claude, conselho) era jogada fora calada. Agora ela espera a vez (até 60 s). */
    var sessao=geracaoConversa,turno=await aguardarTurno(function(){return reservarTurno(function(){return !ocupado&&!audioAtual},function(){ocupado=true})},function(){return sessao===geracaoConversa},function(ms){return new Promise(function(ok){setTimeout(ok,ms)})});
    if(sessao!==geracaoConversa||turno==='obsoleto'){mensagem('bim','Pedido anterior não enviado: a conversa mudou durante a espera. Nenhum comando foi executado.',true);return}
    if(turno!=='livre'){pedidoNaoEnviado(texto);return}suspenderEscuta();limparMedidas();atualizarModoInformado(null);reiniciarFluxo();mostrarFluxo('pedido');var contextoAnterior=registrarPedido(historico,texto);$('#conversa').classList.add('com-mensagens');mensagem('usuario',texto);var espera=digitando();estado('pensando','Pensando e consultando os recursos…');try{mostrarFluxo('ponte','Pedido enviado à ponte; aguardando eventos reais.');var r=await postFluxo({texto:texto,historico:contextoAnterior,tour_ativo:!!(window.BIMTour&&window.BIMTour.ativo())});espera.remove();if(!r||typeof r!=='object')throw Error('Resposta inválida da ponte');mostrarFluxo('retorno',rotaConfirmada(r));atualizarModoInformado(r.modo);if(r.ok&&r.medidas&&r.medidas.modelo){ultimasMedidas=Object.assign({},r.medidas,{tentativas_modelo:r.tentativas_modelo});$('#modelo').textContent='Última resposta: '+r.medidas.modelo;const cadeia=Array.isArray(r.modelos_tentados)?r.modelos_tentados.filter(x=>x&&typeof x.modelo==='string').map(x=>x.modelo+(x.ok?' (OK)':' (falhou)')):[];$('#ctxModelo').textContent=r.medidas.modelo+(cadeia.length>1?' · recuperação: '+cadeia.join(' → '):'');atualizarContexto()}else if(r.ok){limparMedidas()}atualizarDiagnostico(r);if(r.tela)aplicarTela(r.tela);if(r.ok&&r.tour&&window.BIMTour)window.BIMTour.comando(r.tour);if(r.ok&&r.vazio){mostrarFluxo('resposta',r.eco?'Eco ignorado pelo núcleo.':'Nenhuma fala reconhecida.');estado('repouso','Pronto para continuar');return}if(!respostaApresentavel(r,Boolean(window.BIMTour))){mostrarFluxo('erro',r.erro||'Resposta vazia');mensagem('bim',r.erro||'Não consegui responder agora.',true);estado('repouso','Falha na resposta');return}var itens=prepararFalas(r.falas,function(f){historico.push({quem:'bim',fala:f.fala});return mensagem('bim',f.fala)});if(Array.isArray(r.avisos_registro))r.avisos_registro.filter(function(a){return typeof a==='string'&&a.trim()}).slice(0,4).forEach(function(a){mensagem('bim',a,true)});mostrarFluxo('resposta',(itens.length?'Resposta textual apresentada':'Comando de tour encaminhado')+' · '+rotaConfirmada(r));await narrarFalas(itens,falar,function(m){m.classList.add('falada')});estado('repouso','Pronto para continuar')}catch(e){espera.remove();if(!fluxo.erro&&fluxo.etapa<4)mostrarFluxo('erro',e.message);mensagem('bim','A ponte local não respondeu: '+e.message,true);estado('repouso','Ponte indisponível')}finally{ocupado=false;if(modoVoz)setTimeout(function(){if(modoVoz)iniciarEscuta()},550)}}
  window.BIMEnviar=enviar;
  var comandoInicial=new URLSearchParams(location.search).get('comando');
  if(comandoInicial)setTimeout(function(){enviar(comandoInicial)},1200);
  $('#formulario').addEventListener('submit',function(e){e.preventDefault();var v=$('#entrada').value;if(!v.trim())return;if(!pedidoCabe(v)){mensagem('bim','O texto ultrapassa 1.500 caracteres; ele foi mantido no campo para você dividir.',true);return}$('#entrada').value='';$('#entrada').style.height='44px';enviar(v)});$('#entrada').addEventListener('keydown',function(e){if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing&&e.keyCode!==229){e.preventDefault();$('#formulario').requestSubmit()}});$('#entrada').addEventListener('input',function(){this.style.height='44px';this.style.height=Math.min(150,this.scrollHeight)+'px'});
  $('#alternarMenu').onclick=function(){var fechado=$('#app').classList.toggle('menu-fechado');this.setAttribute('aria-expanded',String(!fechado))};if(matchMedia('(max-width:680px), (max-height:500px) and (orientation:landscape)').matches){$('#app').classList.add('menu-fechado');$('#alternarMenu').setAttribute('aria-expanded','false')}$('#textoMaior').onclick=function(){var n=parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--escala'))||1;n=n>=1.2?1:Math.round((n+.1)*10)/10;document.documentElement.style.setProperty('--escala',n)};$('#novaConversa').onclick=function(){if(ocupado||audioAtual){mensagem('bim','Finalize a consulta atual antes de mudar de conversa.',true);return}geracaoConversa++;suspenderEscuta();if(modoVoz)setTimeout(function(){if(modoVoz)iniciarEscuta()},550);ocultarPrevia();$('.cabecalho-conversa h1').textContent='BIM — Núcleo e projetos';document.querySelectorAll('.conversa-arvore.ativa').forEach(function(x){x.classList.remove('ativa')});historico=[];limparMedidas();reiniciarFluxo();document.querySelectorAll('#fluxoReal li').forEach(function(li){li.dataset.estado='aguarda'});$('#fluxoDetalhe').textContent=fluxo.detalhe;$('#conversa').classList.remove('com-mensagens');atualizarContexto();$('#mensagens').innerHTML='';$('#boasVindas').style.display='grid';estado('repouso','Nova conversa pronta')};$('#limpar').onclick=$('#novaConversa').onclick;$('#buscar').oninput=function(){var q=this.value.toLowerCase();document.querySelectorAll('.mensagem').forEach(function(m){m.style.display=!q||m.textContent.toLowerCase().includes(q)?'flex':'none'})};
  // Uma sessão de microfone entrega no máximo um resultado e ignora eventos tardios.
  function receberDitado(rec,atual,e){
    if(rec!==atual||rec.bimRecebido)return '';
    var r=e&&e.results&&e.results[e.resultIndex||0];
    if(!r||r.isFinal===false||!r[0]||typeof r[0].transcript!=='string')return '';
    var texto=r[0].transcript.trim();if(!texto)return '';
    rec.bimRecebido=true;return texto;
  }
  function classificarFalhaMicrofone(erro){
    if(erro==='not-allowed'||erro==='service-not-allowed')return {parar:true,mensagem:'Permissão de microfone negada. Verifique as permissões do Windows e da janela do BIM antes de reativar a voz.'};
    if(erro==='audio-capture')return {parar:true,mensagem:'Microfone indisponível. Verifique a conexão e o dispositivo de entrada.'};
    if(erro==='language-not-supported')return {parar:true,mensagem:'O reconhecimento de português não está disponível neste ambiente.'};
    if(erro==='network')return {parar:true,mensagem:'Serviço de reconhecimento indisponível. Você pode continuar por texto e reativar a voz manualmente.'};
    if(erro==='no-speech'||erro==='aborted')return {parar:false,mensagem:''};
    return {parar:true,mensagem:'O reconhecimento falhou. Continue por texto ou tente reativar o microfone.'};
  }
  function refletirModoVoz(){
    var b=$('#modoVoz');b.setAttribute('aria-pressed',String(modoVoz));b.textContent=modoVoz?'Voz ligada':'Voz';b.setAttribute('aria-label',modoVoz?'Desligar modo de conversa por voz':'Ligar modo de conversa por voz');
  }
  function encerrarModoVoz(texto){modoVoz=false;refletirModoVoz();suspenderEscuta();if(!ocupado&&!audioAtual)estado('repouso','Microfone desligado');if(texto)mensagem('bim',texto,true)}
  function iniciarEscuta(){if(ocupado||audioAtual||reconhecimento)return;if(!('webkitSpeechRecognition'in window||'SpeechRecognition'in window)){encerrarModoVoz('O reconhecimento de voz não está disponível nesta janela.');return}var R=window.SpeechRecognition||window.webkitSpeechRecognition,rec=new R();reconhecimento=rec;rec.lang='pt-BR';rec.interimResults=false;rec.continuous=false;estado('ouvindo','Ouvindo você…');rec.onresult=function(e){var t=receberDitado(rec,reconhecimento,e);if(!t)return;if(!pedidoCabe(t)){if(!$('#entrada').value.trim())$('#entrada').value=t;mensagem('bim','Ditado acima do limite de 1.500 caracteres. Divida o texto antes de enviar.',true);return}enviar(t)};rec.onerror=function(e){if(reconhecimento!==rec)return;var falha=classificarFalhaMicrofone(e.error);if(falha.parar)encerrarModoVoz(falha.mensagem)};rec.onend=function(){if(reconhecimento!==rec)return;reconhecimento=null;if(!ocupado&&!audioAtual)estado('repouso',modoVoz?'Modo voz ligado — ouvindo novamente':'Pronto para continuar');if(modoVoz&&!ocupado)setTimeout(function(){if(modoVoz)iniciarEscuta()},700)};try{rec.start()}catch(e){encerrarModoVoz('Não foi possível iniciar o microfone. Verifique o dispositivo e tente novamente.');}};
  $('#microfone').onclick=function(){iniciarEscuta()};
  $('#modoVoz').onclick=function(){modoVoz=!modoVoz;refletirModoVoz();if(modoVoz){mensagem('bim','Modo de conversa por voz ligado. Pode falar comigo.',false);iniciarEscuta()}else{suspenderEscuta();if(!ocupado&&!audioAtual)estado('repouso','Modo voz desligado')}};
  function controleJanela(acao){if(window.pywebview&&window.pywebview.api&&window.pywebview.api[acao])return window.pywebview.api[acao]();if(acao==='fechar')return post('/api/programa/sair',{});mensagem('bim','Este controle exige a janela instalada do BIM.',true)}
  $('#minimizarJanela').onclick=function(){controleJanela('minimizar')};$('#maximizarJanela').onclick=function(){controleJanela('maximizar')};$('#fecharJanela').onclick=function(){modoVoz=false;if(reconhecimento)try{reconhecimento.abort()}catch(e){}if(audioAtual)audioAtual.pause();controleJanela('fechar')};
  carregarTela();
  get('/api/conversa/saude').then(function(s){if(s&&s.ok){estado('repouso','Pronto para conversar')}else estado('repouso','Núcleo parcialmente disponível')}).catch(function(){estado('repouso','Abra pelo iniciador do BIM')});
  get('/api/agenda/pendentes').then(function(a){if(a&&a.ok&&a.pendentes&&a.pendentes.length){var box=$('#threadsAtivas');box.innerHTML='';a.pendentes.slice(0,5).forEach(function(x){var ar=document.createElement('article');ar.innerHTML='<span class="giro"></span><div><b>'+String(x.texto||'Atividade').replace(/[<>]/g,'')+'</b><small>'+(x.quando||'Na agenda do BIM')+'</small></div>';box.appendChild(ar)});$('#qtdFila').textContent=a.pendentes.length}}).catch(function(){});
  function cartaoThread(titulo,detalhe,tipo){var ar=document.createElement('article'),ic=document.createElement('span'),div=document.createElement('div'),b=document.createElement('b'),s=document.createElement('small');ic.className=tipo==='feito'?'feito':tipo==='espera'?'espera':'giro';ic.textContent=tipo==='feito'?'✓':tipo==='espera'?'◌':'';b.textContent=String(titulo||'Atividade').replace(/_+/g,' ');s.textContent=detalhe||'';div.append(b,s);ar.append(ic,div);return ar}
  function carregarGerente(){get('/api/gerente/estado').then(function(g){if(!g||!g.ok)return;var at=$('#threadsAtivas'),ag=$('#threadsAguardando'),co=$('#threadsConcluidas');at.innerHTML='';ag.innerHTML='';co.innerHTML='';(g.rodando||[]).forEach(function(x){at.appendChild(cartaoThread(x,g.agora||'Em execução','giro'))});(g.pedidos_novos||[]).slice(0,5).forEach(function(x){ag.appendChild(cartaoThread(x,'Na fila do Triângulo','espera'))});(g.precisa_do_doug||[]).slice(0,3).forEach(function(x){ag.appendChild(cartaoThread('Precisa do Douglas',x,'espera'))});(g.terminou||[]).slice(0,5).forEach(function(x){co.appendChild(cartaoThread(x,'Concluído nas últimas 24 horas','feito'))});if(!at.children.length)at.appendChild(cartaoThread('Executor disponível',g.agora||'Nenhum trabalho rodando','feito'));if(!ag.children.length)ag.appendChild(cartaoThread('Nenhuma decisão pendente','As demais atividades podem continuar','feito'));if(!co.children.length)co.appendChild(cartaoThread('Nada concluído nas últimas 24 horas','O histórico permanece preservado','espera'));$('#qtdFila').textContent=(g.rodando||[]).length;$('#qtdAguardando').textContent=(g.pedidos_novos||[]).length+(g.precisa_do_doug||[]).length;$('#qtdConcluidas').textContent=(g.terminou||[]).length}).catch(function(){})}
  carregarGerente();setInterval(carregarGerente,30000);
  document.querySelectorAll('.abas button').forEach(function(botao){botao.onclick=function(){document.querySelectorAll('.abas button').forEach(function(b){b.classList.toggle('ativa',b===botao)});var q=botao.dataset.painel;$('#painelThreads').hidden=q!=='threads';$('#painelContexto').hidden=q!=='contexto';$('#painelConselho').hidden=q!=='conselho';atualizarContexto();if(q==='conselho')lerConselho()}});
  /* 07/12: CONSELHO DE AGENTES (bat\bim_conselho.py; aprovado pelo doug na avaliação de 07/12, item 6). Os 6 agentes discutem o assunto da conversa;
     a aba mostra as últimas falas e, quando um deles tem uma ideia (aviso), eu falo em voz alta no máximo a cada 3 minutos, só quando estou calado. */
  var ultimoAvisoConselho=0;
  function lerConselho(){return get('/api/conselho/estado').then(function(c){if(!c||!c.ok)return c;
    var bt=$('#ligaConselho');bt.textContent=c.ligado?'ligado':'desligado';bt.setAttribute('aria-pressed',c.ligado?'true':'false');
    $('#conselhoTema').textContent='Assunto: '+(c.tema||'—')+(c.erro?' · erro: '+c.erro:'');$('#conselhoVolta').textContent='volta '+(c.volta||0);
    var evs=(c.eventos||[]).slice(-12).reverse();if(evs.length){var box=$('#conselhoFalas');box.innerHTML='';evs.forEach(function(e){var a=document.createElement('article'),i=document.createElement('span'),d=document.createElement('div'),b=document.createElement('b'),m=document.createElement('small');
      i.className='bolinha-agente';i.style.background=e.cor||'#9fd8ea';b.textContent=e.nome||e.agente||'agente';m.textContent=e.texto||'';d.appendChild(b);d.appendChild(m);a.appendChild(i);a.appendChild(d);box.appendChild(a)})}
    return c}).catch(function(){})}
  $('#ligaConselho').onclick=function(){var liga=this.getAttribute('aria-pressed')!=='true';post('/api/conselho/ligar',{ligado:liga}).then(lerConselho)};
  setInterval(function(){if(!$('#painelConselho').hidden)lerConselho()},4000);
  window.BIMConselho={ler:lerConselho};
  /* 07/12: menu da esquerda de verdade. Conversa: volta para a conversa. Projetos: abre a árvore real. Artefatos: eu listo o que criei no workspace.
     Ferramentas: a lista do que você pode me pedir (cada linha preenche a caixa de escrever). */
  var DICAS=['o que tem na sua tela?','deixa a esfera maior','muda a esfera para o tema aurora','muda a cor do fundo para um azul bem escuro','aumenta as letras da conversa','desfaz',
    'pesquisa na internet quem foi Santos Dumont','procura nas suas memórias o que eu falei sobre a impressora','quanto é 17 vezes 23?','que horas são?',
    'anota que falta bateria','me lembra amanhã às 9 de comprar bateria','o que eu tenho na agenda?','lista a pasta do workspace','lê o arquivo notas_e_lembretes.md',
    'olha a minha tela','avisa o Claude que o BIM está pronto','o que o Claude respondeu?','faz a tarefa: organizar a pasta de downloads','como está a tarefa?','tour'];
  function mostrarFerramentas(){$('#conversa').classList.add('com-mensagens');var d=mensagem('bim','Você pode me pedir, por voz ou escrevendo (toque numa linha para usar):');var ul=document.createElement('div');ul.className='dicas-ferramentas';
    DICAS.forEach(function(t){var b=document.createElement('button');b.type='button';b.textContent=t;b.onclick=function(){$('#entrada').value=t;$('#entrada').focus()};ul.appendChild(b)});d.querySelector('.bolha').appendChild(ul)}
  document.querySelectorAll('.nav[data-nav]').forEach(function(b){b.onclick=function(){document.querySelectorAll('.nav[data-nav]').forEach(function(x){x.classList.toggle('ativo',x===b)});var q=b.dataset.nav;
    if(q==='conversa'){$('#entrada').focus()}else if(q==='projetos'){var a=$('#arvoreProjetos');a.scrollIntoView({behavior:'smooth',block:'start'});a.classList.add('realce');setTimeout(function(){a.classList.remove('realce')},1600)}
    else if(q==='artefatos'){enviar('lista a pasta do workspace')}else if(q==='ferramentas'){mostrarFerramentas()}}});
  $('#anexar').onclick=function(){$('#arquivoAnexo').click()};
  var geracaoConversa=0;
  $('#arquivoAnexo').onchange=function(){var f=this.files&&this.files[0];this.value='';if(!f)return;if(f.size>200000){mensagem('bim','Esse arquivo é grande demais para eu ler por aqui (máximo 200 KB de texto).',true);return}
    var r=new FileReader(),sessao=geracaoConversa;r.onload=function(){if(sessao!==geracaoConversa){mensagem('bim','Anexo não enviado: a conversa mudou durante a leitura. Selecione o arquivo novamente.',true);return}if(typeof r.result!=='string'||!r.result.trim()){mensagem('bim','O arquivo não contém texto legível.',true);return}var a=montarPreviaAnexo(f.name,r.result);if(a.parcial)mensagem('bim','Prévia do anexo: '+a.lidos+' de '+a.total+' caracteres serão analisados. O restante não foi enviado ao núcleo.',false);enviar(a.pedido)};r.onerror=function(){if(sessao===geracaoConversa)mensagem('bim','Não foi possível ler o anexo. Nenhum pedido foi enviado.',true)};r.readAsText(f)};
  document.querySelectorAll('.filtros button[data-filtro]').forEach(function(b){b.onclick=function(){document.querySelectorAll('.filtros button').forEach(function(x){x.classList.toggle('ativo',x===b)});var q=b.dataset.filtro;
    var g=document.querySelectorAll('#painelThreads .grupo');g.forEach(function(sec,i){sec.style.display=(q==='todas'||(q==='ativas'&&i===0)||(q==='aguardando'&&i===1))?'':'none'})}});
  var geracaoPrevia=0, paginaPrevia=null;
  function ocultarPrevia(){geracaoPrevia++;paginaPrevia=null;$('#previaConversa').hidden=true;$('#textoPrevia').textContent='';$('#estadoPrevia').textContent='';$('#anteriorPrevia').disabled=true;$('#proximaPrevia').disabled=true}
  function previaVigente(sessao,atual){return sessao===atual}
  function paginaValida(r,inicio){
    return !!(r&&r.ok&&typeof r.texto==='string'&&typeof r.versao==='string'&&r.versao&&r.inicio===inicio&&Number.isSafeInteger(r.fim)&&r.fim>=inicio&&Number.isSafeInteger(r.total_bytes)&&r.total_bytes>=r.fim&&(r.proximo===null||(Number.isSafeInteger(r.proximo)&&r.proximo===r.fim&&r.proximo>inicio&&r.proximo<r.total_bytes)));
  }
  async function abrirPrevia(c,sessao,inicio=0,versao='',anteriores=[]){
    var token=++geracaoPrevia,painel=$('#previaConversa'),texto=$('#textoPrevia'),aviso=$('#estadoPrevia');
    paginaPrevia=null;painel.hidden=false;texto.textContent='';aviso.textContent='Carregando relatório do índice…';$('#anteriorPrevia').disabled=true;$('#proximaPrevia').disabled=true;
    if(typeof c.id!=='string'||!c.id){aviso.textContent='Esta entrada não possui um relatório legível no índice.';return}
    try{
      var r=await get('/api/conversas/previa?id='+encodeURIComponent(c.id)+'&inicio='+inicio+'&versao='+encodeURIComponent(versao));
      if(!previaVigente(sessao,geracaoConversa))return;
      if(token!==geracaoPrevia)return;
      if(!paginaValida(r,inicio)||(versao&&r.versao!==versao))throw Error((r&&r.erro)||'Resposta inválida');
      texto.textContent=r.texto||'(Relatório vazio)';texto.scrollTop=0;
      paginaPrevia={c:c,sessao:sessao,inicio:inicio,versao:r.versao,anteriores:anteriores,proximo:r.proximo};
      $('#anteriorPrevia').disabled=!anteriores.length;$('#proximaPrevia').disabled=r.proximo===null;
      aviso.textContent='Página '+(anteriores.length+1)+' · bytes '+inicio.toLocaleString('pt-BR')+'–'+r.fim.toLocaleString('pt-BR')+' de '+r.total_bytes.toLocaleString('pt-BR')+'. Somente leitura; não enviado ao modelo.';
    }catch(e){if(previaVigente(sessao,geracaoConversa)&&token===geracaoPrevia)aviso.textContent='Não foi possível abrir o relatório: '+e.message}
  }
  $('#proximaPrevia').onclick=function(){var p=paginaPrevia;if(p&&p.proximo!==null)abrirPrevia(p.c,p.sessao,p.proximo,p.versao,p.anteriores.concat([p.inicio]))};
  $('#anteriorPrevia').onclick=function(){var p=paginaPrevia;if(p&&p.anteriores.length)abrirPrevia(p.c,p.sessao,p.anteriores.at(-1),p.versao,p.anteriores.slice(0,-1))};
  function conversaNaArvore(c){
    var b=document.createElement('button');b.className='conversa-arvore';b.textContent=c.titulo||'Conversa sem título';b.title=(c.ultima||'')+' · '+(c.situacao||'');
    b.onclick=function(){
      if(ocupado||audioAtual){mensagem('bim','Finalize a consulta atual antes de mudar de conversa.',true);return}
      document.querySelectorAll('.conversa-arvore').forEach(function(x){x.classList.remove('ativa')});b.classList.add('ativa');
      geracaoConversa++;suspenderEscuta();if(modoVoz)setTimeout(function(){if(modoVoz)iniciarEscuta()},550);ocultarPrevia();historico=[];limparMedidas();reiniciarFluxo();
      document.querySelectorAll('#fluxoReal li').forEach(function(li){li.dataset.estado='aguarda'});
      $('#fluxoDetalhe').textContent=fluxo.detalhe;$('#conversa').classList.remove('com-mensagens');
      $('#mensagens').innerHTML='';$('#boasVindas').style.display='none';$('.cabecalho-conversa h1').textContent=b.textContent;
      estado('repouso','Relatório do índice selecionado');atualizarContexto();abrirPrevia(c,geracaoConversa);
    };return b
  }
  $('#fecharPrevia').onclick=function(){ocultarPrevia();if(!historico.length)$('#boasVindas').style.display='grid'};
  function noProjeto(nome,conversas,aberto){var no=document.createElement('div');no.className='no-projeto'+(aberto?' aberto':'');var cab=document.createElement('button'),seta=document.createElement('span'),rot=document.createElement('b'),qtd=document.createElement('em'),filhos=document.createElement('div');seta.className='seta';seta.textContent='›';rot.textContent=nome;qtd.textContent=conversas.length;filhos.className='filhos';cab.append(seta,rot,qtd);conversas.forEach(function(c){filhos.appendChild(conversaNaArvore(c))});cab.onclick=function(){no.classList.toggle('aberto')};no.append(cab,filhos);return no}
  get('/api/conversas/arvore').then(function(a){if(!a||!a.ok)return;var raiz=$('#arvoreProjetos');raiz.innerHTML='';a.projetos.forEach(function(p,i){raiz.appendChild(noProjeto(p.nome,p.conversas,i===0))});raiz.appendChild(noProjeto('Sem projeto',a.sem_projeto,false))}).catch(function(){$('#arvoreProjetos').innerHTML='<div class="carregando-arvore">Árvore disponível ao abrir pelo iniciador do BIM.</div>'});
  var provedoresCache=[], operacaoProvedor=false, provedoresConfirmados=false;
  var modelosLocais=[];
  function preencherModelosLocais(){var local=$('#provedorEscolhido').value==='ollama', lista=$('#listaModelosLocais');$('#linhaModelosLocais').hidden=!local;lista.replaceChildren();var vazio=document.createElement('option');vazio.value='';vazio.textContent=modelosLocais.length?'Escolha um modelo instalado':'Nenhum modelo encontrado';lista.append(vazio);modelosLocais.forEach(function(nome){var o=document.createElement('option');o.value=nome;o.textContent=nome;lista.append(o)});lista.value=modelosLocais.includes($('#modeloEscolhido').value)?$('#modeloEscolhido').value:'';lista.disabled=operacaoProvedor||!provedoresConfirmados||!modelosLocais.length;validarModeloLocal()}
  function modeloValido(provedor,modelo,locais){return provedor!=='ollama'||locais.includes(String(modelo||'').trim())}
  function operacaoModeloPermitida(confirmados,ocupada,provedor,modelo,locais){return confirmados&&!ocupada&&typeof modelo==='string'&&!!modelo.trim()&&modeloValido(provedor,modelo,locais)}
  function validarModeloLocal(){var valido=operacaoModeloPermitida(provedoresConfirmados,operacaoProvedor,$('#provedorEscolhido').value,$('#modeloEscolhido').value,modelosLocais);$('#salvarProvedor').disabled=!valido;$('#testarProvedor').disabled=!valido;return valido}
  function bloquearProvedor(bloquear){operacaoProvedor=bloquear;['#provedorEscolhido','#modeloEscolhido','#chaveProvedor','#atualizarModelos'].forEach(function(s){$(s).disabled=bloquear});$('#listaModelosLocais').disabled=bloquear||!provedoresConfirmados||!modelosLocais.length;validarModeloLocal()}
  function mostrarConfigurado(d){var a=(d.provedores||[]).find(function(x){return x.ativo});if(a)$('#modeloConfigurado').textContent='Modelo configurado: '+a.nome+' · '+(a.modelo||'indisponível')+(a.modelo_salvo&&a.modelo_salvo!==a.modelo?' (alternativa ao modelo salvo)':'')}
  $('#listaModelosLocais').onchange=function(){if(this.value)$('#modeloEscolhido').value=this.value;validarModeloLocal()};
  $('#atualizarModelos').onclick=function(){carregarProvedores(true)};
  $('#modeloEscolhido').oninput=function(){var v=this.value;$('#listaModelosLocais').value=modelosLocais.includes(v)?v:'';validarModeloLocal()};
  function provedorAtual(){return provedoresCache.find(function(p){return p.id===$('#provedorEscolhido').value})||{}}
  function selecionarRascunhoModelo(provedores,rascunho){
    var ativo=provedores.find(function(p){return p.ativo})||provedores[0]||{};
    if(rascunho&&provedores.some(function(p){return p.id===rascunho.id}))return {id:rascunho.id,modelo:rascunho.modelo};
    return {id:ativo.id,modelo:ativo.modelo||''};
  }
  function desenharProvedores(d,rascunho){
    if(!d||!d.ok||!Array.isArray(d.provedores)||!d.provedores.some(function(p){return p&&p.ativo&&typeof p.id==='string'}))throw Error('Lista de provedores inválida');
    provedoresCache=d.provedores.filter(function(p){return p&&typeof p.id==='string'});
    modelosLocais=Array.isArray(d.modelos_locais)?d.modelos_locais.filter(function(n){return typeof n==='string'&&n}):[];
    var p=selecionarRascunhoModelo(provedoresCache,rascunho);
    if(p.id)$('#provedorEscolhido').value=p.id;
    $('#modeloEscolhido').value=p.modelo||'';$('#linhaChave').hidden=p.id==='ollama';
    if(!rascunho||rascunho.id!==p.id)$('#chaveProvedor').value='';
    provedoresConfirmados=true;mostrarConfigurado({provedores:provedoresCache});preencherModelosLocais();
    var ativos=provedoresCache.filter(function(x){return x.configurado}).map(function(x){return x.nome}).join(', ')||'nenhum';
    $('#statusProvedores').textContent='Em uso: '+((provedoresCache.find(function(x){return x.ativo})||{}).nome||'—')+'. Disponíveis: '+ativos+'. '+(d.aviso||'');
  }
  function invalidarProvedores(motivo){
    provedoresConfirmados=false;modelosLocais=[];provedoresCache=[];
    $('#modeloConfigurado').textContent='Modelo configurado: não confirmado';
    preencherModelosLocais();$('#statusProvedores').textContent=motivo;
  }
  // Prazo específico do painel: não interfere no fluxo de conversa nem repete operações.
  async function requisitarProvedor(enviar,limite,agendar=setTimeout,cancelar=clearTimeout,criarControle=()=>new AbortController()){
    var controle=criarControle(),timer=null;
    try{
      var prazo=new Promise(function(_,falhar){timer=agendar(function(){falhar(Error('Tempo limite do painel atingido; o servidor pode ainda estar processando. Atualize a lista antes de repetir uma alteração.'));controle.abort()},limite)});
      return await Promise.race([Promise.resolve().then(function(){return enviar(controle.signal)}),prazo]);
    }finally{if(timer!==null)cancelar(timer)}
  }
  function consultaProvedor(rota,obj,limite){
    return requisitarProvedor(function(signal){var op={signal:signal};if(obj!==undefined){op.method='POST';op.headers={'Content-Type':'application/json'};op.body=JSON.stringify(obj)}return fetch(PONTE+rota,op).then(function(r){return r.json()})},limite)
  }
  async function carregarProvedores(preservar){
    if(operacaoProvedor)return;
    var rascunho=preservar?{id:$('#provedorEscolhido').value,modelo:$('#modeloEscolhido').value}:null;
    bloquearProvedor(true);
    try{var d=await consultaProvedor('/api/provedores',undefined,20000);desenharProvedores(d,rascunho);return d}
    catch(e){invalidarProvedores('Não consegui ler os provedores: '+e.message+'. Atualize a lista antes de salvar ou testar.')}
    finally{bloquearProvedor(false)}
  }
  $('#abrirProvedores').onclick=function(){if(!$('#modalProvedores').open)$('#modalProvedores').showModal();carregarProvedores()};
  $('#modalProvedores').addEventListener('close',function(){$('#chaveProvedor').value=''});
  $('#provedorEscolhido').onchange=function(){var p=provedorAtual();$('#modeloEscolhido').value=p.modelo||'';$('#linhaChave').hidden=p.id==='ollama';$('#chaveProvedor').value='';preencherModelosLocais()};
  $('#salvarProvedor').onclick=async function(){if(!validarModeloLocal())return;var b={provedor:$('#provedorEscolhido').value,modelo:$('#modeloEscolhido').value.trim(),chave:$('#chaveProvedor').value,ativar:true};bloquearProvedor(true);$('#statusProvedores').textContent='Salvando com proteção local…';try{var d=await consultaProvedor('/api/provedores/configurar',b,30000);if(!d.ok)throw Error(d.erro||'falha ao salvar');desenharProvedores(d);atualizarModoInformado(null);$('#statusProvedores').textContent='Configuração salva. O modo profundo local requer Ollama ativo e modelo especializado instalado.'}catch(e){invalidarProvedores('Não foi possível confirmar a configuração: '+e.message+'. Atualize a lista antes de tentar novamente.')}finally{bloquearProvedor(false)}};
  $('#testarProvedor').onclick=async function(){if(!validarModeloLocal())return;var b={provedor:$('#provedorEscolhido').value,modelo:$('#modeloEscolhido').value.trim()};bloquearProvedor(true);$('#statusProvedores').textContent='Testando '+(b.modelo||b.provedor)+'…';try{var d=await consultaProvedor('/api/provedores/testar',b,90000);if(!d.ok)throw Error(d.erro||'sem resposta');$('#statusProvedores').textContent='Conexão confirmada ('+(d.modelo||b.modelo||b.provedor)+'): '+d.resposta}catch(e){$('#statusProvedores').textContent='Teste falhou: '+e.message}finally{bloquearProvedor(false)}};
  $('#exportarDiagnostico').onclick=exportarDiagnosticoLocal;
  carregarProvedores();
  atualizarContexto();
})();
