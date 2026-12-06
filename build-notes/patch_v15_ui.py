ROOT='/workspace/texto-no-traco/'
s=open(ROOT+'build-notes/gerador-ui.v1.4.js',encoding='utf8').read()
def rep(old,new):
    global s
    assert s.count(old)==1, ('contagem %d: '%s.count(old))+old[:80]
    s=s.replace(old,new)
rep("/* WebDiet posts v1.4 ·","/* WebDiet posts v1.5 ·")
rep("|| 'v1.4';","|| 'v1.5';")
# --- defaults: cartão começa vazio (o exemplo aparece só na prévia)
rep("if (t === 'cartao') return Object.assign(base, { capa: { tag: 'Nutrição', headline: 'Escreva sua *manchete* aqui', sub: 'Uma linha de apoio, se precisar', rodape: '' }, slides: [] });",
    "if (t === 'cartao') return Object.assign(base, { capa: { tag: 'Nutrição', headline: '', sub: '', rodape: '' }, slides: [] });")
rep("  function defaults(t) {","  const SAMPLE_H = 'Escreva sua *manchete* aqui', SAMPLE_S = 'Uma linha de apoio, se precisar';\n  function defaults(t) {")
# --- backup / pristine / restore / import
rep("  function exportSpec() {","""  // ---- versão anterior (backup) e projeto "intocado"
  const BKEY = GKEY + '.bak';
  const readBak = () => { try { return JSON.parse(localStorage.getItem(BKEY) || '{}') || {}; } catch (e) { return {}; } };
  const hasPhotoStored = (t) => { try { return !!localStorage.getItem(GKEY + '.img.' + t); } catch (e) { return false; } };
  function isPristine(t, sp) { try { return JSON.stringify(sp) === JSON.stringify(defaults(t)) && !hasPhotoStored(t); } catch (e) { return false; } }
  function stash(t) { // guarda o projeto atual de t (se tiver conteúdo) como "versão anterior"
    const cur = store[t] && store[t].spec; if (!cur || isPristine(t, Object.assign(defaults(t), cur))) return false;
    try {
      const b = readBak(); b[t] = { t: Date.now(), spec: cur }; localStorage.setItem(BKEY, JSON.stringify(b));
      const im = localStorage.getItem(GKEY + '.img.' + t); if (im) localStorage.setItem(BKEY + '.img.' + t, im); else localStorage.removeItem(BKEY + '.img.' + t);
      return true;
    } catch (e) { return false; }
  }
  function hasBackup(t) { return !!readBak()[t]; }
  function restore(t) { // troca o atual pela versão anterior (o atual vira a "anterior")
    const b = readBak(); if (!b[t]) return false;
    try {
      const curSpec = store[t] && store[t].spec, curImg = localStorage.getItem(GKEY + '.img.' + t), bakImg = localStorage.getItem(BKEY + '.img.' + t);
      store[t] = { tipo: t, v: VERSION, spec: b[t].spec }; localStorage.setItem(GKEY, JSON.stringify(store));
      if (bakImg) localStorage.setItem(GKEY + '.img.' + t, bakImg); else localStorage.removeItem(GKEY + '.img.' + t);
      if (curSpec && !isPristine(t, Object.assign(defaults(t), curSpec))) { b[t] = { t: Date.now(), spec: curSpec }; if (curImg) localStorage.setItem(BKEY + '.img.' + t, curImg); else localStorage.removeItem(BKEY + '.img.' + t); } else { delete b[t]; localStorage.removeItem(BKEY + '.img.' + t); }
      localStorage.setItem(BKEY, JSON.stringify(b)); skipSave = true; return true;
    } catch (e) { return false; }
  }
  let skipSave = false;
  function storeImg(img, k) {
    const f = Math.min(1, 1600 / Math.max(img.naturalWidth, img.naturalHeight)), c = document.createElement('canvas');
    c.width = Math.round(img.naturalWidth * f); c.height = Math.round(img.naturalHeight * f); c.getContext('2d').drawImage(img, 0, 0, c.width, c.height);
    localStorage.setItem(k, c.toDataURL('image/jpeg', 0.82));
  }
  // importa um spec já normalizado (WDSpec.normalizeSpec) como projeto novo de t; o atual, se tiver conteúdo, vira a versão anterior
  async function importSpec(t, norm) {
    if (ready && type === t && spec && !skipSave) saveStore();
    const same = store[t] && JSON.stringify(store[t].spec) === JSON.stringify(Object.assign(defaults(t), norm.spec));
    const backedUp = same ? false : stash(t);
    store[t] = { tipo: t, v: VERSION, spec: Object.assign(defaults(t), clone(norm.spec)) }; try { localStorage.setItem(GKEY, JSON.stringify(store)); } catch (e) {}
    try { localStorage.removeItem(GKEY + '.img.' + t); } catch (e) {}
    let photoFailed = false;
    if (norm.foto) { try { const img = await WD.loadImage(norm.foto); storeImg(img, GKEY + '.img.' + t); } catch (e) { photoFailed = true; } }
    skipSave = true; linkNote = { backedUp, photoFailed, warnings: norm.warnings || [] };
    return { backedUp, photoFailed };
  }
  let linkNote = null;
  function exportSpec() {""")
# --- guarda de salvar em close/open
rep("    if (!ready) { init(); ready = true; } else saveStore();\n    type = t;","    if (!ready) { init(); ready = true; } else if (!skipSave) saveStore();\n    type = t;")
rep("  function close() { if (ready) saveStore(); }","  function close() { if (ready && !skipSave) saveStore(); }")
rep("    syncUI(); showTab(t === 'carrossel' && tab === 'slides' ? 'slides' : (tab === 'slides' ? 'foto' : tab)); schedule();\n  }",
    "    if (spec.capa) { if (spec.capa.headline === SAMPLE_H) spec.capa.headline = ''; if (spec.capa.sub === SAMPLE_S) spec.capa.sub = ''; }\n    skipSave = false; syncUI(); showTab(t === 'carrossel' && tab === 'slides' ? 'slides' : (tab === 'slides' ? 'foto' : tab)); schedule(); hint();\n  }")
open(ROOT+'build-notes/_ui_stage1.js','w',encoding='utf8').write(s)
open(ROOT+'gerador-ui.js','w',encoding='utf8').write(s)
print('stage1 ok')
