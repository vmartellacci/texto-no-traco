import os, json
from playwright.sync_api import sync_playwright
class Audit:
    def __init__(self, url, outdir, name):
        self.url=url; self.out=outdir; os.makedirs(outdir,exist_ok=True); self.name=name; self.taps=0; self.n=0; self.log=[]; self.errs=[]
    def start(self, pw, storage=True):
        self.br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox','--autoplay-policy=no-user-gesture-required'])
        self.ctx=self.br.new_context(viewport={'width':390,'height':844},device_scale_factor=2,has_touch=True,is_mobile=True)
        self.pg=self.ctx.new_page(); pg=self.pg
        pg.on('pageerror',lambda e:self.errs.append(str(e)))
        pg.on('console',lambda m: self.errs.append('console.error: '+m.text) if m.type=='error' and 'ERR_' not in m.text and 'Failed to load resource' not in m.text else None)
        pg.on('dialog',lambda d:(self.log.append('DIALOG '+d.type+': '+d.message),d.accept()))
        return pg
    def shot(self, label, full=False):
        self.n+=1; f=f'{self.name}-{self.n:02d}-{label}.png'; self.pg.screenshot(path=os.path.join(self.out,f),full_page=full); self.log.append(f'[shot] {f} taps={self.taps}'); return f
    def tap(self, sel, note=''):
        self.taps+=1; self.pg.locator(sel).first.scroll_into_view_if_needed(); self.pg.locator(sel).first.tap(); self.pg.wait_for_timeout(350); self.log.append(f'tap {sel} {note}')
    def type(self, sel, text, note=''):
        self.taps+=1; el=self.pg.locator(sel).first; el.scroll_into_view_if_needed(); el.tap(); el.fill(text); self.pg.wait_for_timeout(400); self.log.append(f'type {sel} {note}')
    def visible_buttons(self):
        return self.pg.evaluate("""()=>[...document.querySelectorAll('button,.btn,.tab,a.btn,label.filebtn')].filter(e=>{const r=e.getBoundingClientRect();const s=getComputedStyle(e);return r.width>0&&r.height>0&&s.visibility!=='hidden'&&r.bottom>0&&r.top<innerHeight}).map(e=>(e.innerText||e.getAttribute('aria-label')||e.id||'').trim().replace(/\\s+/g,' ').slice(0,40))""")
