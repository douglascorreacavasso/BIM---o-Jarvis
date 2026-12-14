/* BIM — motor de chat compartilhado (bim.html + welcome.html).
   Sem framework. Fala com o Ollama local. Tudo em PT-BR.
   Recursos: orbe reativo à voz (só quando a BIM fala), anexo de arquivos,
   mídia inline, cards de download de doc/código, roteador de modelos,
   streaming de tokens, persistência e níveis de aprendizado.            */
(function () {
  'use strict';
  var OLLAMA = 'http://localhost:11434', WEBUI = 'http://localhost:3000';

  // roteador: papel -> [preferidos, fallback...]
  var ROUTER = {
    code:   ['deepseek-coder-v2:16b', 'deepseek-coder:6.7b', 'codellama:34b', 'qwen2.5-coder:32b'],
    reason: ['mistral:7b', 'dolphin-mistral', 'llama3.1:70b', 'llama3.1:8b'],
    fast:   ['llama3.2:3b', 'llama3.2', 'llama3.1:8b'],
    vision: ['qwen2.5-vl:7b', 'qwen2-vl:7b', 'llava:13b', 'llava']
  };
  var EXT = {python:'py', py:'py', javascript:'js', js:'js', typescript:'ts', ts:'ts',
    bash:'sh', sh:'sh', batch:'bat', bat:'bat', json:'json', html:'html', css:'css',
    sql:'sql', md:'md', markdown:'md', yaml:'yml', yml:'yml', '':'txt', text:'txt'};

  function esc(s){return String(s).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}
  function stat(k, n){ try{var s=JSON.parse(localStorage.getItem('bim_stats')||'{}'); s[k]=(s[k]||0)+(n||1); localStorage.setItem('bim_stats',JSON.stringify(s)); window.dispatchEvent(new Event('bim-stats'));}catch(e){} }
  window.bimStats = function(){ try{return JSON.parse(localStorage.getItem('bim_stats')||'{}');}catch(e){return {};} };

  function mount(cfg){
    var SYS = {role:'system', content: cfg.system ||
      ('Você é a BIM, a assistente de IA local do Douglas. Fale sempre português do Brasil, de forma direta e objetiva.\n'
      +'Regras: responda EXATAMENTE o que foi pedido — se a pergunta for "qual era o problema?", devolva uma lista curta dos problemas, não recomece a tarefa. Não repita saudações a cada mensagem. Não invente agentes, números ou capacidades que você não tem; se não souber, diga que não sabe.\n'
      +'Quando gerar código ou documento, entregue dentro de um bloco ``` com a linguagem certa (ex.: ```python). Mantenha o contexto da conversa inteira.\n'
      +'Por baixo você é coordenada pelo Orquestrador-Geral, que aciona os modelos (DeepSeek p/ código, Mistral p/ raciocínio) e os agentes especialistas — mas para o usuário você é uma única IA chamada BIM.')};;
    var $ = function(s){ return s ? document.querySelector(s) : null; };
    var elMsgs=$(cfg.msgs), elIn=$(cfg.input), elSend=$(cfg.send), elMic=$(cfg.mic),
        elAtt=$(cfg.attach), elModel=$(cfg.model), elStatus=$(cfg.status), elOrb=$(cfg.orb),
        elTts=$(cfg.tts), elLocked=$(cfg.locked);
    var online=false, speaking=false, rec=null, models=[], pendingImgs=[], pendingCtx=[];

    function load(){ try{var h=JSON.parse(localStorage.getItem('bim_history')||'null'); if(h&&h.length) return h;}catch(e){} return [SYS]; }
    function save(){ try{localStorage.setItem('bim_history',JSON.stringify(history));}catch(e){} }
    var history = load();

    function orb(on){ if(elOrb) elOrb.classList.toggle('talking', !!on); }
    function setStatus(s){
      online = (s==='online');
      if(elStatus){
        elStatus.className = ((elStatus.className||'').replace(/\b(on|off|checking)\b/g,'')).trim() + ' ' + (s==='online'?'on':s==='offline'?'off':'checking');
        elStatus.textContent = s==='online' ? '● BIM online' : s==='offline' ? '● offline — clique Executar BIM' : '● verificando…';
      }
      if(elLocked) elLocked.style.display = online ? 'none' : 'flex';
      if(elIn) elIn.disabled = !online;
      if(elSend) elSend.disabled = !online;
    }
    async function check(){
      setStatus('checking');
      try{
        var r = await fetch(OLLAMA+'/api/tags',{method:'GET'});
        if(r.ok){ var d=await r.json(); models=(d.models||[]).map(function(m){return m.name;}); fillModels(); setStatus('online'); return; }
      }catch(e){}
      setStatus('offline');
    }
    function fillModels(){
      if(!elModel || !models.length) return;
      var keep = elModel.value;
      elModel.innerHTML = '<option value="auto">Auto (a BIM decide)</option>'
        + '<option value="code">Código (DeepSeek)</option>'
        + '<option value="reason">Raciocínio (Mistral)</option>'
        + '<option value="fast">Rápido (leve)</option>'
        + '<optgroup label="instalados">'
        + models.map(function(m){return '<option value="m:'+m+'">'+esc(m)+'</option>';}).join('')
        + '</optgroup>';
      elModel.value = keep || 'auto';
    }
    function avail(list){ for(var i=0;i<list.length;i++){ if(models.indexOf(list[i])>=0) return list[i]; } return null; }
    function pickModel(text, hasImg){
      var mode = elModel ? elModel.value : 'auto';
      if(mode && mode.indexOf('m:')===0) return mode.slice(2);
      if(hasImg) return avail(ROUTER.vision) || models[0] || 'llava';
      if(mode==='code')   return avail(ROUTER.code)   || avail(ROUTER.reason) || models[0];
      if(mode==='reason') return avail(ROUTER.reason) || models[0];
      if(mode==='fast')   return avail(ROUTER.fast)   || models[0];
      // auto:
      var t=text.toLowerCase();
      if(/```|função|function|def |class |script|código|codigo|bug|erro|python|javascript|typescript|sql|regex|api|\.py|\.js|\.bat/.test(t)) return avail(ROUTER.code)||avail(ROUTER.reason)||models[0];
      if(t.length<60) return avail(ROUTER.fast)||avail(ROUTER.reason)||models[0];
      return avail(ROUTER.reason)||avail(ROUTER.fast)||models[0];
    }

    // ---- render markdown-lite + cards de código/doc + mídia ----
    function fileCardHTML(lang, code){
      var ext = EXT[(lang||'').toLowerCase()] || 'txt';
      var fn = 'bim_'+Date.now().toString(36)+'.'+ext;
      var m = code.match(/(?:#|\/\/|<!--)\s*(?:filename|arquivo)\s*[:=]\s*([\w.\-\/]+)/i);
      if(m) fn = m[1].split('/').pop();
      var id = 'cc'+Math.random().toString(36).slice(2,8);
      window.__bim_blobs = window.__bim_blobs || {};
      window.__bim_blobs[id] = {fn:fn, code:code};
      stat('docs');
      return '<div class="cc"><div class="cc-head"><span class="cc-name">📄 '+esc(fn)+'</span>'
        +'<span class="cc-lang">'+esc(lang||'texto')+'</span>'
        +'<span class="cc-btns"><button class="cc-b" onclick="BIMChat.dl(\''+id+'\')">⬇ Baixar</button>'
        +'<button class="cc-b" onclick="BIMChat.cp(\''+id+'\')">⎘ Copiar</button></span></div>'
        +'<pre class="cc-code">'+esc(code)+'</pre></div>';
    }
    function renderInline(t){
      // mídia: markdown image, links de imagem/vídeo, data-uri
      t = t.replace(/!\[[^\]]*\]\((data:image\/[^)]+|https?:\/\/[^)]+\.(?:png|jpe?g|gif|webp|svg))\)/gi, '<img class="cm" src="$1">');
      t = t.replace(/(https?:\/\/[^\s)]+\.(?:mp4|webm|mov))/gi, '<video class="cm" controls src="$1"></video>');
      t = t.replace(/(^|[\s(])((?:https?:\/\/)[^\s)]+\.(?:png|jpe?g|gif|webp|svg))/gi, '$1<img class="cm" src="$2">');
      // negrito + código inline
      t = t.replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>');
      return t.replace(/\n/g,'<br>');
    }
    function renderBody(text){
      var parts = String(text).split(/```/);
      var html = '';
      for(var i=0;i<parts.length;i++){
        if(i%2===1){
          var seg = parts[i];
          var nl = seg.indexOf('\n');
          var lang = nl>=0 ? seg.slice(0,nl).trim() : '';
          var code = nl>=0 ? seg.slice(nl+1) : seg;
          if(code.charAt(code.length-1)==='\n') code = code.slice(0,-1);
          html += fileCardHTML(lang, code);
        } else if(parts[i]){
          html += '<span>'+renderInline(esc(parts[i]))+'</span>';
        }
      }
      return html;
    }
    function addMsg(role, text, imgs){
      var el=document.createElement('div'); el.className='bim-msg '+(role==='user'?'user':'bim');
      var who = role==='user' ? 'você' : 'BIM';
      var media = '';
      if(imgs && imgs.length) media = imgs.map(function(b){return '<img class="cm" src="data:image/png;base64,'+b+'">';}).join('');
      el.innerHTML = '<div class="bim-who">'+who+'</div><div class="bim-text">'+media+(role==='user'?esc(text).replace(/\n/g,'<br>'):renderBody(text))+'</div>';
      elMsgs.appendChild(el); elMsgs.scrollTop=elMsgs.scrollHeight;
      return el.querySelector('.bim-text');
    }

    function speak(t){
      if(!elTts || !elTts.checked) return;
      try{
        var u=new SpeechSynthesisUtterance(t.replace(/```[\s\S]*?```/g,' bloco de código ').slice(0,600));
        u.lang='pt-BR';
        u.onstart=function(){speaking=true;orb(true);};
        u.onend=function(){speaking=false;orb(false);};
        speechSynthesis.cancel(); speechSynthesis.speak(u);
      }catch(e){}
    }

    async function send(){
      var text=(elIn.value||'').trim();
      if((!text && !pendingImgs.length) || !online) return;
      var imgs = pendingImgs.slice();
      var names = pendingCtx.map(function(c){var m=c.match(/\[arquivo: ([^\]]+)\]/);return m?m[1]:'arquivo';});
      var ctx = pendingCtx.join('\n');
      var full = (ctx? ctx+'\n\n':'') + text;
      var extra = (names.length? '\n\ud83d\udcce '+names.join(', '):'') + (imgs.length? '\n\ud83d\uddbc '+imgs.length+' imagem(ns)':'');
      addMsg('user', (text+extra).trim() || '(arquivo enviado)', imgs);
      var umsg = {role:'user', content:full};
      if(imgs.length) umsg.images = imgs;
      history.push(umsg); save(); stat('msgs');
      elIn.value=''; pendingImgs=[]; pendingCtx=[]; renderChips();
      try{localStorage.removeItem('bim_draft');}catch(e){}

      var model = pickModel(full, imgs.length>0);
      var out = addMsg('bim',''); out.innerHTML='<span class="typing">▋</span>';
      orb(true);
      var acc='';
      try{
        var r = await fetch(OLLAMA+'/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},
          body:JSON.stringify({model:model, messages:history, stream:true})});
        var reader = r.body.getReader(), dec=new TextDecoder(), buf='';
        while(true){
          var ch = await reader.read(); if(ch.done) break;
          buf += dec.decode(ch.value,{stream:true});
          var lines = buf.split('\n'); buf = lines.pop();
          for(var i=0;i<lines.length;i++){
            if(!lines[i].trim()) continue;
            try{ var j=JSON.parse(lines[i]); if(j.message&&j.message.content){ acc+=j.message.content; out.innerHTML=renderBody(acc)+'<span class="typing">▋</span>'; elMsgs.scrollTop=elMsgs.scrollHeight; } }catch(e){}
          }
        }
        if(!acc) acc='(sem resposta do modelo)';
        out.innerHTML = renderBody(acc);
        history.push({role:'assistant',content:acc}); save();
        speak(acc);
      }catch(e){
        out.textContent='⚠ Perdi contato com o motor local. Rode o BIM (botão Executar) e tente de novo.';
        setStatus('offline');
      }
      if(!speaking) orb(false);
      elMsgs.scrollTop=elMsgs.scrollHeight;
    }

    // ---- anexos ----
    function renderChips(){
      var bar=$(cfg.chips); if(!bar) return;
      bar.innerHTML = pendingImgs.map(function(_,i){return '<span class="chip">🖼 imagem '+(i+1)+'</span>';}).join('')
        + pendingCtx.map(function(c){var n=(c.match(/\[arquivo: ([^\]]+)\]/)||[])[1]||'arquivo'; return '<span class="chip">📎 '+esc(n)+'</span>';}).join('');
      bar.style.display = (pendingImgs.length||pendingCtx.length)?'flex':'none';
    }
    function attach(files){
      var added=0;
      [].forEach.call(files, function(f){
        if(/^image\//.test(f.type)){
          var rd=new FileReader();
          rd.onload=function(){ pendingImgs.push(rd.result.split(',')[1]); renderChips(); }; added++;
          rd.readAsDataURL(f);
        } else if(/\.(txt|md|csv|json|py|js|ts|tsx|jsx|html|css|sql|log|ya?ml|bat|sh)$/i.test(f.name) || /^text\//.test(f.type)){
          var rd2=new FileReader();
          rd2.onload=function(){ pendingCtx.push('[arquivo: '+f.name+']\n```\n'+String(rd2.result).slice(0,8000)+'\n```'); renderChips(); }; added++;
          rd2.readAsText(f);
        } else {
          pendingCtx.push('[arquivo: '+f.name+'] (bin\u00e1rio \u2014 a BIM n\u00e3o l\u00ea esse tipo direto no navegador; um agente local precisa abrir)');
          renderChips(); added++;
        }
      });
      if(added) toast('\ud83d\udcce '+added+' arquivo(s) anexado(s) \u2014 vai junto na pr\u00f3xima mensagem.');
    }

    function mic(){
      var SR=window.SpeechRecognition||window.webkitSpeechRecognition;
      if(!SR){ toast('\ud83c\udf99 Seu navegador n\u00e3o tem reconhecimento de voz. Use Chrome ou Edge.'); return; }
      if(rec){ try{rec.stop();}catch(e){} rec=null; if(elMic) elMic.classList.remove('rec'); return; }
      if(location.protocol==='file:'){ toast('\ud83c\udf99 O microfone \u00e9 bloqueado abrindo o arquivo direto (file://). Rode o site por http://localhost (ex.: python -m http.server) ou use o Open WebUI.'); }
      try{ rec=new SR(); }catch(e){ toast('\ud83c\udf99 N\u00e3o consegui iniciar: '+e.message); rec=null; return; }
      rec.lang='pt-BR'; rec.interimResults=true; rec.continuous=false; rec.maxAlternatives=1;
      var base=(elIn.value||''); var fin='';
      if(elMic) elMic.classList.add('rec');
      rec.onresult=function(ev){
        var interim='';
        for(var i=ev.resultIndex;i<ev.results.length;i++){
          if(ev.results[i].isFinal) fin+=ev.results[i][0].transcript; else interim+=ev.results[i][0].transcript;
        }
        elIn.value=(base+' '+fin+interim).trim();
        try{localStorage.setItem('bim_draft',elIn.value);}catch(_){}
      };
      rec.onerror=function(e){
        if(elMic) elMic.classList.remove('rec'); rec=null;
        var m = e.error==='not-allowed' ? 'Permiss\u00e3o de microfone negada (ou bloqueada em file://). Libere o mic no navegador.'
              : e.error==='no-speech' ? 'N\u00e3o ouvi nada \u2014 fale mais perto e clique de novo.'
              : e.error==='audio-capture' ? 'Nenhum microfone encontrado no PC.'
              : e.error==='network' ? 'Reconhecimento de voz precisa de rede e de http(s)/localhost (n\u00e3o funciona em file://).'
              : 'Erro de voz: '+e.error;
        toast('\ud83c\udf99 '+m);
      };
      rec.onend=function(){ if(elMic) elMic.classList.remove('rec'); rec=null; };
      try{ rec.start(); }catch(e){ if(elMic) elMic.classList.remove('rec'); rec=null; toast('\ud83c\udf99 '+e.message); }
    }
    function run(kind){ try{window.location.href='bim://'+(kind||'start');}catch(e){} toast('Se nada abrir: rode BIM_register.bat 1x (no Launcher).'); }
    function toast(m){ var t=document.getElementById('copy-toast'); if(!t)return; t.textContent=m; t.style.display='block'; setTimeout(function(){t.style.display='none';},2600); }

    function restore(){
      var real = history.filter(function(m){return m.role!=='system';});
      if(real.length){ elMsgs.innerHTML=''; real.forEach(function(m){ addMsg(m.role==='assistant'?'bim':'user', m.content, m.images); }); }
      var d=''; try{d=localStorage.getItem('bim_draft')||'';}catch(e){}
      if(d && elIn) elIn.value=d;
    }

    // wires
    if(elSend) elSend.addEventListener('click', send);
    if(elIn){
      elIn.addEventListener('keydown', function(e){ if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();} });
      elIn.addEventListener('input', function(e){ try{localStorage.setItem('bim_draft',e.target.value);}catch(_){} });
    }
    if(elMic) elMic.addEventListener('click', mic);
    if(elAtt){ var fi=document.createElement('input'); fi.type='file'; fi.multiple=true; fi.style.display='none';
      document.body.appendChild(fi); elAtt.addEventListener('click',function(){fi.click();});
      fi.addEventListener('change',function(){attach(fi.files); fi.value='';}); }
    var rb=$(cfg.run); if(rb) rb.addEventListener('click', function(){run('start');});
    var rc=$(cfg.recheck); if(rc) rc.addEventListener('click', check);
    var wb=$(cfg.webui); if(wb) wb.addEventListener('click', function(){window.open(WEBUI,'_blank');});
    var cl=$(cfg.clear); if(cl) cl.addEventListener('click', function(){ history=[SYS]; save(); elMsgs.innerHTML=''; addMsg('bim','Conversa limpa. Pode começar de novo.'); });

    BIMChat.dl=function(id){var b=window.__bim_blobs[id];if(!b)return;var bl=new Blob([b.code],{type:'text/plain'});var u=URL.createObjectURL(bl);var a=document.createElement('a');a.href=u;a.download=b.fn;a.click();URL.revokeObjectURL(u);};
    BIMChat.cp=function(id){var b=window.__bim_blobs[id];if(!b)return;(navigator.clipboard&&navigator.clipboard.writeText(b.code));toast('✓ Copiado!');};

    renderChips(); restore(); check();
    return {check:check, send:send};
  }

  window.BIMChat = window.BIMChat || {};
  window.BIMChat.mount = mount;
})();
