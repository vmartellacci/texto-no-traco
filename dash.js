/* v1.12 · abertura pelos dashboards de acompanhamento.
   Primeira tela do app: VivioMed e Rabisco com dados reais do Worker
   (feed + insights por conta), cache curto no aparelho e último dado
   com aviso se a rede falhar. Criar continua a um toque. */
(function () {
  'use strict';
  var CACHE = 'tnt.dash.v1', TTL = 10 * 60 * 1000;
  var CONTAS = [
    { id: 'viviomed', nome: 'VivioMed', handle: '@vivio.med', meta: 100, metaTxt: 'meta 100 até 31/12',
      fila: 'Na fila: decisão da peça de segunda (Labs ou BMJ) · vigia Anvisa qua 16/12 09:30 · sexta, Top Medicine Trends' },
    { id: 'vicmartellacci', nome: 'Rabisco', handle: '@vicmartellacci', meta: 0, metaTxt: 'poesia visual',
      fila: 'Esperando você: legenda das gotas (A ou B) · reel da flor pra publicar com Experience' }
  ];
  var $ = function (s) { return document.querySelector(s); };
  var fmt = function (n) { return n == null ? '—' : Number(n).toLocaleString('pt-BR'); };
  var esc = function (s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); };

  function cacheGet() { try { return JSON.parse(localStorage.getItem(CACHE) || 'null'); } catch (e) { return null; } }
  function cacheSet(d) { try { localStorage.setItem(CACHE, JSON.stringify(d)); } catch (e) {} }

  function card(c, d, stale) {
    var p = (d && d.profile) || {}, media = (d && d.media) || [], t7 = (d && d.total7) || {};
    var seg = p.followers_count;
    var bar = '';
    if (c.meta && seg != null) {
      var pct = Math.min(100, Math.round(seg / c.meta * 100));
      bar = '<div class="dashbar"><i style="width:' + pct + '%"></i></div><small class="dashmeta">' + seg + ' de ' + c.meta + ' · faltam ' + Math.max(0, c.meta - seg) + '</small>';
    }
    var posts = media.slice(0, 3).map(function (m) {
      var img = m.thumbnail_url || m.media_url || '';
      var cap = String(m.caption || '').split('\n')[0].slice(0, 64);
      return '<a class="dashpost" href="' + esc(m.permalink || '#') + '" target="_blank" rel="noopener">' +
        (img ? '<img src="' + esc(img) + '" alt="" loading="lazy">' : '<span class="dashnoimg"></span>') +
        '<span><b>' + esc(cap || 'Sem legenda') + '</b><small>♥ ' + fmt(m.like_count) + ' · 💬 ' + fmt(m.comments_count) + '</small></span></a>';
    }).join('');
    return '<article class="dashcard' + (c.id === 'viviomed' ? ' vm' : ' rb') + '">' +
      '<header><div><h2>' + c.nome + '</h2><small>' + c.handle + ' · ' + c.metaTxt + '</small></div>' +
      '<div class="dashseg"><b>' + fmt(seg) + '</b><small>seguidores</small></div></header>' + bar +
      '<div class="dashkpis">' +
      '<div><b>' + fmt(p.media_count) + '</b><small>posts</small></div>' +
      '<div><b>' + fmt(t7.reach) + '</b><small>alcance 7d</small></div>' +
      '<div><b>' + fmt(t7.profile_views) + '</b><small>visitas 7d</small></div>' +
      '<div><b>' + fmt(t7.accounts_engaged) + '</b><small>engajadas 7d</small></div></div>' +
      '<p class="dashfila">' + esc(c.fila) + '</p>' +
      '<div class="dashposts">' + (posts || '<p class="dashfila">Últimas peças aparecem aqui quando a conta responder.</p>') + '</div>' +
      (stale ? '<p class="dashstale">Mostrando o último dado guardado. Toque em Atualizar.</p>' : '') +
      '<div class="dashacts"><a class="dashpri" href="chat-local.html?marca=' + (c.id === 'viviomed' ? 'viviomed' : 'rabisco') + '">Nova peça ' + c.nome + '</a>' +
      '<button type="button" data-dash-conta="' + c.id + '">Ver conta</button></div></article>';
  }

  function render(dados, stale) {
    var box = $('#dashCards'); if (!box) return;
    box.innerHTML = CONTAS.map(function (c) { return card(c, dados && dados[c.id], stale); }).join('');
    box.querySelectorAll('[data-dash-conta]').forEach(function (b) {
      b.onclick = function () { location.hash = '#instagram'; };
    });
    var upd = $('#dashUpd');
    if (upd && dados && dados.at) upd.textContent = 'Atualizado ' + new Date(dados.at).toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' });
  }

  async function fetchConta(c) {
    var Ig = window.TNTIg; if (!Ig) throw new Error('sem Ig');
    var get = async function (rota) {
      var r = await fetch(Ig.apiUrl(rota, c.id), { credentials: 'omit', headers: Ig.authHeaders() });
      if (!r.ok) throw new Error(rota + ' ' + r.status);
      return r.json();
    };
    var feed = await get('feed');
    if (!feed.connected) return null;
    var ins = null;
    try { ins = await get('insights'); } catch (e) {}
    return { profile: feed.profile || {}, media: feed.media || [], total7: (ins && ins.total7) || {} };
  }

  var loading = false;
  async function load(force) {
    if (loading) return; loading = true;
    var cached = cacheGet();
    if (cached) render(cached, Date.now() - cached.at > TTL);
    if (!force && cached && Date.now() - cached.at < TTL) { loading = false; return; }
    try {
      var out = { at: Date.now() };
      for (var i = 0; i < CONTAS.length; i++) {
        try { out[CONTAS[i].id] = await fetchConta(CONTAS[i]); }
        catch (e) { out[CONTAS[i].id] = cached && cached[CONTAS[i].id]; }
      }
      if (out.viviomed || out.vicmartellacci) { cacheSet(out); render(out, false); }
      else if (!cached) render(null, true);
    } finally { loading = false; }
  }

  function show() {
    var d = $('#dashHome'); if (!d) return false;
    d.hidden = false;
    ['picker', 'themeGate', 'view-texto', 'view-gen', 'view-conectar', 'view-instagram'].forEach(function (id) {
      var el = document.getElementById(id); if (el) el.hidden = true;
    });
    var tb = $('#typeBar'); if (tb) tb.hidden = true;
    var hb = $('#homeBtn'); if (hb) hb.hidden = true;
    document.documentElement.classList.remove('tnt-gate-boot');
    window.scrollTo(0, 0);
    load(false);
    return true;
  }
  function hide() { var d = $('#dashHome'); if (d) d.hidden = true; }

  function init() {
    var b = $('#dashRefresh'); if (b) b.onclick = function () { load(true); };
    var criar = $('#dashCriar'); if (criar) criar.onclick = function () { location.hash = '#criar'; };
    window.TNTDash = { show: show, hide: hide, load: load };
    var h = (location.hash || '').replace(/^#\/?/, '');
    if (!h && !location.search) show();
  }
  init();
})();
