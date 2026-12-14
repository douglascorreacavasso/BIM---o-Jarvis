/* bim_vivo.js — dá VIDA à réplica do 488 feita no CIS (Claude, 16/11/2026, pedido do doug).
   A tela é a réplica do CIS (tela488/index.html); cada parte foi marcada no CIS como ÁREA com nome
   (grade_fotos, leque, cone, coluna_direita, barras, contadores). Aqui cada área recebe conteúdo VIVO, no mesmo lugar:
   - conversa SÓ POR VOZ: microfone sempre aberto, sem botão, sem texto na tela; o BIM ouve, pensa e fala;
   - a palavra-chave de cada frase (dos dois lados) se forma com partículas no cone, como no vídeo;
   - imagens criadas para cada frase (SD-Turbo) enchem a grade da esquerda, a coluna da direita e a mesa;
   - o cone é o grafo de aprendizado real (E:\NERAEL_GEP\bim.gep.sqlite); os contadores e as barras são medidas reais.
   Nada aqui é decorativo: se uma peça não está ligada, a tela diz qual. */
(function () {
  'use strict';
  var porta = parseInt(location.port, 10) || 8470;
  var PONTE = 'http://127.0.0.1:' + (porta + 1);
  var OLLAMA = 'http://localhost:11434';
  function $(s, r) { return (r || document).querySelector(s); }
  function area(nome) { return $('.el.area[aria-label="' + nome + '"]'); }
  function post(rota, obj) {
    return fetch(PONTE + rota, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(obj || {}) })
      .then(function (r) { return r.json(); }).catch(function (e) { return { ok: false, erro: String(e) }; });
  }
  function get(rota) { return fetch(PONTE + rota).then(function (r) { return r.json(); }).catch(function () { return { ok: false }; }); }

  // ------------------------------------------------------------ preparar as áreas (conteúdo vivo por cima do desenho)
  var estilo = document.createElement('style');
  estilo.textContent = '.vivo{position:absolute;inset:0;overflow:hidden;pointer-events:none}' +
    '.vivo.grade{display:grid;grid-template-columns:repeat(4,1fr);grid-auto-rows:1fr;gap:1.2%;padding:0.6%;background:#05060c}' +
    '.vivo.grade img,.vivo.coluna img{width:100%;height:100%;object-fit:cover;opacity:0;transition:opacity .6s}' +
    '.vivo img.on{opacity:1}.vivo.coluna{display:grid;grid-template-rows:repeat(5,1fr);gap:2%;background:#05060c}' +
    '.vivo canvas{width:100%;height:100%;display:block}' +
    '.vivo.barras{font:0.62cqw Consolas,monospace;color:#e9d9c9;padding:3%;display:flex;flex-direction:column;gap:6%;background:rgba(6,6,12,.88)}' +
    '.vivo.barras b{color:#ff7aa8;font-weight:400}.vivo.barras i{display:block;height:.35cqw;background:#ff7aa8;margin-top:2%}' +
    '.bim-estado{position:fixed;left:50%;top:1.2vh;transform:translateX(-50%);font:13px Consolas,monospace;color:#9fb0e0;' +
    'background:rgba(4,6,26,.75);padding:4px 12px;border-radius:12px;z-index:50;pointer-events:none}' +
    '.mesa-bim{position:fixed;left:0;right:0;bottom:0;height:34vh;perspective:1000px;z-index:40;pointer-events:none}' +
    '.mesa-bim .tampo{position:absolute;inset:0 4vw 0 4vw;transform:rotateX(38deg);transform-origin:50% 100%;' +
    'background:#0a2bd8 linear-gradient(rgba(255,255,255,.08) 1px,transparent 1px) 0 0/28px 28px,linear-gradient(90deg,rgba(255,255,255,.08) 1px,transparent 1px) 0 0/28px 28px;' +
    'box-shadow:0 0 80px rgba(40,80,255,.7) inset;display:flex;gap:2vw;align-items:center;justify-content:center;padding:2vh 3vw}' +
    '.mesa-bim .cartao{background:#e9eef7;color:#0b0b14;width:14vw;padding:.8vh .8vw;font:1.1vw Georgia,serif;box-shadow:0 10px 24px rgba(0,0,0,.5);transition:transform .5s,opacity .5s}' +
    '.mesa-bim .cartao b{display:block;font:700 1.5vw Georgia,serif;letter-spacing:.02em}.mesa-bim .cartao img{width:100%;display:block;margin:.6vh 0}' +
    '.mesa-bim .foto{width:16vw;height:20vh;object-fit:cover;box-shadow:0 10px 24px rgba(0,0,0,.5)}';
  estilo.textContent += '.mesa-bim .cartao{max-height:27vh;overflow:hidden}.mesa-bim .cartao b{font-size:1.15vw;overflow-wrap:anywhere;line-height:1.1}' +
    '.mesa-bim .cartao img{max-height:13vh;object-fit:cover}.mesa-bim .cartao span{display:block;font-size:.95vw;line-height:1.2}' +
    '#btn-ajuda,#ajuda{display:none !important}' +
    '.vivo.barras{gap:3%;overflow:hidden}.vivo.barras div{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}';
  document.head.appendChild(estilo);
  function camada(el, classe) { if (!el) return null; var d = document.createElement('div'); d.className = 'vivo ' + classe; el.appendChild(d); el.style.overflow = 'hidden'; return d; }
  var grade = camada(area('grade_fotos'), 'grade'), coluna = camada(area('coluna_direita'), 'coluna'),
      cone = camada(area('cone'), 'cone'), barras = camada(area('barras'), 'barras');
  var estadoEl = document.createElement('div'); estadoEl.className = 'bim-estado'; document.body.appendChild(estadoEl);
  var mesa = document.createElement('div'); mesa.className = 'mesa-bim'; mesa.innerHTML = '<div class="tampo"></div>'; document.body.appendChild(mesa);
  var tampo = $('.tampo', mesa);
  // 26/11 (decisão do doug): o modo fica SEMPRE visível no letreiro de cima (normal = gemma4; profundo = 27B)
  var modoAtual = { modo: 'normal', rotulo: 'modo normal (gemma4) · diga "modo profundo" para pensar fundo' };
  function guardarModo(m) { if (m && m.modo) { modoAtual = m; estado(estadoEl.dataset.t || 'ouvindo…'); } }
  function estado(t) {
    estadoEl.dataset.t = t;
    estadoEl.textContent = t + '   |   ' + modoAtual.rotulo;
    estadoEl.style.color = modoAtual.modo === 'profundo' ? '#ffb347' : '#9fb0e0';
    estadoEl.style.boxShadow = modoAtual.modo === 'profundo' ? '0 0 14px rgba(255,160,40,.7)' : 'none';
  }

  // ------------------------------------------------------------ imagens: grade (12), coluna (5), mesa
  var slotsG = [], slotsC = [];
  for (var i = 0; i < 12 && grade; i++) { var im = new Image(); grade.appendChild(im); slotsG.push(im); }
  for (var j = 0; j < 5 && coluna; j++) { var im2 = new Image(); coluna.appendChild(im2); slotsC.push(im2); }
  var proxG = 0, proxC = 0;
  function porImagem(b64, ondeColuna) {
    var src = 'data:image/jpeg;base64,' + b64, alvo = ondeColuna ? slotsC[proxC++ % slotsC.length] : slotsG[proxG++ % slotsG.length];
    if (!alvo) return; alvo.classList.remove('on'); setTimeout(function () { alvo.src = src; alvo.classList.add('on'); }, 120);
  }
  function porNaMesa(cartao, b64) {
    var d = document.createElement('div'); d.className = 'cartao';
    d.innerHTML = '<b></b>' + (b64 ? '<img>' : '') + '<span></span>';
    d.querySelector('b').textContent = (cartao && cartao.titulo || '').toUpperCase();
    d.querySelector('span').textContent = cartao && cartao.texto || '';
    if (b64) d.querySelector('img').src = 'data:image/jpeg;base64,' + b64;
    tampo.appendChild(d); while (tampo.children.length > 4) tampo.removeChild(tampo.firstChild);
  }

  // ------------------------------------------------------------ cone de partículas: grafo real + palavra gigante
  var cv = document.createElement('canvas'); if (cone) cone.appendChild(cv);
  var cx = cv.getContext('2d'), W = 0, H = 0, P = [], alvoPalavra = null, ultimoT = 0, nos = [];
  function medir() {
    var dpr = Math.min(2, window.devicePixelRatio || 1), w = Math.max(10, cv.offsetWidth), h = Math.max(10, cv.offsetHeight);   // tamanho de layout (sem a animação de entrada)
    if (Math.abs(w - W) < 1 && Math.abs(h - H) < 1) return;
    var ant = [W, H]; W = w; H = h; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    if (P.length && ant[0] > 10) P.forEach(function (p) { p.x *= W / ant[0]; p.y *= H / ant[1]; p.tx *= W / ant[0]; p.ty *= H / ant[1]; });
  }
  window.addEventListener('resize', medir);
  if (window.ResizeObserver) new ResizeObserver(medir).observe(cv);   // a área entra animada: mede de novo quando o tamanho muda
  var N = 4200;
  function posCone(k) { var a = (k / N - 0.5) * 1.6, raio = (0.25 + 0.75 * ((k * 7919) % 1000) / 1000) * W * 0.95;
    return [W * 0.02 + Math.cos(a) * raio, H * 0.5 + Math.sin(a) * raio * 0.55]; }
  medir();
  for (var k = 0; k < N; k++) { var p0 = posCone(k); P.push({ x: p0[0], y: p0[1], tx: p0[0], ty: p0[1] }); }
  function palavraEmPontos(txt) {
    var c = document.createElement('canvas'), w = 900, h = 220; c.width = w; c.height = h; var g = c.getContext('2d');
    g.fillStyle = '#fff'; g.font = '900 170px Arial Black, Impact, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle';
    var tam = 170; while (g.measureText(txt).width > w * 0.96 && tam > 40) { tam -= 10; g.font = '900 ' + tam + 'px Arial Black, Impact, sans-serif'; }
    g.fillText(txt, w / 2, h / 2); var d = g.getImageData(0, 0, w, h).data, pts = [];
    for (var y = 0; y < h; y += 3) for (var x = 0; x < w; x += 3) if (d[(y * w + x) * 4 + 3] > 128) pts.push([x / w, y / h]);
    return pts;
  }
  function formarPalavra(txt) {
    if (!txt) return; var pts = palavraEmPontos(txt); if (!pts.length) return;
    alvoPalavra = Date.now();
    for (var k = 0; k < N; k++) { var q = pts[Math.floor(k * pts.length / N)]; var ez = AJ.tamanho_da_palavra || 1; P[k].tx = W * (0.5 + (0.92 * q[0] - 0.46) * ez) + (Math.random() - 0.5) * 2; P[k].ty = H * (0.5 + (0.6 * q[1] - 0.3) * ez) + (Math.random() - 0.5) * 2; }
    setTimeout(function () { if (Date.now() - alvoPalavra >= 2400) desfazer(); }, 2500);
  }
  function desfazer() { for (var k = 0; k < N; k++) { var p0 = posCone(k); P[k].tx = p0[0]; P[k].ty = p0[1]; } }
  // ---- ajustes que o doug pediu por voz (bat\bim_tela.py): CSS conferido + parâmetros do desenho
  var AJ = {}, estiloAj = document.createElement('style'); estiloAj.id = 'bim-ajustes'; document.head.appendChild(estiloAj);
  function aplicarTela(t) { if (!t || !t.ok) return; estiloAj.textContent = t.css || ''; AJ = t.parametros || {};
    if (logEl) logEl.style.display = AJ.mostrar_registro_dos_agentes === false ? 'none' : ''; }
  function carregarTela() { get('/api/tela/ajustes').then(aplicarTela); }
  function quadro(t) {
    if (t - ultimoT > 33) {               // 30 quadros por segundo no máximo
      var f = 1 - Math.exp(-Math.min(1, (t - ultimoT) / 1000) * 7);   // aproxima pelo TEMPO (igual em qualquer taxa de quadros)
      ultimoT = t; cx.clearRect(0, 0, W, H);
      var emPalavra = alvoPalavra && Date.now() - alvoPalavra < 2600;
      if (!emPalavra) {                        // cone de ligações (some enquanto a palavra está formada, como no vídeo)
        cx.strokeStyle = 'rgba(214,170,140,0.07)'; cx.beginPath();
        for (var k = 0; k < N; k += 9) { cx.moveTo(W * 0.02, H * 0.5); cx.lineTo(P[k].x, P[k].y); } cx.stroke();
      }
      cx.fillStyle = emPalavra ? (AJ.cor_da_palavra || 'rgba(246,226,206,0.95)') : (AJ.cor_das_particulas || 'rgba(236,206,182,0.8)');
      var tam = (emPalavra ? Math.max(2, W / 330) : 1.6) * (AJ.tamanho_das_particulas || 1);
      for (var k2 = 0; k2 < N; k2++) { var p = P[k2]; p.x += (p.tx - p.x) * f; p.y += (p.ty - p.y) * f; cx.fillRect(p.x, p.y, tam, tam); }
      if (!emPalavra && AJ.mostrar_circulo_de_agentes !== false) desenharConselho(t);
      nos.forEach(function (n) { if (n.luz > 0.02) { cx.fillStyle = 'rgba(255,255,255,' + n.luz + ')'; cx.fillRect(n.x - 5, n.y - 5, 10, 10); cx.font = '11px Consolas'; cx.fillText(n.t, n.x + 8, n.y + 4); n.luz *= 0.985; } });
    }
    requestAnimationFrame(quadro);
  }
  var cons = { agentes: [], ult: null, ultT: 0, ultimoAviso: 0 };
  // ------------------------------------------------------------ conselho de agentes (vídeo 480): círculo em volta do núcleo
  // Cada agente é um ponto no círculo; quem acabou de falar acende; um fio de partículas corre do anterior para ele
  // (o circuito circular). O registro das últimas falas aparece pequeno embaixo das barras, como o log do vídeo.
  function posAgente(i, n) { var a = -Math.PI / 2 + i * 2 * Math.PI / n, r = Math.min(W * 0.16, H * 0.36) * (AJ.tamanho_do_circulo_de_agentes || 1);
    return [W * 0.78 + Math.cos(a) * r, H * 0.5 + Math.sin(a) * r]; }
  function desenharConselho(t) {
    var n = cons.agentes.length; if (!n) return;
    var c0 = [W * 0.78, H * 0.5], idx = {}; cons.agentes.forEach(function (a, i) { idx[a.id] = i; });
    cx.strokeStyle = 'rgba(200,190,230,0.12)'; cx.lineWidth = 1; cx.beginPath();
    for (var i = 0; i < n; i++) { var p = posAgente(i, n), q = posAgente((i + 1) % n, n); cx.moveTo(p[0], p[1]); cx.lineTo(q[0], q[1]); cx.moveTo(c0[0], c0[1]); cx.lineTo(p[0], p[1]); }
    cx.stroke();
    var idade = (Date.now() - cons.ultT) / 1000, ativo = cons.ult && idx[cons.ult.agente] != null ? idx[cons.ult.agente] : -1;
    if (ativo >= 0 && cons.ult.responde_a != null && idx[cons.ult.responde_a] != null && idade < 4) {   // fio do anterior para quem falou
      var a0 = posAgente(idx[cons.ult.responde_a], n), a1 = posAgente(ativo, n);
      cx.fillStyle = 'rgba(235,225,250,' + (0.7 * (1 - idade / 4)) + ')';
      for (var s = 0; s < 18; s++) { var u = ((t / 900) + s / 18) % 1; cx.fillRect(a0[0] + (a1[0] - a0[0]) * u - 1.5, a0[1] + (a1[1] - a0[1]) * u - 1.5, 3, 3); }
    }
    cx.font = Math.max(9, W / 95) + 'px Consolas,monospace'; cx.textAlign = 'center';
    cons.agentes.forEach(function (a, i) {
      var p = posAgente(i, n), luz = i === ativo ? Math.max(0.25, 1 - idade / 6) : 0.18, r = Math.max(5, W / 70) * (i === ativo ? 1 + 0.15 * Math.sin(t / 200) : 1);
      cx.globalAlpha = 0.25 + 0.75 * luz; cx.fillStyle = a.cor; cx.beginPath(); cx.arc(p[0], p[1], r, 0, 7); cx.fill();
      cx.globalAlpha = 0.55 + 0.45 * luz; cx.fillText(a.nome, p[0], p[1] + r + Math.max(10, W / 80));
    });
    cx.globalAlpha = 1; cx.textAlign = 'left';
  }
  var logEl = null;
  if (cone) { logEl = document.createElement('div'); logEl.className = 'conselho-log'; cone.parentNode.appendChild(logEl); }
  estilo.textContent += '.conselho-log{position:absolute;left:1.5%;width:46%;bottom:2%;max-height:17%;overflow:hidden;pointer-events:none;border-radius:6px;' +
    'font:0.55cqw Consolas,monospace;color:#cfc8e0;background:rgba(6,6,12,.82);padding:2% 3%;line-height:1.35}' +
    '.conselho-log p{margin:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}.conselho-log b{font-weight:400}';
  function atualizarConselho() {
    get('/api/conselho/estado').then(function (s) {
      if (!s || !s.ok) return;
      cons.agentes = s.agentes || [];
      var evs = s.eventos || [], u = evs[evs.length - 1];
      if (u && (!cons.ult || u.quando !== cons.ult.quando || u.agente !== cons.ult.agente)) {
        cons.ult = u; cons.ultT = Date.now();
        medida('conselho', u.nome + ' ' + u.segundos + ' s · volta ' + s.volta, 100 - 100 * Math.min(1, (u.segundos || 0) / 10));
      }
      if (logEl) {
        logEl.innerHTML = '';
        evs.slice(-5).forEach(function (e) { var p = document.createElement('p'), b = document.createElement('b');
          b.style.color = e.cor; b.textContent = '[' + e.nome + '] '; p.appendChild(b); p.appendChild(document.createTextNode(e.texto)); logEl.appendChild(p); });
      }
      if (s.avisos && s.avisos.length && !falando && (Date.now() - cons.ultimoAviso > 180000 || s.avisos.some(function (a) { return a.plano; }))) {   // plano pedido pelo doug não espera   // proatividade: no máximo 1 aviso a cada 3 min
        cons.ultimoAviso = Date.now();
        post('/api/conselho/avisos', {}).then(function (a) {
          if (a.ok && a.avisos.length && !falando) falarTudo({ ok: true, falas: [{ fala: a.avisos[a.avisos.length - 1].texto, tom: 'curioso', palavra: 'IDEIA', imagens: [] }] });
        });
      }
    });
  }
  setInterval(atualizarConselho, 2000);
  // 26/11: lembretes da agenda: quando a hora chega o BIM fala sozinho, uma vez só (a ponte marca como avisado ao entregar)
  function conferirAgenda() {
    if (falando) return;                                   // espera ele terminar de falar; o lembrete continua pendente
    post('/api/agenda/vencidos', {}).then(function (a) {
      if (!a || !a.ok || !a.vencidos || !a.vencidos.length) return;
      falarTudo({ ok: true, falas: a.vencidos.slice(0, 3).map(function (v) { return { fala: 'Lembrete: ' + v.texto + '.', tom: 'curioso', palavra: 'LEMBRETE', imagens: [] }; }) });
    }).catch(function () {});
  }
  setInterval(conferirAgenda, 15000);
  requestAnimationFrame(quadro);
  function acenderNos(ids) {           // nós reais do episódio (texto do grafo), espalhados no cone
    get('/api/gep/stats').then(atualizarContadores);
    post('/api/gep/grafo', { limite: 40, incluir: ids || [] }).then(function (g) {
      if (!g.ok) return; var mapa = {}; (g.nos || []).forEach(function (n) { mapa[n.id] = n; });
      nos = (ids || []).filter(function (id) { return mapa[id]; }).slice(0, 8).map(function (id, i) {
        return { t: String(mapa[id].texto).slice(0, 22), x: W * (0.3 + 0.6 * ((i * 37) % 10) / 10), y: H * (0.15 + 0.7 * ((i * 53) % 10) / 10), luz: 1 }; });
    });
  }

  // ------------------------------------------------------------ contadores e barras (medidas reais)
  var contEls = Array.prototype.slice.call(document.querySelectorAll('.texto-sel, .el.texto')).filter(function (e) { return /^\s*\d+\s*$/.test(e.textContent); });
  var falasDitas = 0, imagensFeitas = 0;
  function atualizarContadores(s) {
    if (!s || !s.ok) return; var v = [s.nos, s.arestas, imagensFeitas, s.episodios];
    contEls.forEach(function (e, i) { if (v[i] !== undefined) e.textContent = v[i]; });
  }
  function barrasMostrar(m) {
    if (!barras) return; var linhas = [];
    Object.keys(m).forEach(function (k) { var v = m[k]; linhas.push('<div>' + k + ' <b>' + v.txt + '</b><i style="width:' + Math.min(100, v.pct) + '%"></i></div>'); });
    barras.innerHTML = linhas.join('');
  }
  var medidas = {};
  function medida(nome, txt, pct) { medidas[nome] = { txt: txt, pct: pct }; barrasMostrar(medidas); }

  // ------------------------------------------------------------ falar (voz do BIM, com o tempo de cada palavra)
  var ctxAudio = null, falando = false, filaFalas = [], historico = [];
  function tocar(wavB64) {
    return new Promise(function (ok) {
      var a = new Audio('data:audio/wav;base64,' + wavB64); a.onended = function () { ok(); }; a.onerror = function () { ok(); };
      tocar.atual = a; a.play().catch(function () { ok(); });
    });
  }
  async function falarTudo(r) {
    falando = true;
    var falas = r.falas || [], vozes = [], imgs = [];
    function pedirVoz(i) { if (!vozes[i] && falas[i]) { var t0 = performance.now(); vozes[i] = post('/api/conversa/falar', { texto: falas[i].fala, tom: falas[i].tom })
      .then(function (v) { if (v.ok) medida('voz', (v.segundos || 0) + ' s para ' + (v.duracao || 0) + ' s de fala', 100 * (v.duracao || 1) / Math.max(0.1, v.segundos || 1) / 4); return v; }); } return vozes[i]; }
    function pedirImg(i) { if (!imgs[i] && falas[i] && falas[i].imagens && falas[i].imagens.length) {
      imgs[i] = Promise.all(falas[i].imagens.slice(0, 2).map(function (pr) { return post('/api/conversa/imagem', { prompt: pr, n: 1 }); }))
        .then(function (rs) { var b = []; rs.forEach(function (x) { if (x.ok) { b = b.concat(x.imagens_b64); medida('imagem', x.segundos + ' s', 100 - 100 * Math.min(1, x.segundos / 3)); } }); return b; }); }
      return imgs[i] || Promise.resolve([]); }
    pedirVoz(0); pedirImg(0);
    for (var i = 0; i < falas.length && falando; i++) {
      pedirVoz(i + 1); pedirImg(i + 1);
      var f = falas[i], v = await pedirVoz(i), bs = await pedirImg(i);
      bs.forEach(function (b, k) { porImagem(b, k % 2 === 1); imagensFeitas++; });
      porNaMesa(f.cartao, bs[0]);
      formarPalavra(f.palavra);
      falasDitas++;
      historico.push({ quem: 'bim', fala: f.fala });
      if (v && v.ok) await tocar(v.wav_b64); else { estado('a voz do BIM não respondeu: ' + ((v && v.erro) || '')); await new Promise(function (s) { setTimeout(s, 1500); }); }
    }
    falando = false; desfazer(); estado('ouvindo…');
  }

  // ------------------------------------------------------------ ouvir: microfone sempre aberto, sem botão
  var LIMIAR = 0.018, SILENCIO_MS = 900, MAX_S = 25;
  function wav16k(amostras, taxa) {
    var f = taxa / 16000, n = Math.floor(amostras.length / f), b = new ArrayBuffer(44 + n * 2), d = new DataView(b);
    function s(o, t) { for (var i = 0; i < t.length; i++) d.setUint8(o + i, t.charCodeAt(i)); }
    s(0, 'RIFF'); d.setUint32(4, 36 + n * 2, true); s(8, 'WAVE'); s(12, 'fmt '); d.setUint32(16, 16, true); d.setUint16(20, 1, true);
    d.setUint16(22, 1, true); d.setUint32(24, 16000, true); d.setUint32(28, 32000, true); d.setUint16(32, 2, true); d.setUint16(34, 16, true);
    s(36, 'data'); d.setUint32(40, n * 2, true);
    for (var i = 0; i < n; i++) { var v = Math.max(-1, Math.min(1, amostras[Math.floor(i * f)])); d.setInt16(44 + i * 2, v * 32767, true); }
    var u = new Uint8Array(b), bin = ''; for (var k = 0; k < u.length; k += 0x8000) bin += String.fromCharCode.apply(null, u.subarray(k, k + 0x8000));
    return btoa(bin);
  }
  async function ligarOuvido() {
    var st;
    try { st = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true } }); }
    catch (e) { estado('sem microfone: ' + e.message); return; }
    ctxAudio = new (window.AudioContext || window.webkitAudioContext)();
    var fonte = ctxAudio.createMediaStreamSource(st), proc = ctxAudio.createScriptProcessor(2048, 1, 1);
    fonte.connect(proc); proc.connect(ctxAudio.destination);
    var gravando = false, buf = [], ultimoSom = 0, inicio = 0, pre = [];
    proc.onaudioprocess = function (ev) {
      var x = ev.inputBuffer.getChannelData(0), soma = 0; for (var i = 0; i < x.length; i++) soma += x[i] * x[i];
      var rms = Math.sqrt(soma / x.length), agora = performance.now(), copia = new Float32Array(x);
      if (falando && rms > LIMIAR * 4 && tocar.atual) { tocar.atual.pause(); falando = false; }   // o doug interrompeu
      if (falando) return;
      if (!gravando) { pre.push(copia); if (pre.length > 6) pre.shift(); }
      if (rms > LIMIAR) { ultimoSom = agora; if (!gravando) { gravando = true; inicio = agora; buf = pre.slice(); estado('ouvindo você…'); } }
      if (gravando) {
        buf.push(copia);
        if (agora - ultimoSom > SILENCIO_MS || agora - inicio > MAX_S * 1000) {
          gravando = false; var tot = 0; buf.forEach(function (b) { tot += b.length; });
          if ((agora - inicio) < 450) { estado('ouvindo…'); return; }        // estalo curto: ignora
          var tudo = new Float32Array(tot), o = 0; buf.forEach(function (b) { tudo.set(b, o); o += b.length; });
          enviar(wav16k(tudo, ctxAudio.sampleRate));
        }
      }
    };
    estado('ouvindo…');
  }
  var ocupado = false;
  async function enviar(wavB64) {
    if (ocupado) return; ocupado = true; estado(modoAtual.modo === 'profundo' ? 'pensando fundo (27B, pode levar ~2 min)…' : 'pensando…'); var t0 = performance.now();
    var r = await post('/api/conversa/ouvir', { wav_b64: wavB64, historico: historico.slice(-12) });
    ocupado = false;
    guardarModo(r.modo);
    if (r.vazio) { estado('ouvindo…'); return; }
    if (!r.ok) { estado('⚠ ' + (r.erro || 'não consegui responder')); return; }
    if (r.ouvido) medida('ouvir', r.ouvido.segundos + ' s para ' + r.ouvido.duracao_audio + ' s de fala', 100 * Math.min(1, 1 / Math.max(0.2, r.ouvido.segundos)));
    if (r.medidas) medida('pensar', r.medidas.modelo + ' · ' + r.medidas.segundos + ' s · ' + (r.medidas.tokens_por_s || '?') + ' tokens/s', Math.min(100, r.medidas.tokens_por_s || 0));
    medida('habilidade', r.habilidade ? r.habilidade.nome + ' (' + r.habilidade.por + ')' : 'conversa', r.habilidade ? 100 : 20);   // especialista escolhido (18/11)
    if (r.tela) aplicarTela(r.tela);                                    // o BIM acabou de ajustar a própria tela
    historico.push({ quem: 'doug', fala: r.texto_interno || '' });   // contexto interno; não aparece na tela
    formarPalavra(r.palavra_do_usuario);
    acenderNos(r.nos);
    setTimeout(function () { falarTudo(r); }, 900);
  }

  // ------------------------------------------------------------ partida: confere as peças e liga o ouvido
  async function conferir() {
    var s = await get('/api/conversa/saude');
    guardarModo(s.modo);
    var falta = [];
    if (!s.ok) falta.push('ponte');
    else { if (!(s.voz && s.voz.ok)) falta.push('voz/ouvido'); if (!(s.imagem && s.imagem.ok)) falta.push('imagens'); if (!s.modelo) falta.push('modelo do Ollama'); }
    if (s.placa) medida('placa', s.placa.length ? s.placa.map(function (m) { return m.nome + ' ' + m.gb + ' GB'; }).join(' + ') : 'livre', 50);
    get('/api/gep/stats').then(atualizarContadores);
    if (falta.length) { estado('ligando: ' + falta.join(', ') + '…'); setTimeout(conferir, 4000); return; }
    estado('ouvindo…'); ligarOuvido();
  }
  window.BIMVivo = { formarPalavra: formarPalavra, porImagem: porImagem, porNaMesa: porNaMesa, medida: medida, acenderNos: acenderNos, atualizarConselho: atualizarConselho, aplicarTela: aplicarTela, carregarTela: carregarTela, cons: cons, _P: P };  // testes
  conferir(); carregarTela();
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && tocar.atual) { tocar.atual.pause(); falando = false; estado('ouvindo…'); } });
})();
