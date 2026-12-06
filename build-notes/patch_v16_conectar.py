# v1.6: tela "Conectar com minha IA" (#conectar) + convite (#convite=<chave>) que guarda a chave só neste aparelho.
# A chave NUNCA está no código do site: chega pelo link de convite, vai para o localStorage e sai da URL.
ROOT = '/workspace/texto-no-traco/'
def patch(path, pairs):
    s = open(ROOT + path, encoding='utf8').read()
    for old, new in pairs:
        assert s.count(old) == 1, ('%s contagem %d: ' % (path, s.count(old))) + old[:90]
        s = s.replace(old, new)
    open(ROOT + path, 'w', encoding='utf8').write(s)

CSS = r"""
/* ===== v1.6 · conectar com a IA ===== */
.ccard{display:flex;gap:14px;align-items:center;text-align:left;width:100%;margin-top:12px;padding:14px 16px;border-radius:22px;border:1.5px dashed var(--ink);background:#F3F7C9;color:var(--ink);min-height:84px}
.ccard .ic{flex:0 0 52px;height:52px;border-radius:14px;background:var(--ink);color:var(--lima);display:flex;align-items:center;justify-content:center;font:700 24px/1 var(--fh)}
.ccard h2{font:600 19px/1.15 var(--fh);margin:0 0 3px}.ccard p{margin:0;font-size:14px;line-height:1.35;color:var(--mute)}
.conn{max-width:720px}
.conn .urlbox{background:var(--ink);color:var(--paper);border-radius:18px;padding:14px;margin:6px 0 10px}
.conn .urlbox small{display:block;color:var(--lima);font-weight:700;font-size:12px;letter-spacing:.06em;text-transform:uppercase;margin-bottom:6px}
.conn .urlbox code{display:block;font:500 14.5px/1.35 ui-monospace,Menlo,monospace;word-break:break-all;color:#fff}
.conn .urlbox .row{display:flex;gap:8px;margin-top:12px}
.conn .big{flex:1;min-height:56px;border-radius:999px;border:0;background:var(--lima);color:var(--ink);font:700 17px/1 var(--fb,inherit)}
.conn .ghost{min-height:56px;padding:0 16px;border-radius:999px;border:1px solid rgba(255,255,255,.35);background:transparent;color:#fff;font:600 14px/1 var(--fb,inherit)}
.conn .need{background:var(--card);border:1.5px solid var(--coral);border-radius:18px;padding:14px;margin:6px 0 12px;font-size:15px;line-height:1.45}
.ctabs{display:grid;grid-template-columns:repeat(5,1fr);gap:5px;margin:14px 0 0}
.ctabs button{min-width:0;min-height:46px;padding:0 4px;font-size:14px!important;border-radius:999px;border:1px solid var(--line);background:var(--card);font:700 15px/1 var(--fb,inherit);color:var(--ink)}
.ctabs button[aria-selected=true]{background:var(--ink);color:var(--lima);border-color:var(--ink)}
.cpanel{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:14px 16px;margin-top:10px;font-size:15px;line-height:1.5}
.cpanel ol{margin:6px 0 4px;padding-left:22px}.cpanel li{margin:5px 0}
.cpanel b.m{background:#F3F7C9;border-radius:6px;padding:0 4px;font-weight:700}
.cpanel .act{display:flex;gap:8px;flex-wrap:wrap;margin:6px 0 10px}
.cpanel .act a,.cpanel .act button{flex:1 1 auto;min-height:50px;display:inline-flex;align-items:center;justify-content:center;padding:0 16px;border-radius:999px;font:700 15px/1 var(--fb,inherit);text-decoration:none;border:1px solid var(--ink);background:#fff;color:var(--ink)}
.cpanel .act .pri{background:var(--ink);color:var(--lima)}
.cpanel .plan{font-size:13px;color:var(--mute);margin:8px 0 0;border-top:1px solid var(--line);padding-top:8px}
.cpanel pre{white-space:pre-wrap;word-break:break-all;background:var(--paper);border-radius:10px;padding:8px 10px;font:13px/1.4 ui-monospace,monospace;margin:6px 0}
.cpanel .honest{background:#FFF4EC;border-left:4px solid var(--coral);padding:8px 10px;border-radius:8px;margin:4px 0 10px}
.ctest{margin-top:16px;background:var(--ink);color:var(--paper);border-radius:20px;padding:16px}
.ctest h3{font:600 20px/1.15 var(--fh);margin:0 0 4px;color:var(--lima)}.ctest p{margin:0 0 10px;font-size:14.5px;line-height:1.4}
.ctest .big{width:100%}
.conn .fine{font-size:13px;color:var(--mute);margin-top:14px;line-height:1.45}
.cpanel .linkish{background:none;border:0;padding:0;font:inherit;font-weight:700;color:var(--ink);text-decoration:underline;min-height:32px;cursor:pointer}
.conn .fine button{background:none;border:0;color:var(--ink);text-decoration:underline;font:inherit;padding:0;min-height:32px}
"""

HTML = r"""
<section id="view-conectar" class="picker conn" hidden aria-label="Conectar com minha IA">
  <h1>Conectar com a <em>sua IA</em></h1>
  <p class="lead">Ligue o WebDiet no Claude, ChatGPT ou Grok uma vez. Depois é só pedir: “faz um carrossel deste artigo” e ela devolve o link do post pronto e a legenda.</p>
  <div id="cNeed" class="need" hidden><b>Falta o seu convite.</b> O endereço de conexão é pessoal. Abra neste aparelho o link de convite que o Victor te mandou (ele termina em <code>#convite=…</code>) e esta tela mostra o seu endereço pronto.</div>
  <div id="cHave" class="urlbox" hidden>
    <small>Seu endereço de conexão</small>
    <code id="cUrl"></code>
    <div class="row"><button class="big" id="cCopy" type="button">Copiar endereço</button><button class="ghost" id="cShow" type="button">Mostrar</button></div>
  </div>
  <div class="ctabs" role="tablist" aria-label="Sua IA">
    <button role="tab" data-c="claude" aria-selected="true">Claude</button>
    <button role="tab" data-c="chatgpt" aria-selected="false">ChatGPT</button>
    <button role="tab" data-c="grok" aria-selected="false">Grok</button>
    <button role="tab" data-c="muse" aria-selected="false">Muse</button>
    <button role="tab" data-c="outros" aria-selected="false">Outros</button>
  </div>
  <div class="cpanel" data-p="claude">
    <div class="act"><a class="pri" id="cClaude" href="#" target="_blank" rel="noopener">Adicionar ao Claude</a></div>
    <ol>
      <li>Toque em <b>Adicionar ao Claude</b>. O claude.ai abre a janela <b class="m">Add custom connector</b> já preenchida (entre na conta, se pedir).</li>
      <li>Confira o nome <b>WebDiet</b>, toque em <b class="m">Continue</b>, deixe <b class="m">No sign-in</b> e toque em <b class="m">Add</b>.</li>
      <li>Pronto, vale no site, no Claude Desktop e no app. Na conversa, toque em <b class="m">+</b> → <b class="m">Connectors</b> e ligue <b>WebDiet</b>.</li>
    </ol>
    <p class="plan">Sem o botão: <b>Customize → Connectors → + Add → Add custom connector</b> e cole o endereço. Funciona no Pro e no Max. No Team ou Enterprise, quem adiciona é o Owner da conta.</p>
  </div>
  <div class="cpanel" data-p="chatgpt" hidden>
    <div class="act"><button class="pri" type="button" data-copy="url">1. Copiar endereço</button><a href="https://chatgpt.com/plugins" target="_blank" rel="noopener">2. Abrir Plugins</a></div>
    <ol>
      <li>No <b>chatgpt.com</b> (computador), em <b class="m">Plugins</b>, toque em <b class="m">+</b> → <b class="m">Add custom MCP server</b>. Não precisa ligar o Developer mode.</li>
      <li>Name: <b>WebDiet</b>. Em <b class="m">Connection</b>, cole o endereço. Authentication: <b class="m">No authentication</b>.</li>
      <li>Marque <b class="m">I understand and want to continue</b> → <b class="m">Create as a plugin</b> → <b class="m">Install</b>.</li>
      <li>Na conversa, digite <b class="m">@</b> e escolha <b>WebDiet</b>.</li>
    </ol>
    <p class="plan">Só pela web: no app do celular dá para usar, mas não para adicionar. A OpenAI libera no Pro (ferramentas de leitura, que são todas as do WebDiet) e no Business, Enterprise e Edu (no Business, quem adiciona é admin ou owner). Se não aparecer <b>Add custom MCP server</b>, use o Claude.</p>
  </div>
  <div class="cpanel" data-p="grok" hidden>
    <div class="act"><button class="pri" type="button" data-copy="url">1. Copiar endereço</button><a href="https://grok.com/connectors" target="_blank" rel="noopener">2. Abrir Conectores</a></div>
    <ol>
      <li>Em <b>grok.com/connectors</b>, toque em <b class="m">New Connector</b> → <b class="m">Custom</b>.</li>
      <li>Cole o endereço e conclua. O Grok acha as ferramentas sozinho.</li>
      <li>Na conversa, ligue o conector <b>WebDiet</b>.</li>
    </ol>
    <p class="plan">No Grok Business ou Enterprise, um admin precisa adicionar antes em console.x.ai → Connectors.</p>
  </div>
  <div class="cpanel" data-p="muse" hidden>
    <p class="honest"><b>Sem caminho oficial.</b> O Muse, da Meta, não tem campo para servidor MCP e a ajuda da Meta não fala em MCP. Ele cria “Custom Connectors” quando você pede numa conversa. Guias de terceiros dizem que isso funciona com servidor MCP remoto, mas não conseguimos confirmar. Vale tentar, sem garantia.</p>
    <div class="act"><button class="pri" type="button" data-copy="muse">Tentar: copiar o pedido para o Muse</button></div>
    <p><b>Plano B, que sempre funciona:</b></p>
    <ol>
      <li><button type="button" data-copy="muse-b" class="linkish">Copie este prompt</button>, cole no Muse (ou em qualquer IA) junto com o artigo.</li>
      <li>Ela devolve um bloco JSON. Abra aqui <b class="m">Carrossel</b> → aba <b class="m">Slides</b> → <b class="m">Avançado: copiar ou colar o post (JSON)</b>, cole e toque em <b class="m">Aplicar</b>.</li>
    </ol>
  </div>
  <div class="cpanel" data-p="outros" hidden>
    <p><b>Cursor</b></p>
    <div class="act"><a class="pri" id="cCursor" href="#">Adicionar ao Cursor</a></div>
    <p><b>Claude Code</b> (terminal):</p><pre id="cCode"></pre>
    <div class="act"><button type="button" data-copy="code">Copiar comando</button></div>
    <p><b>VS Code e outros apps com MCP:</b> adicione um servidor do tipo <b class="m">HTTP</b> (Streamable HTTP) e cole o endereço. A chave já vai dentro dele, então não precisa de login nem de cabeçalho.</p>
  </div>
  <div class="ctest">
    <h3>Teste agora</h3>
    <p>Depois de conectar, copie este pedido e cole numa conversa nova. Em 1 a 2 minutos, a IA devolve o link do carrossel e a legenda.</p>
    <button class="big" id="cTest" type="button">Copiar prompt de teste</button>
  </div>
  <p class="fine" id="cFine">O endereço é como a senha do Wi-Fi: não poste em grupo nem em print. <button type="button" id="cForget" hidden>Remover o convite deste aparelho</button></p>
</section>
"""

CARD = """  <button class="ccard" id="connCard" type="button"><span class="ic">✦</span><div><h2>Conectar com minha IA</h2><p>Claude, ChatGPT, Grok: mande o artigo pela IA e receba o post pronto aqui.</p></div></button>
  <p class="restore" id="restoreRow" hidden></p>"""

patch('index.html', [
    ("body.kb .gnav{display:none}\n</style>", "body.kb .gnav{display:none}\n" + CSS + "</style>"),
    ('  <p class="restore" id="restoreRow" hidden></p>', CARD),
    ('<div id="view-texto" hidden>', HTML.strip() + '\n\n<div id="view-texto" hidden>'),
    ('<span class="badge" id="badge">v1.5</span>', '<span class="badge" id="badge">v1.6</span>'),
    ("const VERSION = 'v1.5';", "const VERSION = 'v1.6';"),
])

CONN_JS = r"""
// ------------------------------------------------------------ v1.6 · conectar com a IA (#conectar) e convite (#convite=<chave>)
const Conn = (function () {
  const KEYK = 'wd.mcp.convite', BASE = 'https://webdiet-mcp.vmartellacci.workers.dev/mcp/';
  const OK = /^[A-Za-z0-9_-]{16,128}$/;
  let shown = false, tab = 'claude';
  const key = () => { try { const k = localStorage.getItem(KEYK) || ''; return OK.test(k) ? k : ''; } catch (e) { return ''; } };
  const url = () => (key() ? BASE + key() : '');
  const masked = () => { const k = key(); return k ? BASE + '•'.repeat(10) + k.slice(-4) : ''; };
  function takeInvite(hash) { // devolve true se o hash era um convite (e já limpa a URL)
    const m = String(hash || '').match(/^#\/?convite=([^&?#]*)/); if (!m) return false;
    const k = decodeURIComponent(m[1] || '').trim();
    try { history.replaceState(null, '', location.pathname + '#conectar'); } catch (e) {}
    if (OK.test(k)) { try { localStorage.setItem(KEYK, k); } catch (e) {} toast('Convite guardado neste aparelho. Agora é só conectar.', 3600); }
    else toast('Este convite não é válido. Peça um novo ao Victor.', 5000, true);
    return true;
  }
  async function copy(text, msg) {
    if (!text) { toast('Abra primeiro o link de convite neste aparelho.', 3600, true); return; }
    let ok = false;
    try { await navigator.clipboard.writeText(text); ok = true; } catch (e) {
      try { const t = document.createElement('textarea'); t.value = text; t.setAttribute('readonly', ''); t.style.position = 'fixed'; t.style.opacity = '0'; document.body.appendChild(t); t.select(); ok = document.execCommand('copy'); t.remove(); } catch (e2) {}
    }
    toast(ok ? msg : 'Não consegui copiar: toque e segure para copiar manualmente.', ok ? 2600 : 4200, !ok);
  }
  const TEST = 'Use o WebDiet: busque estudos recentes (últimos 12 meses) sobre creatina em idosos, escolha o de desenho mais forte, leia o artigo e faça um carrossel científico. Me diga qual estudo escolheu e por quê, e me devolva o link do app e a legenda.';
  const museAsk = () => 'Create a Custom Connector for a new remote MCP server, then connect to it:\nName: WebDiet\nTransport: remote streamable HTTP\nURL: ' + (url() || '<cole aqui o seu endereço>') + '\nAuth: none (the key is already in the URL)';
  const MUSE_B = 'Você é editor do Instagram científico da WebDiet (nutrição e endocrinologia). Leia o artigo que vou colar e escreva, em português do Brasil e sem inventar números, um carrossel em JSON exatamente neste formato (responda só o JSON):\n' +
    '{"tipo":"carrossel","estilo":"ofit","layout":"sobre","swatch":"grafite","formato":"post","capa":{"tag":"Estudo · Revista Ano","headline":"Manchete curta com a *palavra-chave* entre asteriscos (até 75 caracteres)","sub":"Uma linha de apoio (até 110)"},' +
    '"slides":[{"tipo":"texto","tag":"O achado","titulo":"Título (até 70)","corpo":"O que o estudo fez e achou (até 380)"},' +
    '{"tipo":"dado","tag":"Os números","numero":"1,09 kg","rotulo":"O que o número mede (até 80)","barras":[{"rotulo":"Grupo A","valor":12},{"rotulo":"Grupo B","valor":4}],"corpo":"Contexto curto (até 220)"},' +
    '{"tipo":"lista","tag":"Na prática","titulo":"O que muda (até 50)","itens":["3 a 5 itens de até 95 caracteres"]},' +
    '{"tipo":"fonte","tag":"Fonte","titulo":"Fonte e limites","citacao":"Autor et al. Revista. Ano. doi:…","limites":["2 a 4 limitações do estudo"],"cta":"Salve para consultar depois"}]}\n\nArtigo:';
  const code = () => 'claude mcp add --transport http webdiet ' + (url() || '<seu endereço>');
  function setTab(t) {
    tab = t;
    $$('.ctabs button').forEach((b) => b.setAttribute('aria-selected', String(b.dataset.c === t)));
    $$('.cpanel').forEach((p) => { p.hidden = p.dataset.p !== t; });
  }
  function render() {
    const u = url();
    $('#cNeed').hidden = !!u; $('#cHave').hidden = !u; $('#cForget').hidden = !u;
    $('#cUrl').textContent = u ? (shown ? u : masked()) : '';
    $('#cShow').textContent = shown ? 'Ocultar' : 'Mostrar';
    const cl = $('#cClaude'), cu = $('#cCursor');
    if (u) {
      cl.href = 'https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=WebDiet&connectorUrl=' + encodeURIComponent(u);
      cu.href = 'cursor://anysphere.cursor-deeplink/mcp/install?name=webdiet&config=' + encodeURIComponent(btoa(JSON.stringify({ url: u })));
    } else { cl.href = 'https://claude.ai/customize/connectors'; cu.href = '#'; }
    cl.setAttribute('aria-disabled', String(!u)); cu.setAttribute('aria-disabled', String(!u));
    $('#cCode').textContent = u ? 'claude mcp add --transport http webdiet ' + (shown ? u : masked()) : code();
    setTab(tab);
  }
  let wired = false;
  function wire() {
    if (wired) return; wired = true;
    $$('.ctabs button').forEach((b) => { b.onclick = () => setTab(b.dataset.c); });
    $('#cCopy').onclick = () => copy(url(), 'Endereço copiado. Cole na sua IA.');
    $('#cShow').onclick = () => { shown = !shown; render(); };
    $('#cTest').onclick = () => copy(TEST, 'Prompt copiado. Cole numa conversa nova com o WebDiet ligado.');
    $('#cForget').onclick = () => { if (!confirm('Remover o convite deste aparelho? Para voltar, abra o link de convite de novo.')) return; try { localStorage.removeItem(KEYK); } catch (e) {} shown = false; render(); toast('Convite removido deste aparelho', 2400); };
    $('#cClaude').addEventListener('click', (e) => { if (!url()) { e.preventDefault(); toast('Abra primeiro o link de convite neste aparelho.', 3600, true); } });
    $('#cCursor').addEventListener('click', (e) => { if (!url()) { e.preventDefault(); toast('Abra primeiro o link de convite neste aparelho.', 3600, true); } });
    $$('[data-copy]').forEach((b) => { b.onclick = () => {
      const w = b.dataset.copy;
      if (w === 'url') copy(url(), 'Endereço copiado. Agora abra o passo 2.');
      else if (w === 'muse') copy(url() ? museAsk() : '', 'Pedido copiado. Cole numa conversa com o Muse.');
      else if (w === 'muse-b') copy(MUSE_B, 'Prompt copiado. Cole na IA e, embaixo, o artigo.');
      else if (w === 'code') copy(url() ? code() : '', 'Comando copiado.');
    }; });
  }
  return { takeInvite, render: () => { wire(); render(); }, hasKey: () => !!key() };
})();
"""

patch('gerador-ui.js', [
    ("// ------------------------------------------------------------ seletor de tipo (primeira tela) + links diretos\nconst Shell",
     CONN_JS.strip() + "\n\n// ------------------------------------------------------------ seletor de tipo (primeira tela) + links diretos\nconst Shell"),
    ("    $('#picker').hidden = !!t; $('#view-texto').hidden = t !== 'texto';",
     "    $('#picker').hidden = !!t; $('#view-conectar').hidden = t !== 'conectar'; $('#view-texto').hidden = t !== 'texto';"),
    ("    document.title = t ? TITLES[t] + ' · WebDiet posts' : 'WebDiet posts · texto no traço';\n    if (t) { try { localStorage.setItem(LAST, t); } catch (e) {} } else markContinue();",
     "    $('#typeBar').hidden = !t || t === 'conectar';\n    document.title = t === 'conectar' ? 'Conectar com minha IA · WebDiet posts' : t ? TITLES[t] + ' · WebDiet posts' : 'WebDiet posts · texto no traço';\n    if (t === 'conectar') Conn.render(); else if (t) { try { localStorage.setItem(LAST, t); } catch (e) {} } else markContinue();"),
    ("    const rt = WDSpec.parseRoute(location.hash, location.search);\n    if (!rt.hasLink) { show(rt.type); return; }",
     "    if (Conn.takeInvite(location.hash) || /^#\\/?conectar\\b/.test(location.hash || '')) { show('conectar'); return; }\n    const rt = WDSpec.parseRoute(location.hash, location.search);\n    if (!rt.hasLink) { show(rt.type); return; }"),
    ("    $('#homeBtn').onclick = () => go(null);\n    window.addEventListener",
     "    $('#homeBtn').onclick = () => go(null);\n    $('#connCard').onclick = () => go('conectar');\n    window.addEventListener"),
    ("|| 'v1.5';", "|| 'v1.6';"),
])
print('v1.6 conectar aplicado')
