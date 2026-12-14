/* BIM v2 Console — shared client script (multi-page static build).
   No framework, no build step. Works on file:// and any static server.   */
(function () {
  'use strict';

  /* ── Mobile sidebar toggle ─────────────────────────────────────────── */
  function initSidebar() {
    var burger = document.getElementById('burger');
    var sidebar = document.querySelector('.sidebar');
    var scrim = document.getElementById('scrim');
    if (!burger || !sidebar) return;
    function open() { sidebar.classList.add('open'); if (scrim) scrim.classList.add('show'); }
    function close() { sidebar.classList.remove('open'); if (scrim) scrim.classList.remove('show'); }
    burger.addEventListener('click', function () {
      sidebar.classList.contains('open') ? close() : open();
    });
    if (scrim) scrim.addEventListener('click', close);
    sidebar.addEventListener('click', function (e) {
      if (e.target.closest('a')) close();
    });
  }

  /* ── Hero marquee (home) ───────────────────────────────────────────── */
  function initMarquee() {
    var m = document.getElementById('marquee');
    if (!m || !window.MARQUEE) return;
    var items = window.MARQUEE.concat(window.MARQUEE);
    var frag = document.createDocumentFragment();
    items.forEach(function (t) {
      var s = document.createElement('span');
      s.textContent = t;
      frag.appendChild(s);
    });
    m.appendChild(frag);
  }

  /* ── Metric fill bars (animate from 0) ─────────────────────────────── */
  function initFills() {
    document.querySelectorAll('.mt-fill[data-fill]').forEach(function (el) {
      var pct = Math.max(0, Math.min(100, parseFloat(el.getAttribute('data-fill')) || 0));
      requestAnimationFrame(function () {
        setTimeout(function () { el.style.width = pct + '%'; }, 60);
      });
    });
  }

  /* ── Live sparklines (same synthetic generator as the original app) ──── */
  function seedValues(seed, count) {
    var v = [];
    for (var i = 0; i < count; i++) v.push(50 + Math.sin((i + seed) * 0.6) * 20);
    return v;
  }
  function pointsFor(values) {
    var max = Math.max.apply(null, values.concat([100]));
    var min = Math.min.apply(null, values.concat([0]));
    var range = (max - min) || 1;
    var stepX = 100 / (values.length - 1);
    return values.map(function (val, i) {
      return (i * stepX).toFixed(2) + ',' + (100 - ((val - min) / range) * 100).toFixed(2);
    }).join(' ');
  }
  function initSparklines() {
    var charts = [].slice.call(document.querySelectorAll('svg.spark'));
    if (!charts.length) return;
    var states = charts.map(function (svg) {
      var seed = parseFloat(svg.getAttribute('data-seed')) || 1;
      var values = seedValues(seed, 24);
      var poly = svg.querySelector('polyline');
      var area = svg.querySelector('polygon');
      var pct = null;
      var card = svg.closest('.chart-card');
      if (card) pct = card.querySelector('.chart-pct');
      function paint() {
        var pts = pointsFor(values);
        poly.setAttribute('points', pts);
        area.setAttribute('points', '0,100 ' + pts + ' 100,100');
        if (pct) pct.textContent = Math.round(values[values.length - 1]) + '%';
      }
      paint();
      return { seed: seed, values: values, paint: paint };
    });
    setInterval(function () {
      var now = Date.now();
      states.forEach(function (st) {
        var last = st.values[st.values.length - 1];
        var target = 40 + Math.sin(now / 1500 + st.seed) * 30 + (Math.random() - 0.5) * 8;
        st.values = st.values.slice(1);
        st.values.push(Math.max(0, Math.min(100, Math.round((last * 0.7 + target * 0.3) * 10) / 10)));
        st.paint();
      });
    }, 1800);
  }

  /* ── Agent sample-prompt tabs ──────────────────────────────────────── */
  function initSamples() {
    var box = document.querySelector('.samples[data-samples]');
    if (!box) return;
    var samples = [];
    try { samples = JSON.parse(box.getAttribute('data-samples')); } catch (e) { return; }
    var tabs = [].slice.call(box.querySelectorAll('.stab'));
    var out = box.querySelector('.sample-box');
    var counter = box.querySelector('.pg-count');
    function show(i) {
      tabs.forEach(function (t, k) { t.classList.toggle('active', k === i); });
      if (out) out.textContent = samples[i] ? samples[i].prompt : '';
      if (counter) counter.textContent = (i + 1) + ' / ' + samples.length;
    }
    tabs.forEach(function (t, i) { t.addEventListener('click', function () { show(i); }); });
    show(0);
  }

  /* ── Clipboard + download helpers ──────────────────────────────────── */
  function showToast(msg) {
    var t = document.getElementById('copy-toast');
    if (!t) return;
    if (msg) t.textContent = msg;
    t.style.display = 'block';
    clearTimeout(showToast._t);
    showToast._t = setTimeout(function () { t.style.display = 'none'; }, 1800);
  }
  function copyText(text) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(function () { showToast('✓ Copiado!'); },
        function () { fallbackCopy(text); });
    } else { fallbackCopy(text); }
  }
  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); showToast('✓ Copiado!'); } catch (e) {}
    document.body.removeChild(ta);
  }
  function downloadText(filename, text) {
    var blob = new Blob([text], { type: 'text/plain;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url; a.download = filename;
    document.body.appendChild(a); a.click();
    document.body.removeChild(a); URL.revokeObjectURL(url);
  }

  /* ── Launcher: script viewer modal (reads window.scripts) ──────────── */
  var activeScript = null;
  function findScript(id) {
    return (window.scripts || []).filter(function (s) { return s.id === id; })[0];
  }
  window.viewScript = function (id) {
    var s = findScript(id); if (!s) return;
    activeScript = s;
    var title = document.getElementById('modal-title');
    var code = document.getElementById('modal-code');
    if (title) title.textContent = s.file;
    if (code) code.textContent = s.content;
    var modal = document.getElementById('modal');
    if (modal) modal.classList.add('open');
  };
  window.closeModal = function (e) {
    var modal = document.getElementById('modal');
    if (!modal) return;
    if (!e || e.target === modal) modal.classList.remove('open');
  };
  window.downloadScript = function () { if (activeScript) downloadText(activeScript.file, activeScript.content); };
  window.downloadScript2 = function (id) { var s = findScript(id); if (s) downloadText(s.file, s.content); };
  window.copyScript = function () { if (activeScript) copyText(activeScript.content); };
  window.copyScript2 = function (id) { var s = findScript(id); if (s) copyText(s.content); };

  /* ── Agent detail: copy system prompt ──────────────────────────────── */
  window.copyPrompt = function (btn) {
    var panel = btn.closest('.panel');
    var pre = panel ? panel.querySelector('.sys-prompt') : null;
    if (pre) copyText(pre.textContent.trim());
  };

  document.addEventListener('DOMContentLoaded', function () {
    initSidebar();
    initMarquee();
    initFills();
    initSparklines();
    initSamples();
  });
})();

/* ── Cross-page navigation shims (replace the original SPA router) ─────
   The original single-file used nav('x') / openAgentDetail('id') for in-page
   switching. Here each page is a real file, so these just navigate.        */
(function () {
  'use strict';
  var ROUTES = {
    console: 'index.html', agents: 'agents.html', launcher: 'launcher.html',
    telemetry: 'telemetry.html', gpu: 'gpu.html', pipeline: 'pipeline.html',
    'agent-python': 'agent-python.html', 'agent-js': 'agent-js.html',
    'agent-excel': 'agent-excel.html', 'agent-word': 'agent-word.html',
    'agent-games': 'agent-games.html', 'agent-video': 'agent-video.html',
    'agent-photo': 'agent-photo.html'
  };
  var AGENTS = {
    orion: 'agent-orion.html', echo: 'agent-echo.html',
    python: 'agent-python.html', js: 'agent-js.html', excel: 'agent-excel.html',
    word: 'agent-word.html', games: 'agent-games.html', video: 'agent-video.html',
    photo: 'agent-photo.html'
  };
  window.nav = function (name) { window.location.href = ROUTES[name] || (name + '.html'); };
  window.openAgentDetail = function (id) { window.location.href = AGENTS[id] || ('agent-' + id + '.html'); };

  /* Agents roster filter — show/hide grouped sections */
  window.filterAgents = function (f, btn) {
    document.querySelectorAll('.ftab').forEach(function (b) { b.classList.remove('active'); });
    if (btn) btn.classList.add('active');
    document.querySelectorAll('[data-group]').forEach(function (sec) {
      var g = sec.getAttribute('data-group');
      var show = f === 'all' || f === g;
      sec.style.display = show ? '' : 'none';
    });
  };
})();
