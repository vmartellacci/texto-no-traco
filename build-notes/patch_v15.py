# v1.5: aplica as correções de UX direto em index.html (a partir deste ponto o index.html é a fonte; build_v14.sh não é mais usado)
import re,sys
ROOT='/workspace/texto-no-traco/'
h=open(ROOT+'index.html',encoding='utf8').read()
def rep(s,old,new,cnt=1):
    assert s.count(old)>=1, 'não achei: '+old[:70]
    return s.replace(old,new,cnt)

# ---------- versão
h=rep(h,"const VERSION = 'v1.4'","const VERSION = 'v1.5'") if "const VERSION = 'v1.4'" in h else h
h=h.replace('>v1.4<','>v1.5<')

# ---------- aba Fundo: foto primeiro, depois formato, tema e marca
a=h.index('    <div id="p-fundo">'); b=h.index('    <div id="p-texto" hidden>')
sec=h[a:b]
head,rest=sec.split('\n',1)
parts=re.split(r'\n(?=      <div class="card")',rest)
tail_i=parts[-1].rindex('    </div>'); last=parts[-1][:tail_i].rstrip('\n'); tail=parts[-1][tail_i:]
parts[-1]=last
def find(sub): 
    for p in parts:
        if sub in p: return p
    raise Exception(sub)
tema=find('<h3>Tema</h3>'); wd=find('id="wdCard"'); img=find('<h3>Imagem</h3>'); ac=find('id="acCard"'); cor=find('<h3>Cor do fundo liso</h3>'); fmt=find('<h3>Formato</h3>')
tema=tema.replace('O tema é a identidade: cores, fonte, logo e o jeito do texto. Projetos novos abrem em WebDiet; o Nanquim (Victor) segue disponível aqui. O fundo é a sua foto (com o tratamento do layout) ou uma cor da marca. Dá para ajustar tudo depois.','Tema = cores, fonte e logo. Projetos novos abrem em WebDiet; o Nanquim (Victor) segue aqui.')
img=img.replace('<h3>Imagem</h3>','<h3>1 · Foto de fundo</h3>').replace('<label for="dim">Película</label>','<label for="dim">Escurecer</label>').replace('Película escurece (+) ou clareia (−) a foto para o texto ficar legível.','Escurece (+) ou clareia (−) a foto para o texto ficar legível. Sem foto, o fundo é uma cor da marca.')
ac=ac.replace('<h3>Auto-contorno</h3>','<h3>2 · Frase em volta do objeto</h3>').replace('✦ Auto-contorno','✦ Contornar o objeto da foto')
fmt=fmt.replace('<h3>Formato</h3>','<h3>Formato do post</h3>')
new=[img,ac,fmt,tema,wd,cor]
h=h[:a]+head+'\n'+'\n'.join(new)+'\n'+tail+'\n'+h[b:]

# ---------- aba Texto: frase primeiro
a=h.index('    <div id="p-texto" hidden>'); b=h.index('    <div id="p-estilo" hidden>')
sec=h[a:b]; head,rest=sec.split('\n',1)
parts=re.split(r'\n(?=      <div class="card")',rest)
modo=[p for p in parts if '<h3>Modo do texto</h3>' in p][0]; frase=[p for p in parts if '<h3>Frase</h3>' in p][0]; fonte=[p for p in parts if '<h3>Fonte</h3>' in p or 'id="fontBox"' in p][0]
tail_i=fonte.rindex('    </div>\n') if fonte.rstrip().endswith('</div>') and fonte.count('<div')<fonte.count('</div>') else -1
if tail_i>=0: tail=fonte[tail_i:]; fonte=fonte[:tail_i].rstrip('\n')
else: tail=''
frase=frase.replace('<h3>Frase</h3>','<h3>Sua frase</h3>')
modo=modo.replace('<h3>Modo do texto</h3>','<h3>Como o texto aparece</h3>').replace('<small>desenhe o traço</small>','<small>você desenha o traço</small>')
h=h[:a]+head+'\n'+frase+'\n'+modo+'\n'+fonte+'\n'+tail+h[b:]

h=h.replace('Em Texto → Modo do texto, escolha','Em Texto → Como o texto aparece, escolha')
# ---------- jargão
h=h.replace('Alças: ligadas','Bolinhas: ligadas').replace('Alças: desligadas','Bolinhas: desligadas')
h=h.replace("'Alças: ' + (","'Bolinhas: ' + (") if "'Alças: ' + (" in h else h
open(ROOT+'index.html','w',encoding='utf8').write(h)
print('index.html reordenado')

# ======================= parte 2: JS / CSS / HTML de index.html
h=open(ROOT+'index.html',encoding='utf8').read()
# dica única após o primeiro auto-contorno
h=rep(h,"  autoShow(m, { color: true });\n}","  autoShow(m, { color: true });\n  try { if (!localStorage.getItem('tnt.hint.auto')) { localStorage.setItem('tnt.hint.auto', '1'); toast('Arraste as bolinhas vermelhas para ajustar a curva. A com + move tudo.', 5200); } } catch (e) {}\n}")
# exportar sem frase: leva à aba Texto e abre o campo
h=rep(h,"if (!normText()) { toast('escreva sua frase na aba Texto', 2400, true); showTab('texto'); return; }","if (!normText()) { toast('escreva sua frase primeiro', 2400, true); showTab('texto'); focusText(); return; }")
h=rep(h,"function showTab(name) {","function focusText() { setTimeout(() => { try { const t = document.getElementById('text'); t.focus(); t.select(); } catch (e) {} }, 60); }\nfunction showTab(name) {")
h=rep(h,"toast('escolha uma foto primeiro (Imagem → Escolher da galeria)', 3200, true); return; }","toast('escolha uma foto primeiro: aba Fundo → Escolher da galeria', 3200, true); showTab('fundo'); return; }")
# init: primeiro uso abre na aba Texto; toque no palco vazio abre o campo
h=rep(h,"  if (!loadProject()) newWebdietProject();\n","  const hadProject = loadProject(); if (!hadProject) newWebdietProject();\n")
h=rep(h,"  setFormat(state.format);\n  syncUI();\n  try {\n    const d = localStorage.getItem(STORE + '.img');","  setFormat(state.format);\n  syncUI();\n  if (!normText()) showTab('texto'); // primeiro uso: a frase vem antes de tudo\n  $('#stage').addEventListener('pointerup', () => { if (state.mode === 'block' && !normText()) { showTab('texto'); focusText(); } });\n  try {\n    const d = localStorage.getItem(STORE + '.img');")
# importTexto / restoreTexto (links diretos)
imp = r"""
// ---------- links diretos (v1.5): #texto?text=...&theme=... → projeto novo; o anterior fica guardado em STORE+'.bak'
function importTexto(o) {
  let backedUp = false;
  try {
    const cur = localStorage.getItem(STORE), s = cur && JSON.parse(cur);
    if (s && s.text !== o.text && ((s.text || '').trim() || (s.strokes && s.strokes.length))) {
      localStorage.setItem(STORE + '.bak', cur); const im = localStorage.getItem(STORE + '.img');
      if (im) localStorage.setItem(STORE + '.img.bak', im); else localStorage.removeItem(STORE + '.img.bak');
      backedUp = true;
    }
  } catch (e) {}
  for (const k of Object.keys(DEFAULTS)) if (k !== 'strokes') state[k] = DEFAULTS[k];
  state.strokes = []; auto = null; if (typeof autoReset === 'function') autoReset();
  newWebdietProject(); state.tipo = 'texto';
  if (o.theme === 'nanquim') applyTheme('nanquim'); else { applyTheme('webdiet'); applyVariant(o.variant, true); applyLayout(o.layout, true); }
  state.text = o.text; state.upper = !!o.upper; state.mode = o.mode; if (o.handle != null) state.handle = o.handle;
  workImg = null; $('#bNoImg').hidden = true; try { localStorage.removeItem(STORE + '.img'); } catch (e) {}
  setFormat(o.format); glyphCache.key = ''; rebuildBg(); syncUI(); showTab('texto'); saveProject(); requestRender();
  ensureFont().then(() => { glyphCache.key = ''; requestRender(); });
  let photo = Promise.resolve(true);
  if (o.foto) photo = new Promise((res) => { const im = new Image(); im.crossOrigin = 'anonymous'; im.onload = () => { setWorkImage(im); saveImage(); if (o.auto && o.mode !== 'block') autoRun(); res(true); }; im.onerror = () => res(false); im.src = o.foto; });
  return { backedUp, photo };
}
function restoreTexto() { // troca o projeto atual pelo guardado (e guarda o atual no lugar)
  try {
    const bak = localStorage.getItem(STORE + '.bak'); if (!bak) return false;
    const cur = localStorage.getItem(STORE), im = localStorage.getItem(STORE + '.img'), imb = localStorage.getItem(STORE + '.img.bak');
    localStorage.setItem(STORE, bak); if (imb) localStorage.setItem(STORE + '.img', imb); else localStorage.removeItem(STORE + '.img');
    if (cur) localStorage.setItem(STORE + '.bak', cur); else localStorage.removeItem(STORE + '.bak');
    if (im) localStorage.setItem(STORE + '.img.bak', im); else localStorage.removeItem(STORE + '.img.bak');
    return true;
  } catch (e) { return false; }
}
"""
h=rep(h,"window.TNT = { VERSION, toast, WD_LOGO };",imp+"window.TNT = { VERSION, toast, WD_LOGO, importTexto, restoreTexto, focusText };")
# <script src> do spec.js antes do gerador-ui
h=rep(h,'<script src="gerador.js"></script>','<script src="spec.js"></script>\n<script src="gerador.js"></script>')

# ---------- CSS v1.5
css = """
/* ===== v1.5 · jornada: badge do seletor, dica do gerador, teclado, botão Próximo ===== */
.tcard .cont{top:-10px;right:16px;border:2px solid var(--paper);box-shadow:0 1px 3px rgba(0,0,0,.15)}
.picker .restore{margin-top:10px;font-size:14px;color:var(--ink);background:var(--card);border:1px solid var(--line);border-radius:14px;padding:10px 12px;line-height:1.5}
.picker .restore button{min-height:40px;padding:0 12px;border-radius:999px;border:1px solid var(--line);background:var(--paper);font:600 14px/1 var(--fb,inherit);color:var(--ink);margin:2px 4px 2px 0}
.ghint{margin:0 0 12px;padding:12px 14px;border-radius:16px;background:#F3F7C9;border:1px solid #DBE826;font-size:14.5px;line-height:1.4;color:var(--ink)}
.ghint b{font-weight:700}
.ghint .hb{display:flex;gap:8px;flex-wrap:wrap;margin-top:10px}
.ghint .hb .btn{min-height:44px;font-size:14px;flex:1 1 auto;padding:0 14px}
.nextbtn{width:100%;min-height:52px;margin:4px 0 8px;font-weight:700}
.gwarn.info{color:var(--mute)}
body.kb #view-gen .stage,body.kb #view-texto .stage{height:min(var(--stageH),26svh)}
body.kb .bar-b{display:none}
body.kb .gnav{display:none}
"""
h=rep(h,"</style>",css+"</style>")
# detector de teclado (iOS não redimensiona a página: usa visualViewport)
kb = """<script>
(function(){ var vv=window.visualViewport; if(!vv) return; var base=0;
  function upd(){ var f=document.activeElement, ed=f&&/^(INPUT|TEXTAREA|SELECT)$/.test(f.tagName)&&!/checkbox|range|file|button/.test(f.type||''); base=Math.max(base,vv.height);
    var on=ed&&vv.height<Math.min(window.innerHeight,base)-140; document.body.classList.toggle('kb',!!on); if(window.dispatchEvent) setTimeout(function(){window.dispatchEvent(new Event('resize'));},30); }
  vv.addEventListener('resize',upd); document.addEventListener('focusin',function(){setTimeout(upd,350)}); document.addEventListener('focusout',function(){setTimeout(upd,200)});
})();
</script>
"""
h=rep(h,'<script src="spec.js"></script>',kb+'<script src="spec.js"></script>')

# ---------- picker: linha de restauração
h=rep(h,'  <p class="foot">Dá para trocar de tipo','  <p class="restore" id="restoreRow" hidden></p>\n  <p class="foot">Dá para trocar de tipo')

# ---------- gerador: dica + botões Próximo + rótulos
h=rep(h,'  <section class="panel">\n    <nav class="tabs" role="tablist" id="gTabs">','  <section class="panel">\n    <div class="ghint" id="gHint" hidden></div>\n    <nav class="tabs" role="tablist" id="gTabs">')
h=rep(h,'Remover foto (capa tipográfica)','Tirar a foto (só texto)')
h=rep(h,'Etiqueta (pílula)','Etiqueta (selo no topo)')
h=rep(h,'<summary>Importar / exportar JSON</summary>','<summary>Avançado: copiar ou colar o post (JSON)</summary>')
h=rep(h,'id="gNovo">Novo</button>','id="gNovo">Recomeçar</button>')
h=rep(h,'Carregar exemplo (GLP-1 e massa magra)','Ver exemplo pronto (GLP-1 e massa magra)')
# próximo (fim de cada aba)
def nxt(tid, to, label):
    global h
    i=h.index('<div id="%s"'%tid); j=h.index('\n    </div>\n',i)  # fim do painel
    h=h[:j]+'\n      <button class="btn primary nextbtn" data-gnext="%s" type="button">%s</button>'%(to,label)+h[j:]
nxt('gp-foto','texto','Próximo: escrever o texto →')
nxt('gp-texto','NEXT','Próximo →')
nxt('gp-slides','estilo','Próximo: cores e layout →')
open(ROOT+'index.html','w',encoding='utf8').write(h)
print('index.html parte 2 ok')

# ---------- aba Texto: atalho de foto + contorno (fluxo inteiro sem trocar de aba)
h=open(ROOT+'index.html',encoding='utf8').read()
QUICK = """      <div class="card" id="quickPhoto">
        <h3>Foto de fundo <small style="font-weight:400;color:var(--mute)">(opcional)</small></h3>
        <label class="filebtn">Escolher da galeria<input type="file" id="file2" accept="image/*"></label>
        <button class="btn" id="bAuto2" style="width:100%;margin-top:8px">✦ Frase em volta do objeto da foto</button>
        <p class="note">Com foto, a frase pode contornar o objeto principal. Mais opções na aba Fundo.</p>
      </div>
"""
h=rep(h,'      <div class="card">\n        <h3>Como o texto aparece</h3>',QUICK+'      <div class="card">\n        <h3>Como o texto aparece</h3>')
h=rep(h,"  $('#bAuto').onclick = autoRun;","  $('#bAuto').onclick = autoRun; $('#bAuto2').onclick = autoRun;\n  $('#file2').addEventListener('change', (e) => { const f = e.target.files && e.target.files[0]; if (f) loadImageFile(f); e.target.value = ''; });")
open(ROOT+'index.html','w',encoding='utf8').write(h)
print('atalho foto ok')
