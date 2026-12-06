// v1.7: cofre de temas protegidos (vault.js) — chave lembrada e erro de senha. node tests/vault.test.js
// Roda o vault.js num contexto isolado (vm) com DOM mínimo; o pacote cifrado é gerado aqui
// com PBKDF2/AES-GCM de verdade (iteração baixa só para o teste ser rápido — o vault lê pk.it do pacote).
const assert = require('assert');
const fs = require('node:fs');
const vm = require('node:vm');
const { webcrypto } = require('node:crypto');
const SRC = fs.readFileSync(__dirname + '/../vault.js', 'utf8');
let n = 0; const ok = (c, m) => { assert(c, m); n++; };
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const enc = new TextEncoder();
const b64 = (u) => Buffer.from(u).toString('base64');

async function makePack(password, it) {
  const salt = webcrypto.getRandomValues(new Uint8Array(16));
  const iv = webcrypto.getRandomValues(new Uint8Array(12));
  const base = await webcrypto.subtle.importKey('raw', enc.encode(password), 'PBKDF2', false, ['deriveKey']);
  const key = await webcrypto.subtle.deriveKey({ name: 'PBKDF2', salt, iterations: it, hash: 'SHA-256' }, base, { name: 'AES-GCM', length: 256 }, true, ['decrypt', 'encrypt']); // 'encrypt' só para montar o pacote do teste
  const ct = await webcrypto.subtle.encrypt({ name: 'AES-GCM', iv, additionalData: enc.encode('tnt-pack-1') }, key, enc.encode(JSON.stringify({ js: '', fonts: [], assets: {} })));
  return { pack: { v: 1, kdf: 'PBKDF2-SHA256', it, salt: b64(salt), iv: b64(iv), ct: b64(new Uint8Array(ct)) }, key };
}
async function exportKeyB64(key) { return b64(new Uint8Array(await webcrypto.subtle.exportKey('raw', key))); }

class El {
  constructor(tag) { this.tagName = tag; this.children = {}; this.handlers = {}; this.style = {}; this.value = ''; this.checked = false; this.textContent = ''; this.disabled = false; }
  setAttribute() {}
  appendChild(c) { return c; }
  addEventListener(t, f) { (this.handlers[t] = this.handlers[t] || []).push(f); }
  removeEventListener() {}
  querySelector(sel) { if (!this.children[sel]) this.children[sel] = new El(sel); return this.children[sel]; }
  remove() {}
  focus() {}
  click() { if (this.onclick) this.onclick(); }
}
function makeEnv({ pack, storedKey, scriptFail }) {
  const store = new Map(); if (storedKey) store.set('tnt.vk.v1', storedKey);
  const ls = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  let lastBox = null;
  const sb = {
    console, setTimeout, clearTimeout, TextEncoder, TextDecoder, atob, btoa,
    crypto: webcrypto, WD: {}, TNT: {}, localStorage: ls,
    document: {
      getElementById: () => null,
      createElement: (tag) => new El(tag),
      head: { appendChild: (el) => { if (el.tagName === 'script' && scriptFail) setTimeout(() => el.onerror && el.onerror(), 0); return el; } },
      body: { appendChild: (el) => { lastBox = el; return el; } },
      addEventListener() {}, removeEventListener() {},
    },
  };
  sb.window = sb;
  if (pack) sb.__TNT_PACK = pack;
  vm.createContext(sb);
  vm.runInContext(SRC, sb, { filename: 'vault.js' });
  return { api: sb.TNTVault, ls, store, get box() { return lastBox; } };
}

(async () => {
  const { pack, key } = await makePack('senha-certa', 1000);
  const goodKey = await exportKeyB64(key);
  const badKey = b64(webcrypto.getRandomValues(new Uint8Array(32)));

  // boot: pacote fora do ar não apaga a chave lembrada
  let e = makeEnv({ pack: null, storedKey: goodKey, scriptFail: true });
  ok((await e.api.ready()) === false, 'boot sem pacote: não destrava');
  ok(e.ls.getItem('tnt.vk.v1') === goodKey, 'boot sem pacote: chave lembrada preservada');
  ok(e.api.isUnlocked() === false, 'boot sem pacote: segue trancado');

  // boot: chave lembrada errada é descartada
  e = makeEnv({ pack, storedKey: badKey });
  ok((await e.api.ready()) === false, 'boot com chave errada: não destrava');
  ok(e.ls.getItem('tnt.vk.v1') === null, 'boot com chave errada: chave descartada');

  // boot: chave lembrada certa destrava sem senha
  e = makeEnv({ pack, storedKey: goodKey });
  ok((await e.api.ready()) === true, 'boot com chave certa: destrava');
  ok(e.api.isUnlocked() === true, 'boot com chave certa: isUnlocked');
  ok(e.api.remembered() === true, 'boot com chave certa: remembered');

  // prompt: senha errada diz "Senha incorreta." (e não destrava)
  e = makeEnv({ pack });
  const p1 = e.api.ensure('viviomed');
  await sleep(50);
  const box1 = e.box; ok(!!box1, 'prompt abriu');
  box1.querySelector('#vaultPw').value = 'senha-errada';
  box1.querySelector('form').handlers.submit[0]({ preventDefault() {} });
  await sleep(1200); // deriveKey + backoff de 500 ms
  ok(box1.querySelector('#vaultEr').textContent === 'Senha incorreta.', 'senha errada: mensagem certa, sem confundir com falha de rede');
  ok(e.api.isUnlocked() === false, 'senha errada: segue trancado');
  box1.querySelector('#vaultNo').click();
  ok((await p1) === false, 'cancelar depois da senha errada resolve false');

  // prompt: pacote fora do ar não diz "Senha incorreta."
  e = makeEnv({ pack: null, scriptFail: true });
  const p2 = e.api.ensure('viviomed');
  await sleep(50);
  const box2 = e.box; ok(!!box2, 'prompt abriu sem pacote');
  box2.querySelector('#vaultPw').value = 'qualquer';
  box2.querySelector('form').handlers.submit[0]({ preventDefault() {} });
  await sleep(1200);
  ok(box2.querySelector('#vaultEr').textContent === 'Não consegui carregar o tema. Verifique a conexão e tente de novo.', 'sem pacote: mensagem de rede, não de senha');
  box2.querySelector('#vaultNo').click();
  ok((await p2) === false, 'cancelar sem pacote resolve false');

  // prompt: senha certa destrava
  e = makeEnv({ pack });
  const p3 = e.api.ensure('viviomed');
  await sleep(50);
  const box3 = e.box;
  box3.querySelector('#vaultPw').value = 'senha-certa';
  box3.querySelector('form').handlers.submit[0]({ preventDefault() {} });
  ok((await p3) === true, 'senha certa: destrava');
  ok(e.api.isUnlocked() === true, 'senha certa: isUnlocked');

  console.log('vault tests OK (' + n + ' checks)');
})().catch((err) => { console.error(err); process.exit(1); });
