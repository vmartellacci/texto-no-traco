ROOT='/workspace/texto-no-traco/'
s=open(ROOT+'gerador-ui.js',encoding='utf8').read()
def rep(old,new):
    global s
    assert s.count(old)==1, ('contagem %d: '%s.count(old))+old[:90]
    s=s.replace(old,new)
# --- hint + placeholders + preflight (antes de "// ---- exportação")
rep("  // ---- exportação\n","""  // ---- dica de primeiro uso / aviso de link
  function livePristine() { try { return !photo && JSON.stringify(spec) === JSON.stringify(defaults(type)); } catch (e) { return false; } }
  function hint() {
    const el = $('#gHint'); if (!el || !spec) return;
    if (linkNote) {
      const n = linkNote, w = n.warnings || [];
      el.innerHTML = '<b>Aberto de um link.</b> ' + (n.backedUp ? 'Seu projeto anterior ficou guardado. ' : '') + (n.photoFailed ? 'A foto do link não carregou: escolha uma na aba Foto. ' : '') + (w.length ? '<br><small>' + w.length + ' ajuste(s) automático(s): ' + String(w[0]).replace(/</g, '&lt;') + (w.length > 1 ? ' …' : '') + '</small>' : '') + '<div class="hb"></div>';
      const hb = el.querySelector('.hb');
      if (n.backedUp && hasBackup(type)) { const b = document.createElement('button'); b.className = 'btn'; b.type = 'button'; b.textContent = 'Restaurar o anterior'; b.onclick = () => { if (restore(type)) { linkNote = null; open(type); toast('Versão anterior restaurada', 2200); } }; hb.appendChild(b); }
      const ok = document.createElement('button'); ok.className = 'btn primary'; ok.type = 'button'; ok.textContent = 'Entendi'; ok.onclick = () => { linkNote = null; hint(); }; hb.appendChild(ok);
      el.hidden = false; return;
    }
    if (!livePristine()) { el.hidden = true; return; }
    if (type === 'carrossel') {
      el.innerHTML = '<b>Primeira vez?</b> Veja um carrossel pronto e troque os textos pelos seus. Ou comece pela foto da capa.<div class="hb"><button class="btn primary" type="button" id="gHintEx">Ver exemplo pronto</button></div>';
      $('#gHintEx').onclick = loadExample;
    } else el.innerHTML = '<b>3 passos:</b> escolha a foto, escreva o texto e ajuste o estilo. Depois toque em <b>Exportar PNG</b>.';
    el.hidden = false;
  }
  const PLACE = { carrossel: null };
  function placeholders() { // textos de modelo que ainda não foram trocados
    const d = defaults('carrossel'), out = [];
    if (type !== 'carrossel') return out;
    if (spec.capa && spec.capa.headline === d.capa.headline) out.push('capa');
    spec.slides.forEach((x, i) => {
      const t = x.tipo; let bad = false;
      if (t === 'texto') bad = x.titulo === d.slides[0].titulo || (x.corpo || '').indexOf('Explique o desenho do estudo') === 0;
      if (t === 'dado') bad = x.numero === '0,0 kg';
      if (t === 'lista') bad = (x.itens || [])[0] === 'Primeiro ponto prático.';
      if (t === 'fonte') bad = (x.citacao || '').indexOf('Autores. Título.') === 0;
      if (bad) out.push('slide ' + (i + 2));
    });
    return out;
  }
  function preflight() {
    if (!String((spec.capa || {}).headline || '').trim()) { toast('escreva a manchete primeiro', 2800, true); cur = 0; showTab('texto'); window.scrollTo(0, 0); setTimeout(() => { try { $('#gHead').focus(); } catch (e) {} }, 80); return false; }
    const ph = placeholders();
    if (ph.length && !confirm('Ainda há textos de modelo (' + ph.join(', ') + ').\\nExportar mesmo assim?')) return false;
    return true;
  }
  function loadExample() {
    if (!livePristine()) { if (!confirm('Substituir o carrossel atual pelo exemplo?\\nO atual fica guardado: dá para restaurar na tela inicial.')) return; saveStore(); stash(type); }
    spec = Object.assign(defaults('carrossel'), clone(EXAMPLE)); spec.formato = 'post'; syncUI(); buildSlides(); jsonOut(); cur = 0; schedule(); toast('Exemplo carregado. Troque os textos e escolha uma foto na aba Foto.', 3600);
  }

  // ---- exportação
""")
rep("  async function exportAll() {\n    const btn","  async function exportAll() {\n    if (!preflight()) return;\n    const btn")
# --- ghost na prévia
rep("      const s = exportSpec(), sl = slidesOf(s); if (cur >= sl.length)","      const s = exportSpec(), sl = slidesOf(s); let ghost = false;\n      if (!String(sl[0].headline || '').trim()) { sl[0].headline = SAMPLE_H; if (!sl[0].sub) sl[0].sub = SAMPLE_S; ghost = true; }\n      if (cur >= sl.length)")
rep("      $('#gWarn').textContent = (o.info && o.info.aviso) || '';","      const gw = $('#gWarn'); gw.className = 'gwarn' + (ghost && cur === 0 ? ' info' : ''); gw.textContent = ghost && cur === 0 ? 'Texto de exemplo: escreva a sua manchete na aba Texto.' : ((o.info && o.info.aviso) || '');")
# --- syncUI rótulo
rep("    $('#gNovo').textContent = 'Novo';\n","    $('#gNovo').textContent = 'Recomeçar';\n")
rep("function schedule() { saveStore(); clearTimeout(timer); timer = setTimeout(draw, 110); }","function schedule() { saveStore(); clearTimeout(timer); timer = setTimeout(draw, 110); hint(); }")
# --- busca: falha de rede, rolagem até resultados
rep("  async function openverse(q) {","  let netFail = 0;\n  async function openverse(q) {")
rep("(['cc0', 'pdm'].indexOf(x.license) >= 0 ? x.license.toUpperCase() : 'CC ' + x.license.toUpperCase() + (x.license_version ? ' ' + x.license_version : '')), need: ['cc0', 'pdm'].indexOf(x.license) < 0 }));\n      } catch (e) {}","(['cc0', 'pdm'].indexOf(x.license) >= 0 ? x.license.toUpperCase() : 'CC ' + x.license.toUpperCase() + (x.license_version ? ' ' + x.license_version : '')), need: ['cc0', 'pdm'].indexOf(x.license) < 0 }));\n      } catch (e) { netFail++; }")
rep("    } catch (e) { return []; }\n  }\n  async function buscar() {","    } catch (e) { netFail++; return []; }\n  }\n  async function buscar() {")
rep("const q = $('#gQ').value.trim(); if (!q) return; $('#gBuscaSt').textContent = 'Buscando…';","const q = $('#gQ').value.trim(); if (!q) { toast('digite o que procurar (ex.: woman lifting weights)', 2600, true); $('#gQ').focus(); return; } netFail = 0; $('#gBuscaSt').textContent = 'Buscando…';")
rep("'Nada encontrado (ou sem rede). Tente outras palavras em inglês ou escolha da galeria.';","(netFail >= 2 ? 'Não consegui buscar: parece que a internet falhou. Tente de novo ou use “Escolher da galeria”.' : 'Nada encontrado. Tente outras palavras, de preferência em inglês, ou use “Escolher da galeria”.');\n    try { $('#gBuscaSt').scrollIntoView({ block: 'start' }); } catch (e) {}")
# --- foto aplicada: avisa o que fazer depois
rep("const ok = await setPhoto(r.url); $('#gBuscaSt').textContent = ok ? 'Foto aplicada.' : 'Não consegui carregar essa. Tente outra.';","const ok = await setPhoto(r.url); $('#gBuscaSt').textContent = ok ? 'Foto aplicada. Pode escolher outra ou tocar em “Próximo”.' : 'Não consegui carregar essa. Tente outra.';")
# --- Recomeçar com backup
rep("$('#gNovo').onclick = () => { if (!confirm('Começar um post novo? O texto atual será apagado.')) return; spec = defaults(type);","$('#gNovo').onclick = () => { if (!livePristine()) { if (!confirm('Recomeçar do zero?\\nA versão atual fica guardada: dá para restaurar na tela inicial.')) return; saveStore(); stash(type); } spec = defaults(type);")
# --- exemplo
a=s.index("    $('#gExample').onclick = () => {"); b=s.index("\n",a)
s=s[:a]+"    $('#gExample').onclick = loadExample;"+s[b:]
# --- JSON aplicar com validação
a=s.index("    $('#gJsonApply').onclick = () => {"); b=s.index("\n",a)
s=s[:a]+"    $('#gJsonApply').onclick = () => { try { const n = WDSpec.normalizeSpec(type, JSON.parse($('#gJson').value)); if (!n.ok) throw new Error(n.errors.join('; ')); saveStore(); stash(type); spec = Object.assign(defaults(type), n.spec); if (type === 'cartao') spec.slides = []; syncUI(); buildSlides(); cur = 0; schedule(); toast(n.warnings.length ? 'JSON aplicado. ' + n.warnings.length + ' ajuste(s): ' + n.warnings[0] : 'JSON aplicado', n.warnings.length ? 5000 : 1800); } catch (e) { toast('JSON inválido: ' + e.message, 4200, true); } };"+s[b:]
# --- próximo
rep("    $('#gExport').onclick = exportAll;","    $$('[data-gnext]').forEach((b) => { b.onclick = () => { let n = b.dataset.gnext; if (n === 'NEXT') n = type === 'carrossel' ? 'slides' : 'estilo'; showTab(n); window.scrollTo(0, 0); }; });\n    $('#gExport').onclick = exportAll;")
# --- placeholder das barras
rep("if (kind === 'tab') el.placeholder = 'Só medicação | Com treino\\nSupino | −4,1 kg | +4,7 kg';","if (kind === 'tab') el.placeholder = 'Só medicação | Com treino\\nSupino | −4,1 kg | +4,7 kg'; if (kind === 'bars') el.placeholder = 'Só medicação | 4,67 | −4,67 kg\\nCom treino | 3,57 | −3,57 kg | *   (o * destaca a barra)';")
rep("['barras', 'Barras: rótulo | valor | texto | * (destaque)', 'bars'], ['tabela', 'Tabela: 1ª linha = colunas (A | B), depois rótulo | A | B', 'tab']","['barras', 'Barras (uma por linha: nome | valor | texto)', 'bars'], ['tabela', 'Tabela (1ª linha = títulos das colunas)', 'tab']")
# --- retorno do Gen
rep("  return { open, close, draw, exportAll, setPhoto, state: () => ({ type, spec, hasPhoto: !!photo, cur }), exportSpec: () => exportSpec() };","  return { open, close, draw, exportAll, setPhoto, importSpec, restore, hasBackup, placeholders, defaults, state: () => ({ type, spec, hasPhoto: !!photo, cur }), exportSpec: () => exportSpec() };")
# --- Shell novo
a=s.index("// ------------------------------------------------------------ seletor de tipo (primeira tela)"); b=s.index("window.TNTShell = Shell;")
shell=r"""// ------------------------------------------------------------ seletor de tipo (primeira tela) + links diretos
const Shell = (function () {
  let cur = null, busy = false;
  const fromLoc = () => WDSpec.parseRoute(location.hash, location.search).type;
  function hasProject(t) {
    try {
      if (t === 'texto') { const s = JSON.parse(localStorage.getItem('tnt.project.v1') || 'null'); return !!(s && ((s.text && s.text.trim()) || (s.strokes && s.strokes.length))); }
      const st = JSON.parse(localStorage.getItem(GKEY) || '{}'); const sp = st[t] && st[t].spec; if (!sp) return false;
      return !(JSON.stringify(Object.assign(Gen.defaults(t), sp)) === JSON.stringify(Gen.defaults(t)) && !localStorage.getItem(GKEY + '.img.' + t));
    } catch (e) { return false; }
  }
  function markContinue() { $$('.tcard').forEach((c) => { const b = c.querySelector('.cont'); if (b) b.hidden = !hasProject(c.dataset.go); }); restoreRow(); }
  function restoreRow() {
    const row = $('#restoreRow'); if (!row) return; const items = [];
    if (Gen.hasBackup('cartao')) items.push(['cartao', 'Post com cartão']); if (Gen.hasBackup('carrossel')) items.push(['carrossel', 'Carrossel']);
    try { if (localStorage.getItem('tnt.project.v1.bak')) items.push(['texto', 'Texto no Traço']); } catch (e) {}
    row.hidden = !items.length; row.textContent = '';
    if (!items.length) return;
    row.appendChild(document.createTextNode('Versão anterior guardada (de um link ou de “Recomeçar”). Restaurar: '));
    items.forEach(([t, lab]) => { const b = document.createElement('button'); b.type = 'button'; b.textContent = lab; b.onclick = () => { if (t === 'texto') { if (window.TNT.restoreTexto()) { location.hash = '#texto'; location.reload(); } return; } if (Gen.restore(t)) { toast('Versão anterior restaurada', 2200); go(t); markContinue(); } }; row.appendChild(b); });
  }
  function show(t) {
    if (cur === 'cartao' || cur === 'carrossel') Gen.close();
    cur = t;
    $('#picker').hidden = !!t; $('#view-texto').hidden = t !== 'texto'; $('#view-gen').hidden = !(t === 'cartao' || t === 'carrossel');
    $('#typeBar').hidden = !t; $('#homeBtn').hidden = !t;
    $$('#typeBar button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.type === t)));
    document.title = t ? TITLES[t] + ' · WebDiet posts' : 'WebDiet posts · texto no traço';
    if (t) { try { localStorage.setItem(LAST, t); } catch (e) {} } else markContinue();
    if (t === 'cartao' || t === 'carrossel') Gen.open(t);
    window.scrollTo(0, 0);
    setTimeout(() => window.dispatchEvent(new Event('resize')), 30);
  }
  function go(t) { const h = t || ''; if ((location.hash || '').replace('#', '') === h) show(t || null); else location.hash = h; }
  async function fetchSpec(u) {
    const bad = WDSpec.checkSpecUrl(u); if (bad) throw new Error('specUrl: ' + bad);
    const ctl = new AbortController(), to = setTimeout(() => ctl.abort(), 12000);
    try {
      const r = await fetch(u, { signal: ctl.signal, credentials: 'omit', redirect: 'follow' }); if (!r.ok) throw new Error('o servidor respondeu ' + r.status);
      const txt = await r.text(); if (txt.length > WDSpec.LIM.json) throw new Error('specUrl: arquivo grande demais (máx. ' + Math.round(WDSpec.LIM.json / 1000) + ' KB)');
      try { return JSON.parse(txt); } catch (e) { throw new Error('specUrl: a resposta não é JSON'); }
    } catch (e) {
      if (e && e.name === 'AbortError') throw new Error('specUrl: demorou demais (12 s)');
      if (e instanceof TypeError || /Failed to fetch|NetworkError|Load failed/i.test(String(e && e.message))) throw new Error('specUrl: não consegui baixar (link fora do ar ou o servidor não libera CORS)');
      throw e;
    } finally { clearTimeout(to); }
  }
  const cleanUrl = (t) => { try { history.replaceState(null, '', location.pathname + (t ? '#' + t : '')); } catch (e) {} };
  // abre #tipo?spec=… / ?specUrl=… / (texto) ?text=…; nunca apaga o projeto atual sem guardar uma cópia
  async function route() {
    const rt = WDSpec.parseRoute(location.hash, location.search);
    if (!rt.hasLink) { show(rt.type); return; }
    if (busy) return; busy = true; show(null);
    let t = rt.type;
    try {
      toast('Abrindo o post do link…', 8000);
      let obj = null; const p = Object.assign({}, rt.params); delete p.spec; delete p.specUrl;
      if (rt.params.specUrl) obj = await fetchSpec(rt.params.specUrl); else if (rt.params.spec) obj = WDSpec.decodeSpec(rt.params.spec);
      if (!t && obj) t = WDSpec.typeOf(obj.tipo);
      if (!t && rt.params.text) t = 'texto';
      if (!t) throw new Error('o link não diz o tipo: use #carrossel, #cartao ou #texto');
      if (obj && typeof obj === 'object' && !Array.isArray(obj) && obj.spec && typeof obj.spec === 'object' && !obj.capa && t !== 'texto') obj = Object.assign({}, obj.spec, { foto: obj.spec.foto || obj.foto });
      if (t === 'texto') {
        const n = WDSpec.normalizeTexto(Object.assign(p, obj && typeof obj === 'object' ? (obj.spec && typeof obj.spec === 'object' ? obj.spec : obj) : {}));
        if (!n.ok) throw new Error(n.errors.join('; '));
        const r = window.TNT.importTexto(n.opts); show('texto'); cleanUrl('texto');
        toast('Aberto do link.' + (r.backedUp ? ' Seu projeto anterior ficou guardado na tela inicial.' : '') + (n.warnings.length ? ' ' + n.warnings.length + ' ajuste(s): ' + n.warnings[0] : ''), 6000);
        r.photo.then((ok) => { if (!ok) toast('A foto do link não carregou. Escolha uma na aba Fundo.', 5000, true); });
      } else {
        if (obj && !obj.foto && rt.params.foto) obj.foto = rt.params.foto;
        if (obj && rt.params.credito && !obj.credito) obj.credito = rt.params.credito;
        const n = WDSpec.normalizeSpec(t, obj); if (!n.ok) throw new Error(n.errors.join('; '));
        const r = await Gen.importSpec(t, n); show(t); cleanUrl(t);
        toast('Aberto do link' + (n.warnings.length ? ' (' + n.warnings.length + ' ajuste' + (n.warnings.length > 1 ? 's' : '') + ')' : '') + '.', 3200);
      }
    } catch (e) {
      toast('O link não abriu: ' + (e && e.message ? e.message : e) + '. Nada foi alterado.', 7000, true);
      cleanUrl(t); show(t || null);
    } finally { busy = false; }
  }
  function init() {
    $$('.tcard').forEach((c) => { c.onclick = () => go(c.dataset.go); });
    $$('#typeBar button').forEach((b) => { b.onclick = () => go(b.dataset.type); });
    $('#homeBtn').onclick = () => go(null);
    window.addEventListener('hashchange', route);
    route();
  }
  return { init, go, show, route, current: () => cur };
})();

"""
s=s[:a]+shell+s[b:]
open(ROOT+'gerador-ui.js','w',encoding='utf8').write(s)
print('stage2 ok')
