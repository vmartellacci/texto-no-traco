import re, pathlib
R = pathlib.Path('/workspace/texto-no-traco'); B = R / 'build-notes'
s = (B / 'index.v1.3.html').read_text(encoding='utf8')
def sub1(old, new, cnt=1):
    global s
    assert s.count(old) >= 1, old[:60]
    s = s.replace(old, new, cnt)

sub1('<title>texto no traço · @vicmartellacci</title>', '<title>WebDiet posts · texto no traço</title>')
sub1('<meta name="theme-color" content="#F4EFE6">', '<meta name="theme-color" content="#FFF7F0">')
sub1('<meta name="apple-mobile-web-app-title" content="texto no traço">', '<meta name="apple-mobile-web-app-title" content="WebDiet posts">')
sub1('Fraunces:opsz,wght@9..144,400;9..144,700', 'Fraunces:opsz,wght@9..144,400;9..144,600;9..144,700')
sub1('DM+Sans:wght@500;700', 'DM+Sans:wght@400;500;700')
sub1('</style>', (B / 'v14.css').read_text(encoding='utf8') + '</style>')

old_header = s[s.index('<header class="top">'):s.index('</header>') + len('</header>')]
new_header = '''<header class="top">
  <div class="brand" id="brand"><span class="dot" id="logoDot" role="img" aria-label="WebDiet"></span><b>WebDiet<em>posts</em></b></div>
  <div class="right"><button class="homebtn" id="homeBtn" type="button" hidden aria-label="Voltar à escolha do tipo de post">⌂ Início</button><span class="badge" id="badge">v1.4</span></div>
</header>
<nav class="typebar" id="typeBar" role="tablist" aria-label="Tipo de post" hidden>
  <button role="tab" data-type="texto" aria-selected="false">Texto no traço</button>
  <button role="tab" data-type="cartao" aria-selected="false" title="Post com cartão">Cartão</button>
  <button role="tab" data-type="carrossel" aria-selected="false">Carrossel</button>
</nav>
''' + (B / 'v14-picker.html').read_text(encoding='utf8') + '\n<div id="view-texto" hidden>'
s = s.replace(old_header, new_header, 1)

# fecha view-texto depois da barra inferior do editor e adiciona o gerador
m = re.search(r'<div class="bar-b"><div>\s*<button class="btn" id="bAnim">.*?</div></div>\n', s, re.S)
assert m
s = s[:m.end()] + '</div>\n' + (B / 'v14-gen.html').read_text(encoding='utf8') + '\n' + s[m.end():]

# tema: WebDiet primeiro, Nanquim secundário
old_theme = s[s.index('<div class="seg" id="theme">'):s.index('</div>', s.index('<div class="seg" id="theme">')) + 6]
new_theme = '''<div class="seg" id="theme">
          <button data-t="webdiet">WebDiet<small>padrão · marca · logo · serifa</small></button>
          <button data-t="nanquim">Nanquim (Victor)<small>secundário · creme · tinta</small></button>
        </div>'''
s = s.replace(old_theme, new_theme, 1)
sub1('O tema é a identidade: cores, fonte, logo e o jeito do texto.', 'O tema é a identidade: cores, fonte, logo e o jeito do texto. Projetos novos abrem em WebDiet; o Nanquim (Victor) segue disponível aqui.')

sub1("const VERSION = 'v1.3';", "const VERSION = 'v1.4';")
sub1("blockW: 78, acMargin: 30,\n};", "blockW: 78, acMargin: 30, tipo: 'texto',\n};")
sub1("function loadProject() {\n  try {\n    const s = JSON.parse(localStorage.getItem(STORE) || 'null');\n    if (!s) return;",
     "function loadProject() {\n  let loaded = false;\n  try {\n    const s = JSON.parse(localStorage.getItem(STORE) || 'null');\n    if (!s) return false;\n    loaded = true;")
sub1("if (!['nanquim', 'webdiet'].includes(state.theme)) state.theme = 'nanquim';", "if (!['nanquim', 'webdiet'].includes(state.theme)) state.theme = 'webdiet';\n    state.tipo = 'texto';")
# fim de loadProject: acha o catch final da função
i = s.index('function loadProject()'); j = s.index('// ---------- exportação ----------')
seg = s[i:j]; k = seg.rindex('} catch (e) {}\n}')
seg = seg[:k] + '} catch (e) {}\n  return loaded;\n}' + seg[k + len('} catch (e) {}\n}'):]
s = s[:i] + seg + s[j:]
sub1("function init() {\n  loadProject();", "function newWebdietProject() { // projetos novos abrem na identidade WebDiet (v1.4)\n  Object.assign(state, THEMES.webdiet, { theme: 'webdiet', layout: 'sobre', wdVariant: 'grafite' });\n  const v = WD_VARIANTS.grafite; Object.assign(state, { bgColor: v.bgColor, color: v.color, accent: v.accent, logoMode: v.logoMode, emAccent: v.emAccent, frame: false, bgStyle: 'plain' });\n}\nfunction init() {\n  if (!loadProject()) newWebdietProject();\n  $('#logoDot').style.backgroundImage = 'url(' + WD_LOGO + ')';")
sub1("window.__tnt = {", "window.TNT = { VERSION, toast, WD_LOGO };\nwindow.__tnt = {")


sub1("$('#hint').hidden = state.mode === 'block' || state.strokes.length > 0 || !!drawing;",
 "{ const blk = state.mode === 'block', hh = $('#hint'); hh.hidden = blk ? !!normText() : (state.strokes.length > 0 || !!drawing); hh.innerHTML = blk ? 'escreva a frase<br>na aba Texto' : 'arraste o dedo aqui<br>para traçar a curva'; hh.style.color = hexLum(state.bgColor) < 0.5 ? 'rgba(255,255,255,.72)' : 'rgba(52,56,57,.62)'; hh.style.textShadow = 'none'; }")

# scripts externos após o bloco principal
sub1('</script>\n</body>', '</script>\n<script src="gerador.js"></script>\n<script src="gerador-ui.js"></script>\n</body>')
(R / 'index.html').write_text(s, encoding='utf8')
print('index.html', len(s))
