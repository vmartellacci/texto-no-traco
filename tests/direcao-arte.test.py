#!/usr/bin/env python3
"""Direção de arte: expansão de prompt por marca, filtro de aparência e ligação com a geração.
python3 tests/direcao-arte.test.py  (não chama Draw Things nem Splash)"""
import base64, importlib.util, io, random, sys, tempfile
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import direcao_arte as d  # noqa: E402

spec = importlib.util.spec_from_file_location("midia", ROOT / "midia_local.py")
midia = importlib.util.module_from_spec(spec); spec.loader.exec_module(midia)

n = 0
def ok(cond, msg):
    global n
    assert cond, msg
    n += 1

def png_b64(img):
    b = io.BytesIO(); img.save(b, "PNG"); return base64.b64encode(b.getvalue()).decode()

# ---- bíblias
vm, wd = d.carregar_biblia("viviomed"), d.carregar_biblia("webdiet")
ok(vm and wd and vm["marca"] == "viviomed" and wd["marca"] == "webdiet", "bíblias VivioMed e WebDiet carregam")
ok(d.carregar_biblia("rabisco") is None and d.carregar_biblia("../x") is None, "marca sem bíblia vira None, sem erro")

# ---- o caso real: prompt pelado que gerou a imagem escura e crocante
cru = "a very strong man wearing a tied shirt and a jeans."
r = d.expandir("viviomed", cru)
ok(r["expandido"] and r["plano"] == "retrato", "pedido curto vira retrato dirigido")
for trecho in ("Canon EOS R5", "85mm", "side window light", "natural skin texture", "no HDR look",
               "turned off", "lower third", "a very strong man wearing a tied shirt and a jeans"):
    ok(trecho in r["prompt"], "prompt expandido leva: " + trecho)
ok("accent light" not in r["prompt"], "acento lima é objeto, nunca 'luz de acento' (virava mancha verde)")
ok(r["prompt"].count("wearing") == 1, "roupa do pedido não é duplicada pela variação")
ok(len(r["prompt"].split()) > 90, "roteiro completo, não uma frase")

# ---- marca muda a cara; mesma cena, outra identidade
w = d.expandir("webdiet", cru)
ok("cream" in w["prompt"] and "charcoal" not in w["prompt"] and "#C6F432" not in w["prompt"], "WebDiet é clara e quente, sem a paleta VivioMed")
ok("charcoal" in r["prompt"] and "cream" not in r["prompt"], "VivioMed é grafite, sem a paleta WebDiet")

# ---- idempotência e variação
ok(d.expandir("viviomed", r["prompt"])["expandido"] is False, "prompt já dirigido não é expandido duas vezes")
ok(d.expandir("viviomed", "a doctor holding a tablet", variacao=0)["prompt"] !=
   d.expandir("viviomed", "a doctor holding a tablet", variacao=1)["prompt"], "variação troca luz/ângulo entre telas")

# ---- detecção de plano
ok(d.expandir("webdiet", "colorful vegetable bowl")["plano"] == "comida", "comida na WebDiet")
ok(d.expandir("viviomed", "glp-1 injection pen on a table")["plano"] == "objeto", "objeto na VivioMed")
ok(d.expandir("viviomed", "top-down flat lay of a shaker and shoes")["plano"] == "flatlay", "flat lay")
ok(d.expandir("viviomed", "a tablet on a desk")["plano"] == "tech", "tecnologia")
ok(d.expandir("webdiet", "a bright kitchen")["plano"] == "ambiente", "ambiente")
ok(d.expandir("viviomed", "a runner", plano="objeto")["plano"] == "objeto", "plano explícito vale")

# ---- sem bíblia: devolve como veio
ok(d.expandir("rabisco", "uma vela")["expandido"] is False and d.expandir("rabisco", "uma vela")["prompt"] == "uma vela", "rabisco não é tocado")

# ---- filtro de aparência (imagens sintéticas)
crocante = Image.new("L", (544, 680))
random.seed(1)
crocante.putdata([random.choice((10, 100)) for _ in range(544 * 680)])
suave_escura = Image.linear_gradient("L").resize((544, 680)).point(lambda v: 18 + v // 8)
clara = Image.linear_gradient("L").resize((544, 680)).point(lambda v: 90 + v // 2)
tmp = Path(tempfile.mkdtemp())
for nome, im in (("crocante", crocante), ("suave", suave_escura), ("clara", clara)):
    im.convert("RGB").save(tmp / (nome + ".png"))
ok(not d.avaliar_aparencia(tmp / "crocante.png")["aprovado"], "escura e crocante é reprovada")
ok(d.avaliar_aparencia(tmp / "suave.png")["aprovado"], "foto escura suave (estilo VivioMed) passa")
ok(d.avaliar_aparencia(tmp / "clara.png")["aprovado"], "foto clara passa")
verde = Image.new("RGB", (544, 680), (25, 25, 28))
for x in range(150, 330):
    for y in range(150, 330):
        verde.putpixel((x, y), (130, 220, 60))
verde.save(tmp / "verde.png")
ok(any("verde" in m for m in d.avaliar_aparencia(tmp / "verde.png")["motivos"]), "mancha verde-lima em imagem escura é reprovada")

# ---- ligação com a geração (sem Draw Things: post_fn falso)
def fabrica(imagem):
    chamadas = []
    def post(payload):
        chamadas.append(payload)
        return {"images": [png_b64(imagem)]}
    return post, chamadas

post, ch = fabrica(clara.convert("RGB"))
img = midia.gerar_imagem_local(cru, "post", seed=7, post_fn=post, saida_dir=tmp)
ok(len(ch) == 1 and "Canon EOS R5" in ch[0]["prompt"] and ch[0]["steps"] == 8 and ch[0]["guidance_scale"] == 1,
   "geração padrão envia prompt dirigido com o ajuste do FLUX")
ok(img["marca"] == "viviomed" and img["plano"] == "retrato" and img["aparencia"]["aprovado"], "resultado informa marca, plano e aparência")

post, ch = fabrica(clara.convert("RGB"))
midia.gerar_imagem_local(cru, "post", seed=7, post_fn=post, saida_dir=tmp, marca="webdiet")
ok("cream" in ch[0]["prompt"], "marca webdiet chega ao prompt")

post, ch = fabrica(crocante.convert("RGB"))
img = midia.gerar_imagem_local(cru, "post", seed=7, post_fn=post, saida_dir=tmp)
ok(len(ch) == 3 and len({c["seed"] for c in ch}) == 3 and len({c["prompt"] for c in ch}) == 3,
   "imagem reprovada gera de novo com outra seed e outra variação, no máximo 3 vezes")

post, ch = fabrica(crocante.convert("RGB"))
midia.gerar_imagem_local("uma vela", "post", seed=7, post_fn=post, saida_dir=tmp, marca="rabisco")
ok(len(ch) == 1, "rabisco não passa pelo filtro de aparência")

print("direcao-arte tests OK (%d checagens)" % n)
