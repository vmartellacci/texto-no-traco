import sys, math, json, time; sys.path.insert(0,'/workspace/texto-no-traco/audit')
from audit_lib import *
URL=sys.argv[1]; OUT=sys.argv[2]
PHOTO='/workspace/texto-no-traco/tests/photo-glp1-cc-by.jpg'; FOOD='/workspace/texto-no-traco/tests/photo-sintetica.jpg'
R={}
def stroke(pg, pts):
    box=pg.locator('#cv').bounding_box()
    pg.mouse.move(box['x']+pts[0][0]*box['width'],box['y']+pts[0][1]*box['height']); pg.mouse.down()
    for p in pts[1:]: pg.mouse.move(box['x']+p[0]*box['width'],box['y']+p[1]*box['height'])
    pg.mouse.up()
def toast(pg): return pg.evaluate("(()=>{const t=document.getElementById('toast');return t.classList.contains('on')?t.textContent:''})()")
with sync_playwright() as pw:
    # ============ (a) Texto no Traço
    A=Audit(URL,OUT,'a'); pg=A.start(pw)
    pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1500)
    A.tap('.tcard[data-go=texto]'); A.shot('texto-vazio')
    # erro: exportar vazio
    A.tap('#bPng'); R['a_export_vazio']=toast(pg); A.shot('exportar-vazio')
    A.tap('#bAuto') if False else None
    # auto-contorno sem foto
    pg.evaluate("document.querySelector('[data-tab=fundo]').click()"); 
    A.tap('#bAuto'); R['a_auto_sem_foto']=toast(pg)+' | '+pg.inner_text('#acNote')[:90]; A.shot('auto-sem-foto')
    A.tap('[data-tab=texto]'); A.type('#text','a gente escreve o que o silêncio não dá conta'); A.shot('frase')
    A.tap('[data-tab=fundo]'); 
    pg.set_input_files('#file',FOOD); A.taps+=1; pg.wait_for_timeout(900); A.shot('foto')
    A.tap('#bAuto'); pg.wait_for_timeout(2500); A.shot('auto-contorno'); R['a_mode_after_auto']=pg.evaluate('__tnt.state.mode')
    # ajuste manual: arrastar a bolinha vermelha (move tudo)
    h=pg.evaluate("__tnt.autoHandleList(__tnt.curAm())"); R['a_handles']=len(h)
    A.tap('[data-tab=estilo]'); A.shot('aba-estilo')
    A.tap('#bPng'); pg.wait_for_selector('#sheet.on',timeout=20000); A.shot('png-sheet'); R['a_png_sheet_note']=pg.inner_text('#sheetNote'); A.tap('#sClose')
    A.tap('[data-tab=animar]'); A.shot('aba-animar')
    pg.evaluate("()=>{const s=document.getElementById('dur');s.value=4;s.dispatchEvent(new Event('input'))}")
    A.tap('#bRec'); pg.wait_for_timeout(1500); A.shot('gravando'); pg.wait_for_selector('#sheet.on',timeout=60000); A.shot('mp4-sheet'); R['a_video']=pg.evaluate("!!document.querySelector('#pv video')")
    A.tap('#sClose')
    # traço rejeitado: modo curva, espiral apertada
    A.tap('[data-tab=fundo]'); A.tap('#bClear'); A.tap('#bClear')
    pts=[(0.5+0.28*(1-t/1.0)*math.cos(t*14), 0.4+0.2*(1-t)*math.sin(t*14)) for t in [i/60 for i in range(61)]]
    stroke(pg,pts); pg.wait_for_timeout(500); R['a_rejected_toast']=toast(pg); R['a_strokes_after_spiral']=pg.evaluate('__tnt.state.strokes.length'); A.shot('traco-rejeitado')
    # sem frase: curva desenhada, sem texto -> exportar
    # trocar de tipo no meio e voltar
    A.tap('#typeBar [data-type=cartao]'); A.tap('#typeBar [data-type=texto]'); pg.wait_for_timeout(800); A.shot('voltou-texto'); R['a_text_kept']=pg.evaluate('__tnt.state.text')
    R['a_taps']=A.taps; R['a_errs']=A.errs; open(OUT+'/a.log','w').write('\n'.join(A.log)); A.br.close()
    # ============ (b) Cartão
    B=Audit(URL,OUT,'b'); pg=B.start(pw)
    pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1500)
    B.tap('.tcard[data-go=cartao]'); B.shot('inicio')
    B.tap('#gExport'); pg.wait_for_selector('#gsheet.on',timeout=30000); B.shot('exportar-sem-nada'); R['b_export_placeholder_ok']=True; B.tap('#gSheetClose')
    # busca que falha
    pg.route('**/api.openverse.org/**',lambda r:r.abort()); pg.route('**/commons.wikimedia.org/**',lambda r:r.abort())
    B.type('#gQ','woman lifting weights gym'); B.tap('#gBuscar'); pg.wait_for_timeout(2500); R['b_failed_search']=pg.inner_text('#gBuscaSt'); B.shot('busca-falhou')
    pg.unroute('**/api.openverse.org/**'); pg.unroute('**/commons.wikimedia.org/**')
    B.tap('#gBuscar'); pg.wait_for_timeout(9000); R['b_search']=pg.inner_text('#gBuscaSt'); B.shot('busca-ok')
    n=pg.locator('#gRes figure').count(); R['b_results']=n
    if n: B.tap('#gRes figure:nth-child(1)'); pg.wait_for_timeout(5000); B.shot('foto-da-busca'); R['b_cred']=pg.input_value('#gCred')
    else: pg.set_input_files('#gFile',PHOTO); B.taps+=1
    B.tap('#gTabs [data-gtab=texto]'); B.shot('aba-texto')
    B.type('#gHead','Treino de força *protege* músculo '+'durante o tratamento com tirzepatida e semaglutida em adultos com obesidade '*3); B.shot('manchete-longa'); R['b_long_warn']=pg.inner_text('#gWarn')
    B.type('#gHead','Treino de força *protege* o músculo'); 
    B.tap('#gTabs [data-gtab=estilo]'); B.shot('aba-estilo'); B.tap('#gSwatch [data-v=verde]'); B.tap('#gLay [data-v=sobre]'); B.shot('verde-sobre')
    B.tap('#gExport'); pg.wait_for_selector('#gsheet.on',timeout=30000); B.shot('exportado'); B.tap('#gSheetClose')
    pg.reload(); pg.wait_for_timeout(2500); B.shot('reload'); R['b_reload_headline']=pg.evaluate("TNTGen.state().spec.capa.headline"); R['b_reload_photo']=pg.evaluate("TNTGen.state().hasPhoto")
    R['b_taps']=B.taps; R['b_errs']=B.errs; open(OUT+'/b.log','w').write('\n'.join(B.log)); B.br.close()
    # ============ (c) Carrossel
    C=Audit(URL,OUT,'c'); pg=C.start(pw)
    pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1500)
    C.tap('.tcard[data-go=carrossel]'); C.shot('inicio')
    C.tap('#gTabs [data-gtab=slides]'); C.shot('slides-tab')
    C.tap('#gExample'); C.shot('exemplo'); 
    pg.set_input_files('#gFile',PHOTO); C.taps+=1; pg.wait_for_timeout(1200)
    R['c_slide1_open_by_default']=pg.evaluate("document.querySelector('#gSlides .gsl').classList.contains('open')"); C.shot('editar-slide1')
    C.type('#gSlides .gsl:nth-child(1) label:nth-child(2) textarea','Mesma perda de peso. *Menos* massa magra perdida (editado)'); C.shot('slide1-editado')
    C.tap('[data-gadd=lista]'); C.shot('slide-adicionado'); R['c_slides_after_add']=pg.evaluate("TNTGen.state().spec.slides.length")
    C.tap('#gSlides .gsl:last-child [data-a=rm]'); C.shot('removido'); R['c_slides_after_rm']=pg.evaluate("TNTGen.state().spec.slides.length")
    C.tap('#gExport'); pg.wait_for_selector('#gsheet.on',timeout=60000); C.shot('exportado'); C.tap('#gSheetClose')
    C.tap('#homeBtn'); C.shot('inicio-com-projetos')
    R['c_taps']=C.taps; R['c_errs']=C.errs; open(OUT+'/c.log','w').write('\n'.join(C.log)); C.br.close()
    # ============ (d) Navegação / usuário recorrente
    D=Audit(URL,OUT,'d'); pg=D.start(pw)
    pg.goto(URL+'#carrossel',wait_until='networkidle'); pg.wait_for_timeout(1500); D.shot('hash-carrossel')
    pg.goto(URL+'#xyz'); pg.wait_for_timeout(800); R['d_bad_hash_picker']=pg.is_visible('#picker')
    pg.goto(URL+'#cartao'); pg.wait_for_timeout(1500); D.tap('#gTabs [data-gtab=texto]'); D.type('#gHead','Projeto em andamento'); pg.wait_for_timeout(500)
    pg.goto(URL); pg.wait_for_timeout(1500); D.shot('retorno'); R['d_cont_badges']=pg.evaluate("[...document.querySelectorAll('.tcard .cont')].map(x=>x.hidden)")
    D.tap('#homeBtn') if pg.is_visible('#homeBtn') else None
    D.tap('.tcard[data-go=cartao]'); pg.wait_for_timeout(1000); R['d_resume']=pg.evaluate("TNTGen.state().spec.capa.headline")
    pg.evaluate("localStorage.clear()"); pg.reload(); pg.wait_for_timeout(1500); D.shot('storage-limpo'); R['d_after_clear_picker']=pg.is_visible('#picker')
    pg.goto(URL+'#texto'); pg.wait_for_timeout(1500); R['d_after_clear_texto_theme']=pg.evaluate('__tnt.state.theme')
    D.tap('#typeBar [data-type=carrossel]'); D.tap('#typeBar [data-type=texto]'); D.tap('#typeBar [data-type=cartao]'); D.shot('voltar-avancar')
    pg.go_back(); pg.wait_for_timeout(600); R['d_back_type']=pg.evaluate('TNTShell.current()')
    R['d_errs']=D.errs; D.br.close()
json.dump(R,open(OUT+'/R.json','w'),ensure_ascii=False,indent=1); print(json.dumps(R,ensure_ascii=False,indent=1))
