import sys,json
from playwright.sync_api import sync_playwright
import base64
IMG='data:image/jpeg;base64,'+base64.b64encode(open('/workspace/texto-no-traco/tests/photo-glp1-cc-by.jpg','rb').read()).decode()
LONG='Treino de força protege músculo durante o tratamento com tirzepatida e semaglutida em adultos com obesidade '*3
with sync_playwright() as pw:
    br=pw.chromium.launch(executable_path='/usr/bin/google-chrome',headless=True,args=['--no-sandbox']); pg=br.new_page()
    errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('file:///workspace/texto-no-traco/index.html#cartao'); pg.wait_for_timeout(1500)
    res=pg.evaluate("""async ([LONG,IMG])=>{
      const out=[]; await WD.loadFonts();
      for (const layout of ['cartao','sobre','faixa','tipografico']) for (const fmt of ['post','story']) for (const hasPhoto of [true,false]) {
        let photo=null; if(hasPhoto){ photo=await WD.loadImage(IMG); }
        for (const [name,head] of [['long',LONG],['huge',LONG.repeat(3)],['word','Supercalifragilisticexpialidocious'.repeat(3)],['empty','']]) {
          const spec={estilo:'ofit',layout,swatch:'grafite',formato:fmt,handle:'@webdiet.com.br',capa:{tag:'Estudo longo '.repeat(6),headline:head,sub:LONG,rodape:'x'},slides:[]};
          try{ await WD.renderSlide(spec,photo,Object.assign({tipo:'capa'},spec.capa),0,1); out.push([layout,fmt,hasPhoto,name,'ok']); }catch(e){ out.push([layout,fmt,hasPhoto,name,'ERR '+e.message]); }
        }}
      const L='palavra '.repeat(200);
      const sl=[{tipo:'texto',tag:'t',titulo:L.slice(0,300),corpo:L,foto:true},{tipo:'dado',tag:'d',numero:'123456789012 kg',rotulo:L.slice(0,300),barras:Array.from({length:12},(_,i)=>({rotulo:'Rótulo longo '.repeat(5),valor:i+1,texto:'−'+i+' kg'})),tabela:{cols:['a','b'],linhas:Array.from({length:30},(_,i)=>['linha '+i,'1','2'])},corpo:L},{tipo:'lista',tag:'l',titulo:L.slice(0,200),itens:Array.from({length:20},()=>L.slice(0,200))},{tipo:'fonte',tag:'f',titulo:L.slice(0,200),citacao:L,limites:Array.from({length:15},()=>L.slice(0,120)),cta:L.slice(0,200)},{tipo:'texto'},{tipo:'dado'},{tipo:'lista'},{tipo:'fonte'},{tipo:'xyz'}];
      const spec={estilo:'ofit',layout:'sobre',swatch:'grafite',miolo:'claro',formato:'post',handle:'@a',capa:{headline:'x'},slides:sl};
      for (let i=0;i<sl.length;i++){ for (const miolo of ['claro','escuro']){ spec.miolo=miolo; try{ await WD.renderSlide(spec,null,sl[i],i+1,sl.length+1); out.push(['interior',sl[i].tipo,miolo,'ok']);}catch(e){out.push(['interior',sl[i].tipo,miolo,'ERR '+e.message]);} } }
      return out;}""",[LONG,IMG])
    bad=[r for r in res if 'ERR' in str(r[-1])]
    print(len(res),'cases;',len(bad),'errors'); [print(b) for b in bad]; print(errs[:3]); br.close()
