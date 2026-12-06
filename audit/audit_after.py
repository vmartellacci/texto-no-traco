import sys, json; sys.path.insert(0,'/workspace/texto-no-traco/audit')
from audit_lib import *
URL=sys.argv[1]; OUT=sys.argv[2]
PHOTO='/workspace/texto-no-traco/tests/photo-glp1-cc-by.jpg'; FOOD='/workspace/texto-no-traco/tests/photo-sintetica.jpg'
R={}
with sync_playwright() as pw:
    A=Audit(URL,OUT,'a'); pg=A.start(pw); pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1500); A.shot('picker')
    A.tap('.tcard[data-go=texto]'); A.shot('abre-na-aba-texto')
    A.type('#text','a gente escreve o que o silêncio não dá conta'); A.shot('frase')
    pg.set_input_files('#file2',FOOD); A.taps+=1; pg.wait_for_timeout(1000); A.shot('foto')
    A.tap('#bAuto2'); pg.wait_for_timeout(3000); A.shot('contorno')
    A.tap('#bPng'); pg.wait_for_selector('#sheet.on',timeout=25000); A.shot('png'); A.tap('#sShare') if False else None
    A.taps+=1  # Compartilhar
    R['a_taps_png']=A.taps; A.br.close()
    B=Audit(URL,OUT,'b'); pg=B.start(pw); pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1200)
    B.tap('.tcard[data-go=cartao]'); B.shot('inicio')
    pg.set_input_files('#gFile',PHOTO); B.taps+=1; pg.wait_for_timeout(1500); B.shot('foto')
    B.tap('[data-gnext=texto]'); B.type('#gHead','Treino de força *protege* o músculo'); B.shot('texto')
    B.tap('#gp-texto [data-gnext=NEXT]'); B.tap('#gSwatch [data-v=verde]'); B.tap('#gLay [data-v=sobre]'); B.shot('estilo')
    B.tap('#gExport'); pg.wait_for_selector('#gsheet.on',timeout=30000); B.shot('exportado'); B.taps+=1
    R['b_taps']=B.taps; B.br.close()
    C=Audit(URL,OUT,'c'); pg=C.start(pw); pg.goto(URL,wait_until='networkidle'); pg.wait_for_timeout(1200)
    C.tap('.tcard[data-go=carrossel]'); C.shot('inicio-com-dica')
    C.tap('#gHintEx'); C.shot('exemplo')
    pg.set_input_files('#gFile',PHOTO); C.taps+=1; pg.wait_for_timeout(1500); C.shot('foto')
    C.tap('#gExport'); pg.wait_for_selector('#gsheet.on',timeout=60000); C.shot('exportado'); C.taps+=1
    R['c_taps']=C.taps; C.tap('#gSheetClose'); C.tap('#homeBtn'); C.shot('picker-em-andamento'); C.br.close()
    D=Audit(URL,OUT,'d'); pg=D.start(pw); pg.goto(URL+'#cartao',wait_until='networkidle'); pg.wait_for_timeout(1500)
    pg.evaluate("document.getElementById('gHead')") ; D.tap('#gTabs [data-gtab=texto]'); D.type('#gHead','x'*290); pg.wait_for_timeout(900); D.shot('manchete-longa'); R['d_warn']=pg.inner_text('#gWarn')
    D.br.close()
json.dump(R,open(OUT+'/R.json','w'),indent=1,ensure_ascii=False); print(R)
