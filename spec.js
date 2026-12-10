/* WebDiet posts v1.5 · links diretos: leitura, validação e normalização do "spec".
   Sem dependência de DOM: roda no navegador (window.WDSpec) e no Node (require). Contrato em SPEC.md. */
(function (root) {
'use strict';
const TYPES = ['texto', 'cartao', 'carrossel'];
const ALIAS = { texto: 'texto', text: 'texto', tnt: 'texto', cartao: 'cartao', 'cartão': 'cartao', card: 'cartao', post: 'cartao', carrossel: 'carrossel', carousel: 'carrossel' };
const LIM = {
  json: 200000, slides: 9,
  tag: 60, headline: 220, sub: 200, rodape: 60, handle: 40, credito: 200, legenda: 2200,
  titulo: 160, corpo: 900, cena: 300, numero: 24, rotulo: 160, citacao: 600, cta: 34,
  itens: 8, item: 220, limites: 6, limite: 160, barras: 6, barraRotulo: 60, barraTexto: 24, tabCols: 3, tabLinhas: 8, tabCell: 40,
  foto: 2000, fotoData: 1500000, text: 280
};
const ENUM = {
  layout: ['cartao', 'sobre', 'faixa', 'tipografico', 'blocos'], tema: ['webdiet', 'viviomed'], swatch: ['grafite', 'lima', 'verde', 'claro'], miolo: ['claro', 'escuro', 'grafite', 'lima', 'verde', 'igual'],
  formato: ['post', 'story'], textoModo: ['auto', 'claro', 'escuro'], posicao: ['base', 'topo'], tipo: ['texto', 'dado', 'lista', 'fonte']
};
const LAYOUT_ALIAS = { limpo: 'tipografico', tipografica: 'tipografico', 'tipográfico': 'tipografico', card: 'cartao', 'cartão': 'cartao' };
const KNOWN_TOP = ['tipo', 'estilo', 'tema', 'layout', 'swatch', 'miolo', 'formato', 'textoModo', 'ajusteY', 'posicao', 'handle', 'credito', 'creditoNaArte', 'legenda', 'foto', 'capa', 'slides', 'v', 'schema'];
const KNOWN_CAPA = ['tag', 'headline', 'sub', 'rodape', 'profundidade'];
const PROF_ESTILOS = ['fundo', 'contorno', 'hud'];
const KNOWN_SLIDE = { texto: ['tipo', 'tag', 'titulo', 'corpo', 'foto', 'foto_url', 'foto_falhou', 'sem_foto_intencional', 'cena', 'rodape', 'profundidade'], dado: ['tipo', 'tag', 'numero', 'rotulo', 'barras', 'tabela', 'corpo', 'rodape'], lista: ['tipo', 'tag', 'titulo', 'itens', 'rodape'], fonte: ['tipo', 'tag', 'titulo', 'citacao', 'limites', 'cta', 'rodape'] };

// ---------- base64url (UTF-8)
function b64urlDecode(s) {
  s = String(s || '').trim().replace(/ /g, '+').replace(/-/g, '+').replace(/_/g, '/').replace(/=+$/, '');
  if (!/^[A-Za-z0-9+/]*$/.test(s)) throw new Error('não é base64url válido');
  while (s.length % 4) s += '=';
  let bin;
  if (typeof atob === 'function') bin = atob(s); else bin = Buffer.from(s, 'base64').toString('binary');
  const bytes = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new TextDecoder('utf-8', { fatal: true }).decode(bytes);
}
function b64urlEncode(str) {
  const bytes = new TextEncoder().encode(String(str)); let bin = ''; for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
  const b = typeof btoa === 'function' ? btoa(bin) : Buffer.from(bin, 'binary').toString('base64');
  return b.replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}
function encodeSpec(obj) { return b64urlEncode(JSON.stringify(obj)); }
function decodeSpec(s) {
  s = String(s == null ? '' : s).trim(); if (!s) throw new Error('spec vazio');
  if (s.length > LIM.json * 1.4) throw new Error('spec grande demais (máx. ' + Math.round(LIM.json / 1000) + ' KB)');
  let txt = s;
  if (s[0] !== '{') txt = b64urlDecode(s);
  if (txt.length > LIM.json) throw new Error('spec grande demais (máx. ' + Math.round(LIM.json / 1000) + ' KB)');
  let o; try { o = JSON.parse(txt); } catch (e) { throw new Error('o conteúdo não é JSON válido'); }
  return o;
}

// ---------- rota: #carrossel?spec=... | #cartao?specUrl=... | #texto?text=...  (também aceita ?spec= antes do #)
function parseRoute(hash, search) {
  let h = String(hash || '').replace(/^#\/?/, ''), q = '';
  const i = h.indexOf('?'); if (i >= 0) { q = h.slice(i + 1); h = h.slice(0, i); }
  const P = new URLSearchParams(q), S = new URLSearchParams(String(search || '').replace(/^\?/, ''));
  const get = (k) => (P.has(k) ? P.get(k) : S.get(k));
  const t0 = (h || get('tipo') || get('type') || '').toLowerCase();
  const type = ALIAS[t0] || null;
  const params = {}; ['spec', 'specUrl', 'text', 'tema', 'theme', 'mode', 'format', 'variant', 'layout', 'upper', 'handle', 'foto', 'auto', 'credito'].forEach((k) => { const v = get(k); if (v != null) params[k] = v; });
  return { type, rawType: t0, params, hasLink: !!(params.spec || params.specUrl || params.text || (type === 'texto' && Object.keys(params).length)) };
}

// ---------- normalização
const isObj = (o) => o && typeof o === 'object' && !Array.isArray(o);
function mk() { return { warnings: [], errors: [] }; }
function str(r, path, v, max, o) {
  o = o || {};
  if (v == null) return o.def == null ? '' : o.def;
  if (typeof v === 'number' || typeof v === 'boolean') v = String(v);
  if (typeof v !== 'string') { r.warnings.push(path + ': esperava texto, ignorado'); return o.def == null ? '' : o.def; }
  v = v.replace(/\r\n?/g, '\n').replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '');
  if (!o.multiline) v = v.replace(/\n+/g, ' ');
  v = v.trim();
  if (v.length > max) { r.warnings.push(path + ': cortado em ' + max + ' caracteres (tinha ' + v.length + ')'); v = v.slice(0, max).trim(); }
  return v;
}
function en(r, path, v, list, def, alias) {
  if (v == null || v === '') return def;
  let s = String(v).trim().toLowerCase(); if (alias && alias[s]) s = alias[s];
  if (list.indexOf(s) >= 0) return s;
  r.warnings.push(path + ': "' + v + '" não existe (use ' + list.join(' | ') + '); usei "' + def + '"'); return def;
}
function arr(r, path, v, max, itemFn) {
  if (v == null) return [];
  if (!Array.isArray(v)) { r.warnings.push(path + ': esperava lista, ignorado'); return []; }
  if (v.length > max) r.warnings.push(path + ': só os ' + max + ' primeiros itens (tinha ' + v.length + ')');
  return v.slice(0, max).map((x, i) => itemFn(x, i)).filter((x) => x != null && x !== '');
}
function num(v) { if (typeof v === 'number') return v;
  let t = String(v == null ? '' : v).trim().replace('−', '-');
  const m = t.match(/^(-?[\d.,]+)(?:\s*[a-zA-Z%]{1,4})?$/); if (!m) return NaN; t = m[1];
  if (t.includes(',') && t.includes('.')) t = t.replace(/\./g, '').replace(',', '.'); // 1.234,56
  else if (t.includes(',')) t = t.replace(',', '.');
  const n = parseFloat(t); return isFinite(n) ? n : NaN; }
function warnUnknown(r, path, o, known) { Object.keys(o).forEach((k) => { if (known.indexOf(k) < 0) r.warnings.push(path + (path ? '.' : '') + k + ': campo desconhecido, ignorado'); }); }

function normPhoto(r, v) {
  if (v == null || v === '') return '';
  if (typeof v !== 'string') { r.warnings.push('foto: esperava texto (URL https ou data:image), ignorada'); return ''; }
  v = v.trim();
  if (/^data:image\/(png|jpe?g|webp);base64,[A-Za-z0-9+/=]+$/i.test(v)) { if (v.length > LIM.fotoData) { r.warnings.push('foto: data URL grande demais (máx. 1,5 MB), ignorada'); return ''; } return v; }
  if (/^https:\/\//i.test(v) && v.length <= LIM.foto) return v;
  if (/^\/midia\/[A-Za-z0-9._-]+$/.test(v)) return v; // foto local do Ême, mesma origem
  if (/^http:\/\/(127\.0\.0\.1|localhost)(:\d+)?\/midia\/[A-Za-z0-9._-]+$/i.test(v)) return v;
  r.warnings.push('foto: só aceito URL https://, /midia/ local ou data:image/(png|jpeg|webp);base64; ignorada'); return '';
}
// Profundidade (v1.11): efeito montado dentro da foto da tela, igual para qualquer tema.
// { estilo: fundo|contorno|hud, palavra (até 12), recorte_url (PNG do sujeito, mesma foto), escurecer 0..0.7, y 0..0.5 }
// Sem recorte_url ou com estilo inválido o campo é descartado e a tela fica normal (nunca erro).
function normProfundidade(r, path, raw) {
  if (raw == null || raw === '') return null;
  if (!isObj(raw)) { r.warnings.push(path + ': esperava objeto, ignorado'); return null; }
  warnUnknown(r, path, raw, ['estilo', 'palavra', 'recorte_url', 'escurecer', 'y']);
  const estilo = String(raw.estilo == null ? '' : raw.estilo).trim().toLowerCase();
  if (PROF_ESTILOS.indexOf(estilo) < 0) { r.warnings.push(path + '.estilo: "' + (raw.estilo == null ? '' : raw.estilo) + '" não existe (use ' + PROF_ESTILOS.join(' | ') + '); a tela fica normal'); return null; }
  const recorte = normPhoto(r, raw.recorte_url);
  if (!recorte) { r.warnings.push(path + '.recorte_url: falta o recorte do sujeito (PNG com transparência); a tela fica normal'); return null; }
  const o = { estilo, recorte_url: recorte };
  if (estilo !== 'hud') {
    const pal = str(r, path + '.palavra', raw.palavra, 12);
    if (!pal) { r.warnings.push(path + '.palavra: falta a palavra que fica atrás do sujeito; a tela fica normal'); return null; }
    o.palavra = pal;
  }
  if (raw.escurecer != null && raw.escurecer !== '') { const e = num(raw.escurecer); if (isFinite(e)) { o.escurecer = Math.max(0, Math.min(0.7, e)); if (o.escurecer !== e) r.warnings.push(path + '.escurecer: limitado a 0..0.7'); } else r.warnings.push(path + '.escurecer: não é número, usei o padrão'); }
  if (raw.y != null && raw.y !== '') { const y = num(raw.y); if (isFinite(y)) { o.y = Math.max(0, Math.min(0.5, y)); if (o.y !== y) r.warnings.push(path + '.y: limitado a 0..0.5'); } else r.warnings.push(path + '.y: não é número, usei a posição automática'); }
  return o;
}
// CTA da pílula: máx. 34 caracteres, cortando em fronteira de palavra e
// sem deixar conector pendurado ("...com quem" fora). Frase longa do
// modelo encurta aqui em vez de estourar a pílula na arte (tema XT incl.).
const CTA_MAX = 34;
function encurtarCta(v) {
  let s = String(v == null ? '' : v).replace(/\s+/g, ' ').trim();
  if (s.length <= CTA_MAX) return s;
  s = s.slice(0, CTA_MAX + 1);
  const corte = s.lastIndexOf(' ');
  s = (corte > 0 ? s.slice(0, corte) : s.slice(0, CTA_MAX)).trim();
  const conectores = ['e', 'com', 'quem', 'para', 'pra', 'de', 'do', 'da', 'dos', 'das', 'no', 'na', 'nos', 'nas', 'o', 'a', 'os', 'as', 'um', 'uma', 'ao', 'à', 'em', 'que', 'seu', 'sua'];
  let palavras = s.split(' ');
  while (palavras.length > 2 && conectores.indexOf(palavras[palavras.length - 1].toLowerCase().replace(/[^a-zà-ÿ]/gi, '')) >= 0) palavras.pop();
  return palavras.join(' ').replace(/[\s,;:]+$/, '');
}
function normSlide(r, raw, i) {
  const p = 'slides[' + i + ']';
  if (!isObj(raw)) { r.warnings.push(p + ': não é objeto, ignorado'); return null; }
  const tipo = String(raw.tipo || '').trim().toLowerCase();
  if (ENUM.tipo.indexOf(tipo) < 0) { r.warnings.push(p + '.tipo: "' + (raw.tipo == null ? '' : raw.tipo) + '" não existe (use ' + ENUM.tipo.join(' | ') + '); slide ignorado'); return null; }
  warnUnknown(r, p, raw, KNOWN_SLIDE[tipo]);
  const o = { tipo, tag: str(r, p + '.tag', raw.tag, LIM.tag) };
  if (raw.rodape != null) o.rodape = str(r, p + '.rodape', raw.rodape, LIM.rodape);
  if (tipo === 'texto') {
    o.titulo = str(r, p + '.titulo', raw.titulo, LIM.titulo);
    o.corpo = str(r, p + '.corpo', raw.corpo, LIM.corpo, { multiline: true });
    o.foto = raw.foto !== false;
    // Foto distinta desta tela (nunca a da capa repetida): mesma validação
    // da foto da capa. Sem foto_url válido, a tela fica sem foto própria.
    if (raw.foto_url != null && raw.foto_url !== '') {
      const fu = normPhoto(r, raw.foto_url);
      if (fu) { o.foto_url = fu; o.foto = true; }
    }
    if (raw.cena != null && raw.cena !== '') o.cena = str(r, p + '.cena', raw.cena, LIM.cena);
    { const pf = normProfundidade(r, p + '.profundidade', raw.profundidade); if (pf) o.profundidade = pf; }
    if (raw.foto_falhou === true && !o.foto_url) o.foto_falhou = true;
    if (raw.sem_foto_intencional === true) { o.sem_foto_intencional = true; o.foto = false; delete o.foto_url; }
  }
  if (tipo === 'dado') {
    o.numero = str(r, p + '.numero', raw.numero, LIM.numero); o.rotulo = str(r, p + '.rotulo', raw.rotulo, LIM.rotulo);
    o.barras = arr(r, p + '.barras', raw.barras, LIM.barras, (b, j) => {
      if (!isObj(b)) { r.warnings.push(p + '.barras[' + j + ']: não é objeto, ignorada'); return null; }
      let v = num(b.valor); if (!isFinite(v)) { v = num(b.texto); }
      if (!isFinite(v)) { r.warnings.push(p + '.barras[' + j + '].valor: não é número, barra ignorada'); return null; }
      const x = { rotulo: str(r, p + '.barras[' + j + '].rotulo', b.rotulo, LIM.barraRotulo), valor: Math.abs(v), texto: str(r, p + '.barras[' + j + '].texto', b.texto, LIM.barraTexto) };
      if (!x.texto) x.texto = String(v).replace('.', ',');
      if (b.destaque) x.destaque = true; return x;
    });
    o.tabela = null;
    if (raw.tabela != null) {
      if (!isObj(raw.tabela) || !Array.isArray(raw.tabela.cols) || !Array.isArray(raw.tabela.linhas)) r.warnings.push(p + '.tabela: esperava {cols:[...], linhas:[[rótulo, v1, v2],...]}, ignorada');
      else {
        const cols = raw.tabela.cols.slice(0, 2).map((c, j) => str(r, p + '.tabela.cols[' + j + ']', c, LIM.tabCell));
        const linhas = raw.tabela.linhas.slice(0, LIM.tabLinhas).map((l, j) => Array.isArray(l) ? Array.from({ length: cols.length + 1 }, (_, k) => str(r, p + '.tabela.linhas[' + j + '][' + k + ']', l[k] == null ? '' : l[k], LIM.tabCell)) : null).filter(Boolean);
        if (raw.tabela.linhas.length > LIM.tabLinhas) r.warnings.push(p + '.tabela.linhas: só as ' + LIM.tabLinhas + ' primeiras');
        if (cols.length && linhas.length) o.tabela = { cols, linhas };
      }
    }
    o.corpo = str(r, p + '.corpo', raw.corpo, LIM.corpo, { multiline: true });
  }
  if (tipo === 'lista') { o.titulo = str(r, p + '.titulo', raw.titulo, LIM.titulo); o.itens = arr(r, p + '.itens', raw.itens, LIM.itens, (x, j) => str(r, p + '.itens[' + j + ']', x, LIM.item)); }
  if (tipo === 'fonte') { o.titulo = str(r, p + '.titulo', raw.titulo, LIM.titulo, { def: 'De onde vem *isso*' }); o.citacao = str(r, p + '.citacao', raw.citacao, LIM.citacao, { multiline: true }); o.limites = arr(r, p + '.limites', raw.limites, LIM.limites, (x, j) => str(r, p + '.limites[' + j + ']', x, LIM.limite)); o.cta = encurtarCta(str(r, p + '.cta', raw.cta, 80, { def: 'Salva e leva pro retorno' })); }
  return o;
}
// type: 'cartao' | 'carrossel'. Devolve { ok, spec, warnings, errors }.
function normalizeSpec(type, raw) {
  const r = mk();
  if (type !== 'cartao' && type !== 'carrossel') { r.errors.push('tipo desconhecido: ' + type); return Object.assign(r, { ok: false, spec: null }); }
  if (typeof raw === 'string') { try { raw = decodeSpec(raw); } catch (e) { r.errors.push(e.message); return Object.assign(r, { ok: false, spec: null }); } }
  if (isObj(raw) && isObj(raw.spec) && !raw.capa) raw = raw.spec; // aceita { tipo, spec: {...} }
  if (!isObj(raw)) { r.errors.push('o spec precisa ser um objeto JSON'); return Object.assign(r, { ok: false, spec: null }); }
  if (raw.tipo && ALIAS[String(raw.tipo).toLowerCase()] && ALIAS[String(raw.tipo).toLowerCase()] !== type) r.warnings.push('tipo: o spec diz "' + raw.tipo + '" mas o link pede "' + type + '"; usei o do link');
  if (!isObj(raw.capa)) { r.errors.push('falta "capa" (objeto com tag, headline, sub, rodape)'); return Object.assign(r, { ok: false, spec: null }); }
  warnUnknown(r, '', raw, KNOWN_TOP); warnUnknown(r, 'capa', raw.capa, KNOWN_CAPA);
  const capa = { tag: str(r, 'capa.tag', raw.capa.tag, LIM.tag), headline: str(r, 'capa.headline', raw.capa.headline, LIM.headline), sub: str(r, 'capa.sub', raw.capa.sub, LIM.sub), rodape: str(r, 'capa.rodape', raw.capa.rodape, LIM.rodape) };
  { const pf = normProfundidade(r, 'capa.profundidade', raw.capa.profundidade); if (pf) capa.profundidade = pf; }
  if (!capa.headline) r.warnings.push('capa.headline vazio: a manchete precisa ser escrita antes de exportar');
  const spec = {
    estilo: 'ofit', layout: en(r, 'layout', LAYOUT_ALIAS[String(raw.layout || '').toLowerCase()] || raw.layout, ENUM.layout, type === 'cartao' ? 'cartao' : 'sobre'),
    swatch: en(r, 'swatch', raw.swatch, ENUM.swatch, 'grafite'), miolo: en(r, 'miolo', raw.miolo, ENUM.miolo, 'claro', { escuro: 'grafite' }), formato: en(r, 'formato', raw.formato, ENUM.formato, 'post'),
    textoModo: en(r, 'textoModo', raw.textoModo, ENUM.textoModo, 'auto'), ajusteY: 0, handle: str(r, 'handle', raw.handle, LIM.handle) || '@webdiet.com.br',
    credito: /draw\s?things/i.test(String(raw.credito || '')) ? '' : str(r, 'credito', raw.credito, LIM.credito), creditoNaArte: raw.creditoNaArte === true, capa, slides: []
  };
  if (raw.ajusteY != null) { const a = num(raw.ajusteY); if (isFinite(a)) { spec.ajusteY = Math.max(-15, Math.min(15, Math.round(a))); if (spec.ajusteY !== Math.round(a)) r.warnings.push('ajusteY: limitado a -15..15'); } else r.warnings.push('ajusteY: não é número, usei 0'); }
  // Legenda completa do post (opcional): quando presente, o botão Publicar usa
  // ela inteira; sem ela, monta manchete + subtítulo + arroba.
  if (raw.legenda != null && raw.legenda !== '') spec.legenda = str(r, 'legenda', raw.legenda, LIM.legenda, { multiline: true });
  if (raw.posicao != null && raw.posicao !== '') { const p = en(r, 'posicao', raw.posicao, ENUM.posicao, ''); if (p) spec.posicao = p; }
  if (type === 'carrossel') {
    if (raw.slides != null && !Array.isArray(raw.slides)) r.warnings.push('slides: esperava lista, ignorado');
    const list = Array.isArray(raw.slides) ? raw.slides : [];
    if (list.length > LIM.slides) r.warnings.push('slides: só os ' + LIM.slides + ' primeiros (o Instagram aceita 10 imagens contando a capa)');
    spec.slides = list.slice(0, LIM.slides).map((s, i) => normSlide(r, s, i)).filter(Boolean);
    if (!spec.slides.length) r.warnings.push('slides vazio: o carrossel terá só a capa');
  } else if (Array.isArray(raw.slides) && raw.slides.length) r.warnings.push('slides: ignorado no Post com cartão (use #carrossel)');
  if (raw.tema != null && raw.tema !== '') { const tm = en(r, 'tema', raw.tema, ENUM.tema, 'webdiet'); if (tm !== 'webdiet') spec.tema = tm; }
  if (spec.layout === 'blocos' && !spec.tema) { spec.layout = type === 'cartao' ? 'cartao' : 'sobre'; r.warnings.push('layout "blocos" é de um tema protegido; usei "' + spec.layout + '"'); }
  const foto = normPhoto(r, raw.foto);
  if (foto && spec.layout === 'tipografico') { spec.layout = 'sobre'; r.warnings.push('layout: com foto, tipográfico virou Sobre a foto'); }
  return Object.assign(r, { ok: true, spec, foto, mioloInformado: raw.miolo != null && raw.miolo !== '' });
}

// ---------- Texto no Traço: parâmetros simples (?text=&theme=...) ou { spec: "{...}" } com as mesmas chaves
const TX = { theme: ['webdiet', 'nanquim', 'viviomed'], mode: ['curve', 'block'], format: ['story', 'post', 'square'], variant: ['grafite', 'lima', 'verde', 'claro'], layout: ['sobre', 'cartao', 'faixa', 'limpo'] };
function normalizeTexto(p) {
  const r = mk(); p = p || {};
  if (p.spec) { try { const o = decodeSpec(p.spec); if (isObj(o)) p = Object.assign({}, o, p, { spec: undefined }); else r.errors.push('spec precisa ser objeto'); } catch (e) { r.errors.push(e.message); return Object.assign(r, { ok: false, opts: null }); } }
  const known = ['text', 'theme', 'mode', 'format', 'variant', 'layout', 'upper', 'handle', 'foto', 'auto', 'spec', 'tipo', 'credito'];
  warnUnknown(r, '', p, known);
  const text = str(r, 'text', p.text, LIM.text, { multiline: false });
  if (!text) { r.errors.push('falta "text" (a frase)'); return Object.assign(r, { ok: false, opts: null }); }
  const L = (v) => { v = String(v == null ? '' : v).toLowerCase(); return (v === 'tipografico' || LAYOUT_ALIAS[v] === 'tipografico') ? 'limpo' : v; };
  const bool = (v) => v === true || v === 1 || /^(1|true|sim|yes)$/i.test(String(v));
  const opts = { text, theme: en(r, 'theme', p.theme, TX.theme, 'webdiet'), mode: en(r, 'mode', p.mode, TX.mode, 'block'), format: en(r, 'format', p.format, TX.format, 'story'), variant: en(r, 'variant', p.variant, TX.variant, 'grafite'), layout: en(r, 'layout', L(p.layout), TX.layout, 'sobre'), upper: bool(p.upper), handle: p.handle == null ? null : str(r, 'handle', p.handle, LIM.handle), auto: bool(p.auto), foto: normPhoto(r, p.foto) };
  return Object.assign(r, { ok: true, opts });
}
// só https; usado antes de buscar ?specUrl=
function checkSpecUrl(u) {
  let x; try { x = new URL(String(u)); } catch (e) { return 'URL inválida'; }
  if (x.protocol !== 'https:') return 'só aceito URL https://';
  if (/^(localhost|127\.|10\.|192\.168\.|169\.254\.|0\.|\[)/i.test(x.hostname) || /\.local$/i.test(x.hostname)) return 'endereço local não é permitido';
  if (String(u).length > 2000) return 'URL longa demais';
  return '';
}

function typeOf(x) { return ALIAS[String(x == null ? '' : x).toLowerCase()] || null; }
const api = { encurtarCta, CTA_MAX, typeOf, TYPES, LIM, ENUM, b64urlEncode, b64urlDecode, encodeSpec, decodeSpec, parseRoute, normalizeSpec, normalizeTexto, checkSpecUrl };
if (typeof module !== 'undefined' && module.exports) module.exports = api; else root.WDSpec = api;
})(typeof window !== 'undefined' ? window : globalThis);
