#!/usr/bin/env python3
"""Direção de arte das fotos geradas (VivioMed e WebDiet).

Por que existe: o FLUX.2 klein roda com guidance 1, então o prompt negativo
não tem efeito e um pedido curto ("a very strong man wearing a tied shirt")
cai no estilo padrão do modelo: dramático, escuro e estourado. Aqui todo
pedido vira um roteiro de ensaio fotográfico completo (abertura, cena,
composição, lente, luz, cor, realismo), lido da bíblia da marca em
direcao-arte/<marca>.md (bloco ```json). Tudo é dito em positivo.

Sem dependências além de Pillow (que o app já usa) para avaliar a imagem.
Nada aqui chama Draw Things nem Splash: quem gera é o midia_local /
workflows_marcas, que usam `expandir()` e `avaliar_aparencia()`.
"""
import json
import re
from pathlib import Path

PASTA = Path(__file__).resolve().parent / "direcao-arte"
MARCAS = ("viviomed", "webdiet")

# Em positivo, porque com guidance 1 o negativo não funciona.
ANTI_ESTOURO = ("soft natural tonal range with visible detail in the shadows, gentle "
                "contrast, smooth tonal transitions, no HDR look, no heavy sharpening "
                "or clarity effect, no glowing light blobs or lens flare")

_PESSOA = re.compile(r"\b(man|men|woman|women|person|people|doctor|physician|nutritionist|patient|"
                     r"athlete|girl|boy|runner|couple|professional|nurse|trainer|elderly|senior)\b", re.I)
_COMIDA = re.compile(r"\b(bowl|salad|meal|fish|breakfast|fruit|fruits|vegetable|vegetables|plate|dish|soup|"
                     r"tea|coffee|food|rice|beans|oil|yogurt|oats|smoothie|snack)\b", re.I)
_FLAT = re.compile(r"(top[- ]down|flat[- ]?lay|from above|overhead)", re.I)
_AMBIENTE = re.compile(r"\b(office|kitchen|interior|room|clinic|waiting room|living room|studio|hallway)\b", re.I)
_TECH = re.compile(r"\b(tablet|laptop|smartwatch|watch|phone|smartphone|dashboard|computer|notebook|tracker|sensor)\b", re.I)
_ROUPA = re.compile(r"\b(wearing|wears|coat|shirt|sweater|scrubs|blazer|cardigan|jacket|dress|jeans)\b", re.I)
_LUGAR = re.compile(r"\b(office|kitchen|room|clinic|studio|desk|table|counter|outdoors|street|park|gym)\b", re.I)


def carregar_biblia(marca, pasta=None):
    """Lê o bloco json da bíblia da marca. None se não existir ou for inválido."""
    arq = Path(pasta or PASTA) / (str(marca or "").lower() + ".md")
    try:
        texto = arq.read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r"```json\s*(.*?)```", texto, re.S)
    if not m:
        return None
    try:
        cfg = json.loads(m.group(1))
    except ValueError:
        return None
    return cfg if isinstance(cfg, dict) and cfg.get("planos") and cfg.get("marca") else None


def detectar_plano(cena, biblia):
    """Escolhe o plano da bíblia que combina com a cena (retrato, objeto/comida, flatlay, ambiente, tech)."""
    planos = biblia["planos"]
    t = str(cena or "")
    if _FLAT.search(t) and "flatlay" in planos:
        escolha = "flatlay"
    elif _TECH.search(t) and "tech" in planos and not _PESSOA.search(t):
        escolha = "tech"
    elif _PESSOA.search(t) and "retrato" in planos:
        escolha = "retrato"
    elif _COMIDA.search(t):
        escolha = "comida" if "comida" in planos else "objeto"
    elif _AMBIENTE.search(t) and "ambiente" in planos:
        escolha = "ambiente"
    else:
        escolha = "objeto" if "objeto" in planos else "comida"
    if escolha not in planos:
        escolha = "objeto" if "objeto" in planos else ("comida" if "comida" in planos else next(iter(planos)))
    return escolha


def _escolher(lista, variacao, deslocamento):
    return lista[(int(variacao) + deslocamento) % len(lista)] if lista else ""


def expandir(marca, cena, plano=None, variacao=0, biblia=None):
    """Transforma um pedido curto no roteiro de ensaio completo da marca.

    Devolve {prompt, negativo, largura, altura, plano, expandido}.
    Marca sem bíblia (ex.: rabisco) ou prompt já expandido: devolve a cena
    como veio, com expandido=False. Nunca levanta erro por falta de bíblia.
    """
    cena = str(cena or "").strip().rstrip(".,; ")
    marca = str(marca or "").lower()
    cfg = biblia or (carregar_biblia(marca) if marca in MARCAS else None)
    if not cfg:
        return {"prompt": cena, "negativo": "", "largura": None, "altura": None,
                "plano": None, "expandido": False}
    if cfg["abertura"] in cena:  # já passou pelo diretor
        return {"prompt": cena, "negativo": cfg.get("negativo", ""), "largura": None,
                "altura": None, "plano": plano, "expandido": False}

    plano = plano if plano in cfg["planos"] else detectar_plano(cena, cfg)
    p = cfg["planos"][plano]
    v = p.get("variacoes", {})
    partes = [cfg["abertura"], cena]
    # roupa e ambiente só entram quando o pedido não disse nada sobre isso
    if v.get("roupa") and not _ROUPA.search(cena):
        partes.append("wearing " + _escolher(v["roupa"], variacao, 0))
    if v.get("ambiente") and not _LUGAR.search(cena):
        partes.append("setting: " + _escolher(v["ambiente"], variacao, 1))
    if v.get("superficie") and not _LUGAR.search(cena):
        partes.append("on " + _escolher(v["superficie"], variacao, 2))
    if v.get("angulo"):
        partes.append("camera angle: " + _escolher(v["angulo"], variacao, 1))
    if v.get("luz"):
        partes.append("lit by " + _escolher(v["luz"], variacao, 2))
    partes += [p["composicao"], p["lente"], cfg["look"], cfg["realismo"], ANTI_ESTOURO, cfg["fecho"]]
    prompt = ". ".join(x.strip().rstrip(".") for x in partes if x and x.strip()) + "."
    return {"prompt": prompt, "negativo": cfg.get("negativo", ""),
            "largura": p.get("w"), "altura": p.get("h"), "plano": plano, "expandido": True}


# ---------------------------------------------------------------- avaliação
def metricas(caminho):
    """Métricas simples de aparência (só Pillow): brilho, preto estourado,
    contraste de detalhe (crocância) e fração de verde-lima saturado."""
    from PIL import Image, ImageFilter, ImageStat
    im = Image.open(caminho).convert("RGB").resize((272, 340))
    cinza = im.convert("L")
    hist = cinza.histogram()
    total = sum(hist)
    pixels = im.get_flattened_data() if hasattr(im, "get_flattened_data") else im.getdata()
    lima = 0
    for r, g, b in pixels:
        mx, mn = max(r, g, b), min(r, g, b)
        if g > 150 and g >= r * 0.9 and g > b * 1.6 and mx and (mx - mn) / mx > 0.45:
            lima += 1
    st = ImageStat.Stat(cinza)
    return {"media": round(st.mean[0], 1), "desvio": round(st.stddev[0], 1),
            "preto": round(sum(hist[:12]) / total, 3),
            "micro": round(ImageStat.Stat(cinza.filter(ImageFilter.FIND_EDGES)).mean[0], 2),
            "lima": round(lima / (272 * 340), 4)}


def avaliar_aparencia(caminho, marca=None):
    """Reprova o visual "escuro e crocante" e a mancha verde que aparecem com
    prompt pelado. Heurística calibrada em fotos reais do projeto (09/12/2026):
    é um filtro barato, não substitui o olhar de quem aprova a peça."""
    m = metricas(caminho)
    motivos = []
    if m["media"] < 70 and m["micro"] > 8.0:
        motivos.append("escura e crocante (efeito HDR): detalhe demais para pouca luz")
    if m["preto"] > 0.35:
        motivos.append("pretos estourados: mais de um terço da imagem sem detalhe")
    if m["media"] < 80 and m["lima"] > 0.01:
        motivos.append("mancha verde-lima saturada em imagem escura")
    return {"aprovado": not motivos, "motivos": motivos, "metricas": m}


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 3:
        sys.exit("uso: direcao_arte.py MARCA 'cena em inglês' [plano] [variacao]")
    r = expandir(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None,
                 int(sys.argv[4]) if len(sys.argv) > 4 else 0)
    print(json.dumps(r, ensure_ascii=False, indent=2))
