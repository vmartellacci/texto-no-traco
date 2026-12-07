/* Cofre de temas protegidos (v1.6). Código público e genérico: não contém nenhuma cor, fonte, logo ou layout do tema.
   Tudo do tema vive cifrado em pack.js (AES-GCM 256; chave = PBKDF2-SHA256, 310 mil voltas, sal e IV aleatórios) e só
   é aberto aqui, no navegador, com a senha certa. "Lembrar neste aparelho" guarda a CHAVE derivada (nunca a senha). */
(function () {
'use strict';
const KEY = 'tnt.vk.v1', AAD = new TextEncoder().encode('tnt-pack-1');
const NAMES = { viviomed: 'VivioMed' };           // temas protegidos: id → nome mostrado no botão
let pack = null, packP = null, unlocked = false, plugin = null, prompting = null;
const subs = { lock: [], unlock: [] };

const b64d = (s) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u; };
const b64e = (u) => { let s = ''; for (let i = 0; i < u.length; i++) s += String.fromCharCode(u[i]); return btoa(s); };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function loadPack() {
  if (window.__TNT_PACK) return Promise.resolve(window.__TNT_PACK);
  return packP || (packP = new Promise((res, rej) => {
    const s = document.createElement('script'); s.src = 'pack.js'; s.async = true;
    s.onload = () => (window.__TNT_PACK ? res(window.__TNT_PACK) : rej(new Error('pacote ausente')));
    s.onerror = () => { packP = null; rej(new Error('pacote não carregou')); };
    document.head.appendChild(s);
  }));
}
async function deriveKey(pw, pk) {
  const base = await crypto.subtle.importKey('raw', new TextEncoder().encode(pw), 'PBKDF2', false, ['deriveKey']);
  return crypto.subtle.deriveKey({ name: 'PBKDF2', salt: b64d(pk.salt), iterations: pk.it, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['decrypt']);
}
async function openPack(key, pk) {
  const buf = await crypto.subtle.decrypt({ name: 'AES-GCM', iv: b64d(pk.iv), additionalData: AAD }, key, b64d(pk.ct)); // lança erro se a chave estiver errada
  return JSON.parse(new TextDecoder().decode(buf));
}
function whenApp() { return new Promise((res) => { let n = 0; const t = () => { if (window.WD && window.TNT) res(); else if (n++ > 200) res(); else setTimeout(t, 30); }; t(); }); }
async function activate(payload) {
  if (unlocked) return;
  await whenApp();
  for (const f of payload.fonts || []) {
    const face = new FontFace(f.family, b64d(f.data).buffer, { weight: f.weight || '100 900', style: 'normal' });
    await face.load(); document.fonts.add(face);
  }
  (new Function('TNT', 'WD', 'TNTVault', 'assets', payload.js))(window.TNT, window.WD, api, payload.assets || {});
  unlocked = true; plugin = payload;
  subs.unlock.slice().forEach((f) => { try { f(); } catch (e) { console.error(e); } });
}
async function tryKey(key) { const pk = await loadPack(); const payload = await openPack(key, pk); await activate(payload); return true; }

// ---------- chave lembrada (boot)
let ready = Promise.resolve(false);
try {
  const k = localStorage.getItem(KEY);
  if (k) ready = (async () => {
    let pk; try { pk = await loadPack(); } catch (e) { return false; } // pacote fora do ar / sem rede: volta depois, sem apagar a chave lembrada
    try { const key = await crypto.subtle.importKey('raw', b64d(k), 'AES-GCM', false, ['decrypt']); return await tryKey(key); }
    catch (e) { try { localStorage.removeItem(KEY); } catch (_) {} return false; } // só apaga quando a chave não abre o pacote (senha trocada / pacote corrompido)
  })();
} catch (e) {}

// ---------- janela de senha (neutra de propósito: nada da marca aparece antes de destravar)
function injectCss() {
  if (document.getElementById('vaultCss')) return;
  const st = document.createElement('style'); st.id = 'vaultCss';
  st.textContent = '#vaultBox{position:fixed;inset:0;z-index:9999;display:flex;align-items:center;justify-content:center;padding:20px;background:rgba(18,18,18,.72);font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif}'
    + '#vaultBox .vc{width:100%;max-width:360px;background:#1d1d1d;color:#eee;border:1px solid #3a3a3a;border-radius:18px;padding:22px 20px 18px;box-shadow:0 8px 28px rgba(0,0,0,.45)}'
    + '#vaultBox svg{display:block;margin:0 0 10px;color:#bbb}#vaultBox h2{margin:0 0 4px;font:600 22px/1.2 system-ui,sans-serif;letter-spacing:-.01em}'
    + '#vaultBox p{margin:0 0 14px;color:#a8a8a8;font-size:14.5px;line-height:1.4}'
    + '#vaultBox input[type=password]{width:100%;box-sizing:border-box;min-height:50px;border-radius:12px;border:1px solid #555;background:#111;color:#fff;font-size:17px;padding:0 14px}'
    + '#vaultBox input[type=password]:focus{outline:2px solid #ddd;outline-offset:1px}'
    + '#vaultBox label.rm{display:flex;gap:10px;align-items:center;margin:12px 0 4px;font-size:14.5px;color:#ddd;min-height:44px}#vaultBox label.rm input{width:22px;height:22px;accent-color:#ddd}'
    + '#vaultBox small{display:block;color:#8d8d8d;font-size:12.5px;line-height:1.35;margin:0 0 12px}'
    + '#vaultBox .er{min-height:20px;color:#ff9b8f;font-size:14px;margin:4px 0 8px}'
    + '#vaultBox .ac{display:flex;gap:8px}#vaultBox button{flex:1;min-height:50px;border-radius:12px;border:1px solid #555;background:transparent;color:#eee;font:600 16px system-ui,sans-serif;cursor:pointer}'
    + '#vaultBox button.go{background:#eee;color:#111;border-color:#eee}#vaultBox button:disabled{opacity:.55;cursor:default}';
  document.head.appendChild(st);
}
function prompt(id) {
  if (prompting) return prompting.p;
  injectCss();
  const name = NAMES[id] || 'Tema protegido';
  const box = document.createElement('div'); box.id = 'vaultBox'; box.setAttribute('role', 'dialog'); box.setAttribute('aria-modal', 'true'); box.setAttribute('aria-label', 'Senha do tema protegido');
  box.innerHTML = '<form class="vc" autocomplete="off"><svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="4.5" y="10.5" width="15" height="10" rx="2.5"/><path d="M8 10.5V7.5a4 4 0 0 1 8 0v3"/></svg>'
    + '<h2></h2><p>Este tema é protegido. Digite a senha para usar.</p>'
    + '<input type="password" id="vaultPw" aria-label="Senha" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Senha">'
    + '<label class="rm"><input type="checkbox" id="vaultRm"> lembrar neste aparelho</label>'
    + '<small>Guarda só uma chave neste aparelho, não a senha. Dá para bloquear de novo quando quiser.</small>'
    + '<div class="er" id="vaultEr" role="alert" aria-live="polite"></div>'
    + '<div class="ac"><button type="button" id="vaultNo">Cancelar</button><button type="submit" class="go" id="vaultGo">Destravar</button></div></form>';
  box.querySelector('h2').textContent = 'Tema protegido';
  document.body.appendChild(box);
  const pw = box.querySelector('#vaultPw'), rm = box.querySelector('#vaultRm'), er = box.querySelector('#vaultEr'), go = box.querySelector('#vaultGo'), no = box.querySelector('#vaultNo'), fm = box.querySelector('form');
  const prevFocus = document.activeElement; let fails = 0, busy = false;
  const p = new Promise((resolve) => {
    const done = (ok) => { document.removeEventListener('keydown', onKey, true); box.remove(); prompting = null; try { prevFocus && prevFocus.focus && prevFocus.focus(); } catch (e) {} resolve(ok); };
    const onKey = (e) => { if (e.key === 'Escape' && !busy) { e.preventDefault(); done(false); } };
    document.addEventListener('keydown', onKey, true);
    no.onclick = () => { if (!busy) done(false); };
    box.addEventListener('click', (e) => { if (e.target === box && !busy) done(false); });
    fm.addEventListener('submit', async (e) => {
      e.preventDefault(); if (busy || !pw.value) return;
      busy = true; go.disabled = no.disabled = true; go.textContent = 'Verificando…'; er.textContent = '';
      let pk = null, noPack = false;
      try { pk = await loadPack(); } catch (err) { noPack = true; } // pacote não carregou (rede): não é senha errada
      let ok = false;
      if (!noPack) {
        try {
          const key = await deriveKey(pw.value, pk); const payload = await openPack(key, pk);
          if (rm.checked) { try { localStorage.setItem(KEY, b64e(new Uint8Array(await crypto.subtle.exportKey('raw', key)))); } catch (_) {} }
          await activate(payload); ok = true;
        } catch (err) { ok = false; }
      }
      if (ok) { pw.value = ''; done(true); return; }
      fails++; pw.value = ''; await sleep(Math.min(3000, 500 * fails));
      busy = false; go.disabled = no.disabled = false; go.textContent = 'Destravar'; er.textContent = noPack ? 'Não consegui carregar o tema. Verifique a conexão e tente de novo.' : 'Senha incorreta.'; pw.focus();
    });
    setTimeout(() => pw.focus(), 30);
  });
  prompting = { p };
  return p;
}

const api = {
  names: NAMES,
  isLockable: (id) => Object.prototype.hasOwnProperty.call(NAMES, String(id || '')),
  isUnlocked: () => unlocked,
  remembered: () => { try { return !!localStorage.getItem(KEY); } catch (e) { return false; } },
  ready: () => ready,
  // true se o tema pode ser usado agora; pede a senha se precisar
  ensure: async (id) => { if (unlocked) return true; try { if (await ready) return true; } catch (e) {} if (unlocked) return true; return prompt(id); },
  lock: () => { try { localStorage.removeItem(KEY); } catch (e) {} subs.lock.slice().forEach((f) => { try { f(); } catch (e) { console.error(e); } }); setTimeout(() => location.reload(), 600); },
  on: (ev, f) => { if (subs[ev]) subs[ev].push(f); },
  _openPack: openPack, _deriveKey: deriveKey
};
window.TNTVault = api;
})();
