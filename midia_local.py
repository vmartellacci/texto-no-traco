#!/usr/bin/env python3
"""Mídia local da VivioMed: foto editorial pontuada, imagem gerada no
Draw Things e Reels com movimento delicado.

Camadas honestas:
1. Foto de banco pontuada pelo gosto VivioMed (close editorial do objeto,
   fundo limpo, luz premium, respiro para texto, licença utilizável em
   marca comercial). Openverse sem chave; Pexels/Unsplash/Pixabay só se a
   chave estiver no ambiente (PEXELS_API_KEY, UNSPLASH_ACCESS_KEY,
   PIXABAY_API_KEY). Nada de chave inventada.
2. Imagem gerada no Draw Things pela API HTTP local (FLUX.2 klein no Mac
   do Victor). Se o app/API não estiver ligado, erro honesto com o passo
   para ligar; quem chama faz fallback para foto de banco.
3. Reels vertical 1080x1920: push-in lento contínuo, pan suave, texto em
   PNG transparente com fonte real (ffmpeg sem drawtext), texto subindo
   com fade separado da foto, crossfade entre telas, leitura generosa,
   sem música (ele põe a faixa no Instagram).

Só biblioteca padrão + ffmpeg + Pillow (já usado no Mac dele).
"""
import base64
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from pathlib import Path

UA = "VivioMedLocal/1.0 (app local no Mac do Victor; midia a pedido dele)"
SAIDAS = Path(os.environ.get("VIVIOMED_SAIDAS") or (Path.home() / "IA-Local" / "saidas"))
DRAWTHINGS_URL = os.environ.get("DRAWTHINGS_URL", "http://127.0.0.1:7860")

DRAWTHINGS_PASSO = (
    "Para ligar a geração local: abra o Draw Things, deixe o FLUX.2 klein "
    "selecionado e ligue Settings → Advanced → API Server, com Protocol "
    "HTTP (não gRPC), Port 7860, IP 127.0.0.1 (localhost) e Server Online "
    "verde. É um passo único; depois o agente gera sozinho."
)


def _fetch_json(url, headers=None, timeout=20):
    req = urllib.request.Request(
        url, headers={"User-Agent": UA, "Accept": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(3_000_000).decode("utf-8", "ignore"))


def _norm(s):
    s = unicodedata.normalize("NFD", str(s or "").lower())
    return "".join(c for c in s if not unicodedata.combining(c))


# ------------------------------------------------------------ gosto VivioMed
# Sinais do gosto dele: editorial, objeto em close, fundo limpo, premium.
_BOM = {
    "close up": 8, "close-up": 8, "macro": 7, "editorial": 8, "studio": 6,
    "minimal": 6, "minimalist": 6, "dark background": 8, "black background": 8,
    "shallow depth": 7, "bokeh": 5, "premium": 5, "dramatic light": 6,
    "moody": 8, "night": 6, "lamp": 4, "candle": 4, "clean background": 7, "isolated": 4, "detail": 4,
}
# O que ele rejeita: gente genérica sorrindo, amador, poluído, gráfico.
_RUIM = {
    "smiling": 14, "happy people": 14, "group of people": 12, "crowd": 12,
    "street": 8, "selfie": 16, "illustration": 16, "cartoon": 18,
    "clipart": 18, "logo": 16, "watermark": 20, "screenshot": 18,
    "chart": 14, "diagram": 14, "infographic": 16, "collage": 14,
    "text": 8, "poster": 10, "meme": 20, "blurry": 10, "amateur": 12,
    "geology": 25, "fault vein": 25, "rock": 12, "mineral": 18,
    "fossil": 18, "colorful": 10, "bookshelf": 10, "real estate": 18,
    "apartment": 12, "hotel room": 12, "living room": 10, "kitchen": 10, "microscope slide": 12,
}
_LICENCA_BOA = {"CC0": 10, "PDM": 10, "PUBLIC DOMAIN": 10, "BY": 6, "BY-SA": 3}
_BANCO_BOM = {"pexels": 8, "unsplash": 8, "pixabay": 6, "openverse": 0}


def pontuar_foto(foto, consulta=""):
    """Nota 0-100 pelo gosto VivioMed. Devolve (nota, motivos)."""
    motivos = []
    nota = 0.0
    largura = int(foto.get("largura") or 0)
    altura = int(foto.get("altura") or 0)
    mp = (largura * altura) / 1_000_000 if largura and altura else 0
    # Resolução: capa precisa aguentar 1080x1350/1920 sem desmanchar.
    if mp >= 8:
        nota += 28; motivos.append("resolução alta")
    elif mp >= 3:
        nota += 22; motivos.append("resolução boa")
    elif mp >= 1.2:
        nota += 14
    elif mp > 0:
        nota += 5; motivos.append("resolução baixa")
    if largura and largura < 900:
        nota -= 10; motivos.append("estreita para capa")
    # Orientação: post 4:5, story/reels 9:16. Panorâmica perde.
    if largura and altura:
        razao = altura / largura
        if razao >= 1.1:
            nota += 14; motivos.append("vertical, encaixa em post/story")
        elif razao >= 0.75:
            nota += 9
        elif razao >= 0.55:
            nota += 3
        else:
            nota -= 8; motivos.append("panorâmica demais")
    titulo = _norm(foto.get("titulo"))
    termos = re.findall(r"[a-z]{3,}", _norm(consulta))
    titulo_termos = set(re.findall(r"[a-z]{3,}", titulo))
    sinonimos = {"injection": {"insulin"}, "pen": {"insulin"}, "weight": {"scale"},
                 "sleep": {"bed", "pillow", "night"}, "muscle": {"dumbbell", "gym"}}
    acertos = {t for t in termos if t in titulo_termos or (sinonimos.get(t, set()) & titulo_termos)}
    if termos:
        nota += min(18, 18 * len(acertos) / max(1, len(set(termos))))
        # O assunto são as duas primeiras palavras da cena; sem elas, a
        # foto pode ser linda e ainda assim ser de outra coisa.
        assunto = termos[:2]
        if assunto and all(t in acertos for t in assunto):
            nota += 14; motivos.append("assunto certo no título")
        elif assunto and not any(t in acertos for t in assunto):
            nota -= 16; motivos.append("assunto não aparece no título")
        if acertos:
            motivos.append("título fala da cena")
    for sinal, peso in _BOM.items():
        if sinal in titulo:
            nota += peso; motivos.append(sinal)
    for sinal, peso in _RUIM.items():
        if sinal in titulo:
            nota -= peso; motivos.append("evitar: " + sinal)
    licenca = str(foto.get("licenca") or "").upper().replace("CC ", "").strip()
    if "NC" in licenca or "ND" in licenca:
        nota -= 35; motivos.append("licença não comercial/sem derivação, não serve para a marca")
    elif licenca in _LICENCA_BOA:
        nota += _LICENCA_BOA[licenca]; motivos.append("licença " + licenca)
    banco = _norm(foto.get("banco") or foto.get("fonte_banco"))
    nota += _BANCO_BOM.get(banco, 0)
    if banco in ("pexels", "unsplash", "pixabay"):
        motivos.append("banco editorial " + banco)
    return max(0, min(100, round(nota))), motivos[:9]


def escolher_fotos(fotos, consulta="", quantas=3):
    """Pontua, ordena e devolve fotos distintas (URL e título), melhores primeiro."""
    vistas_url, vistas_titulo, pontuadas = set(), set(), []
    for foto in fotos or []:
        url = foto.get("url") or ""
        if not url.startswith("http") or url in vistas_url:
            continue
        vistas_url.add(url)
        nota, motivos = pontuar_foto(foto, consulta)
        pontuadas.append({**foto, "nota": nota, "motivos": motivos})
    pontuadas.sort(key=lambda f: f["nota"], reverse=True)
    escolhidas = []
    for foto in pontuadas:
        chave = re.sub(r"\s*\(\d+\)\s*$", "", _norm(foto.get("titulo")).strip())[:60]
        if chave and chave in vistas_titulo:
            continue
        vistas_titulo.add(chave)
        escolhidas.append(foto)
        if len(escolhidas) >= quantas:
            break
    return escolhidas


# ------------------------------------------------------------ bancos de foto
def _fotos_openverse(consulta):
    palavras = consulta.split()
    tentativas = [consulta]
    if len(palavras) > 4:
        tentativas.append(" ".join(palavras[:4]))
    if len(palavras) > 2:
        tentativas.append(" ".join(palavras[:2]))
    coletadas = []
    for tentativa in tentativas:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
            "q": tentativa, "page_size": 20, "license_type": "commercial,modification",
            "fields": "title,url,foreign_landing_url,license,license_url,width,height,creator",
        })
        payload = None
        ultimo = None
        for _ in range(2):
            try:
                payload = _fetch_json(url, timeout=25)
                break
            except Exception as e:
                ultimo = e
        if payload is None:
            raise RuntimeError(f"Openverse não respondeu ({ultimo})")
        termos = {t for t in re.findall(r"[a-z]{3,}", tentativa.lower())}
        relevantes = [r for r in payload.get("results") or []
                      if termos & set(re.findall(r"[a-z]{3,}", (r.get("title") or "").lower()))]
        if not relevantes and len(tentativa.split()) <= 2:
            relevantes = payload.get("results") or []
        if relevantes:
            coletadas.extend([{
                "titulo": r.get("title") or "Foto sem título", "url": r.get("url") or "",
                "origem": r.get("foreign_landing_url") or "",
                "licenca": (r.get("license") or "").upper(),
                "licenca_url": r.get("license_url") or "", "autor": r.get("creator") or "",
                "largura": r.get("width") or 0, "altura": r.get("height") or 0,
                "banco": "openverse",
            } for r in relevantes])
    return coletadas


def _fotos_pexels(consulta, chave):
    url = "https://api.pexels.com/v1/search?" + urllib.parse.urlencode(
        {"query": consulta, "per_page": 15, "orientation": "portrait"})
    payload = _fetch_json(url, headers={"Authorization": chave})
    return [{
        "titulo": p.get("alt") or "Foto Pexels", "url": (p.get("src") or {}).get("large2x") or (p.get("src") or {}).get("original") or "",
        "origem": p.get("url") or "", "licenca": "Pexels", "autor": p.get("photographer") or "",
        "largura": p.get("width") or 0, "altura": p.get("height") or 0, "banco": "pexels",
    } for p in payload.get("photos") or []]


def _fotos_unsplash(consulta, chave):
    url = "https://api.unsplash.com/search/photos?" + urllib.parse.urlencode(
        {"query": consulta, "per_page": 15, "orientation": "portrait"})
    payload = _fetch_json(url, headers={"Authorization": "Client-ID " + chave})
    return [{
        "titulo": p.get("alt_description") or p.get("description") or "Foto Unsplash",
        "url": (p.get("urls") or {}).get("regular") or "",
        "origem": (p.get("links") or {}).get("html") or "", "licenca": "Unsplash",
        "autor": (p.get("user") or {}).get("name") or "",
        "largura": p.get("width") or 0, "altura": p.get("height") or 0, "banco": "unsplash",
    } for p in payload.get("results") or []]


def _fotos_pixabay(consulta, chave):
    url = "https://pixabay.com/api/?" + urllib.parse.urlencode(
        {"key": chave, "q": consulta, "image_type": "photo", "per_page": 15,
         "orientation": "vertical", "safesearch": "true"})
    payload = _fetch_json(url)
    return [{
        "titulo": h.get("tags") or "Foto Pixabay", "url": h.get("largeImageURL") or "",
        "origem": h.get("pageURL") or "", "licenca": "Pixabay", "autor": h.get("user") or "",
        "largura": h.get("imageWidth") or 0, "altura": h.get("imageHeight") or 0,
        "banco": "pixabay",
    } for h in payload.get("hits") or []]


def bancos_disponiveis(env=None):
    env = os.environ if env is None else env
    bancos = ["openverse"]
    if env.get("PEXELS_API_KEY"):
        bancos.append("pexels")
    if env.get("UNSPLASH_ACCESS_KEY"):
        bancos.append("unsplash")
    if env.get("PIXABAY_API_KEY"):
        bancos.append("pixabay")
    return bancos


def buscar_fotos_pontuadas(consulta, quantas=8, env=None, fontes_fn=None, baixar_fn=None):
    """Busca em todos os bancos disponíveis, pontua pelo gosto e ordena.
    fontes_fn injetável para teste: lista de (nome, fn(consulta)->fotos)."""
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a cena da foto.")
    env = os.environ if env is None else env
    if fontes_fn is None:
        fontes_fn = [("openverse", _fotos_openverse)]
        if env.get("PEXELS_API_KEY"):
            fontes_fn.append(("pexels", lambda q: _fotos_pexels(q, env["PEXELS_API_KEY"])))
        if env.get("UNSPLASH_ACCESS_KEY"):
            fontes_fn.append(("unsplash", lambda q: _fotos_unsplash(q, env["UNSPLASH_ACCESS_KEY"])))
        if env.get("PIXABAY_API_KEY"):
            fontes_fn.append(("pixabay", lambda q: _fotos_pixabay(q, env["PIXABAY_API_KEY"])))
    todas, erros, usados = [], [], []
    for nome, fn in fontes_fn:
        try:
            fotos = fn(consulta)
            if fotos:
                usados.append(nome)
                todas.extend(fotos)
        except Exception as e:
            erros.append(f"{nome}: {e}")
    if not todas:
        raise RuntimeError(
            f"Nenhuma foto editorial encontrada para “{consulta}”"
            + (f" ({'; '.join(erros)})" if erros else "")
            + ". Tente a cena em inglês, mais simples, ou gere a imagem local.")
    escolhidas = escolher_fotos(todas, consulta, quantas=quantas)
    # Baixa para a mesma origem: hotlink/CORS nunca decide se a peça tem foto.
    locais, falhas = [], []
    for f in escolhidas:
        try:
            locais.append((baixar_fn or baixar_foto_local)(f))
        except Exception as e:
            falhas.append(f"{f.get('banco') or 'banco'}: {e}")
    if not locais:
        raise RuntimeError(
            "Achei fotos, mas nenhuma baixou para o seu Mac ("
            + "; ".join(falhas[:3]) + "). Gere a imagem local ou tente outra cena.")
    return {"consulta": consulta, "bancos": usados, "fotos": locais,
            "escolhida": locais[0], "alternativas": locais[1:3],
            "aviso": ("Foto de banco fraca (nota " + str(locais[0].get("nota")) +
                      "): considere Gerar imagem local para fechar no padrão."
                      if (locais[0].get("nota") or 0) < 60 else
                      "Algumas fotos não baixaram e foram descartadas." if falhas else "")}


def baixar_foto_local(foto, saida_dir=None, fetch_fn=None):
    """Baixa a foto escolhida para ~/IA-Local/saidas e devolve url_local
    /midia/<arquivo> (mesma origem do app). Sem hotlink, sem CORS."""
    foto = dict(foto or {})
    url = str(foto.get("url_local") or foto.get("url") or "")
    if url.startswith("/midia/"):
        foto["url_local"] = url
        return foto
    if not url.startswith(("https://", "http://")):
        raise RuntimeError("foto sem URL baixável")
    if fetch_fn is not None:
        dados = fetch_fn(url)
    else:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=30) as resp:
            dados = resp.read(25_000_000)
    if not dados or len(dados) < 2000:
        raise RuntimeError("download vazio ou pequeno demais")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = "viviomed-foto-" + hashlib.sha1(url.encode()).hexdigest()[:16] + ".jpg"
    arquivo = destino / nome
    try:
        from PIL import Image
        img = Image.open(io.BytesIO(dados)); img.verify()
        img = Image.open(io.BytesIO(dados)).convert("RGB")
        img.thumbnail((1800, 1800))
        img.save(arquivo, "JPEG", quality=88)
        foto["largura"], foto["altura"] = img.size
    except ImportError:
        if dados[:3] != b"\xff\xd8\xff" and dados[:8] != b"\x89PNG\r\n\x1a\n":
            raise RuntimeError("arquivo baixado não é imagem")
        arquivo.write_bytes(dados)
    except Exception as e:
        raise RuntimeError(f"imagem baixada inválida ({e})")
    foto["url_original"] = url
    foto["url_local"] = "/midia/" + nome
    foto["arquivo"] = str(arquivo)
    return foto


# ------------------------------------------------------------ cena editorial
_CENAS = [
    (r"glp-1|tirzepat|semaglut|retatrut|caneta|ozempic|mounjaro",
     "injection pen close up editorial, dark charcoal background, lime green accent light, shallow depth of field"),
    (r"creatina|creatine", "creatine powder scoop close up editorial, dark background, dramatic side light"),
    (r"sono|sleep|dormir", "bedside lamp and pillow at night close up editorial, dark moody light, calm"),
    (r"massa magra|muscul|treino|forca|strength|resistance",
     "dumbbell and muscle detail close up editorial, dark gym background, dramatic light"),
    (r"proteina|protein", "protein rich food close up editorial, dark background, premium light"),
    (r"peso|obesidade|emagrec|weight|obesity",
     "measuring tape and waist detail close up editorial, dark background, tasteful, no face"),
    (r"coracao|heart|pressao|blood pressure",
     "blood pressure cuff on arm close up editorial, dark background, premium light"),
    (r"cafeina|cafe|coffee", "espresso cup close up editorial, dark background, steam, dramatic light"),
    (r"vitamina|suplement", "vitamin capsules close up macro editorial, dark background, lime accent light"),
    (r"corrida|running|exercicio|exercise",
     "running shoe on track close up editorial, dawn light, shallow depth of field"),
    (r"jejum|fasting", "empty plate and clock close up editorial, dark background, minimal"),
    (r"intestino|gut|microbioma", "fermented food jars close up editorial, dark background, premium light"),
]


def cena_editorial(texto, cena_do_modelo=""):
    """Cena em inglês para banco/geração. A do modelo manda; sem ela, mapa
    dos temas VivioMed; sem mapa, objeto do tema em close editorial."""
    cena = str(cena_do_modelo or "").strip()
    if cena:
        return cena[:240]
    t = _norm(texto)
    for padrao, cena_mapa in _CENAS:
        if re.search(padrao, t):
            return cena_mapa
    return "medical editorial object close up, dark charcoal background, premium light, shallow depth of field"


def credito_da_foto(foto):
    partes = [foto.get("autor"), foto.get("banco") or foto.get("fonte_banco"),
              foto.get("licenca")]
    return " · ".join(str(p) for p in partes if p)[:200]


def injetar_foto_no_spec(spec, foto):
    """Spec abre no app já com a foto escolhida, não só a cena descrita."""
    spec = dict(spec or {})
    url = str((foto or {}).get("url_local") or (foto or {}).get("url") or "")
    if url.startswith(("/midia/", "https://")):
        spec["foto"] = url
        # Com foto, nunca tipográfico: preto é base, foto carrega a vida.
        if str(spec.get("layout") or "").lower() in ("", "tipografico", "tipográfico", "limpo"):
            spec["layout"] = "sobre"
        credito = credito_da_foto(foto)
        if credito:
            spec["credito"] = credito
    return spec


# ------------------------------------------------------------ imagem gerada local
_TAMANHOS = {"post": (1088, 1360), "story": (1088, 1920), "reels": (1088, 1920),
             "cartao": (1088, 1360), "carrossel": (1088, 1360)}


def prompt_imagem_viviomed(cena):
    return (
        f"{cena}, editorial photography, premium magazine cover quality, "
        "dark charcoal near-black background #121418 mood, subtle lime green "
        "#C6F432 accent light, shallow depth of field, clean uncluttered "
        "composition, generous negative space in the lower third for text, "
        "no text, no letters, no logo, no watermark, no smiling people, "
        "no generic stock pose, photorealistic, high detail"
    )


def drawthings_disponivel(timeout=2):
    try:
        req = urllib.request.Request(DRAWTHINGS_URL + "/sdapi/v1/options",
                                     headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def _post_drawthings(payload, timeout=600):
    req = urllib.request.Request(
        DRAWTHINGS_URL + "/sdapi/v1/txt2img",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(60_000_000).decode("utf-8", "ignore"))


def gerar_imagem_local(cena, formato="post", seed=None, post_fn=None, saida_dir=None):
    """Gera a imagem editorial no Draw Things (FLUX.2 klein local).
    Sem Draw Things acessível, levanta RuntimeError honesto com o passo
    para ligar; quem chama faz fallback para foto de banco."""
    cena = str(cena or "").strip()
    if not cena:
        raise ValueError("Faltou a cena da imagem.")
    largura, altura = _TAMANHOS.get(str(formato or "post").lower(), _TAMANHOS["post"])
    prompt = prompt_imagem_viviomed(cena)
    payload = {
        "prompt": prompt,
        "negative_prompt": "text, letters, words, logo, watermark, smiling people, cartoon, illustration, cluttered, amateur",
        "width": largura, "height": altura, "steps": 8,
        "seed": int(seed) if seed is not None else -1,
    }
    try:
        resposta = (post_fn or _post_drawthings)(payload)
    except Exception as e:
        raise RuntimeError(
            "O Draw Things não respondeu na API local (127.0.0.1:7860). "
            + DRAWTHINGS_PASSO + f" ({e})")
    imagens = (resposta or {}).get("images") or []
    if not imagens:
        raise RuntimeError(
            "O Draw Things respondeu sem imagem. Confira se o FLUX.2 klein "
            "está selecionado no app e tente de novo.")
    bruto = imagens[0]
    if isinstance(bruto, str) and "," in bruto and bruto.startswith("data:"):
        bruto = bruto.split(",", 1)[1]
    try:
        dados = base64.b64decode(bruto)
    except Exception:
        raise RuntimeError("A imagem do Draw Things veio ilegível (base64 quebrado).")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = "viviomed-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".png"
    arquivo = destino / nome
    arquivo.write_bytes(dados)
    return {"arquivo": str(arquivo), "nome": nome, "prompt": prompt,
            "cena": cena, "largura": largura, "altura": altura,
            "fonte": "Draw Things · FLUX.2 klein local"}


def gerar_ou_fallback(cena, formato="post", post_fn=None, saida_dir=None, fotos_fn=None):
    """Imagem gerada local; se não der, foto de banco pontuada. Nunca
    trava a peça: sempre devolve mídia utilizável ou erro claro."""
    try:
        imagem = gerar_imagem_local(cena, formato, post_fn=post_fn, saida_dir=saida_dir)
        return {"ok": True, "origem": "gerada_local", "imagem": imagem, "fallback": False}
    except Exception as e:
        aviso = str(e)
    busca = (fotos_fn or (lambda q: buscar_fotos_pontuadas(q)))(cena)
    return {"ok": True, "origem": "foto_banco", "fallback": True, "aviso": aviso,
            "escolhida": busca["escolhida"], "alternativas": busca.get("alternativas") or []}


# ------------------------------------------------------------ Reels
def _limpar_marcacao(s):
    return re.sub(r"\s+", " ", str(s or "").replace("*", "").replace("|", " ")).strip()


def telas_do_spec(spec, manchete="", numero="", fonte=""):
    """Telas do Reels a partir da peça: capa, achado/número, slides e fonte.
    Leitura generosa: quem chama usa 6,5-7,5s por tela."""
    spec = spec or {}
    capa = spec.get("capa") or {}
    telas = [{
        "tag": _limpar_marcacao(capa.get("tag")) or "VivioMed",
        "titulo": _limpar_marcacao(capa.get("headline") or manchete),
        "corpo": _limpar_marcacao(capa.get("sub")),
    }]
    if numero:
        telas.append({"tag": "O número", "titulo": _limpar_marcacao(numero),
                      "corpo": _limpar_marcacao(capa.get("sub"))})
    for slide in spec.get("slides") or []:
        tipo = slide.get("tipo")
        if tipo == "dado":
            barras = "; ".join(
                f"{_limpar_marcacao(b.get('rotulo'))}: {_limpar_marcacao(b.get('texto'))}"
                for b in slide.get("barras") or [])
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "O dado",
                          "titulo": _limpar_marcacao(slide.get("numero")),
                          "corpo": _limpar_marcacao(slide.get("rotulo")) +
                                   (". " + barras if barras else "")})
        elif tipo == "lista":
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "Na prática",
                          "titulo": _limpar_marcacao(slide.get("titulo")),
                          "corpo": " · ".join(_limpar_marcacao(i) for i in slide.get("itens") or [])})
        elif tipo == "fonte":
            telas.append({"tag": "Fonte", "titulo": _limpar_marcacao(slide.get("titulo")) or "De onde vem isso",
                          "corpo": _limpar_marcacao(slide.get("citacao"))})
        elif tipo == "texto":
            telas.append({"tag": _limpar_marcacao(slide.get("tag")) or "O achado",
                          "titulo": _limpar_marcacao(slide.get("titulo")),
                          "corpo": _limpar_marcacao(slide.get("corpo"))})
    if fonte and not any(t["tag"] == "Fonte" for t in telas):
        telas.append({"tag": "Fonte", "titulo": "De onde vem isso",
                      "corpo": _limpar_marcacao(fonte)})
    if spec.get("text") and not telas[0]["titulo"]:
        telas[0]["titulo"] = _limpar_marcacao(spec.get("text"))
    return [t for t in telas if t["titulo"]][:6] or telas[:1]


_FONTES_SERIF = [
    os.environ.get("VIVIOMED_FONT_SERIF") or "",
    str(Path.home() / "Library/Fonts/Fraunces.ttf"),
    "/Library/Fonts/Fraunces.ttf",
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
]
_FONTES_SANS = [
    os.environ.get("VIVIOMED_FONT_SANS") or "",
    str(Path.home() / "Library/Fonts/DMSans.ttf"),
    "/Library/Fonts/DMSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]


def _fonte(tamanho, serif=True):
    from PIL import ImageFont
    for caminho in (_FONTES_SERIF if serif else _FONTES_SANS):
        if caminho and Path(caminho).exists():
            try:
                return ImageFont.truetype(caminho, tamanho)
            except Exception:
                continue
    return ImageFont.load_default()


def _quebrar(draw, texto, fonte, largura_max):
    palavras, linhas, atual = str(texto or "").split(), [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if draw.textlength(teste, font=fonte) <= largura_max or not atual:
            atual = teste
        else:
            linhas.append(atual); atual = palavra
    if atual:
        linhas.append(atual)
    return linhas


def png_texto_reels(tela, caminho, largura=1080, altura=1920):
    """PNG transparente da tela: véu preto embaixo, tag lima, manchete em
    Fraunces (ou serifada do sistema), corpo claro e @vivio.med.
    Texto nunca é gerado por difusão; entra aqui, com fonte real."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    # véu: preto #121418 subindo de baixo, para o texto respirar sobre a foto
    topo_veu = int(altura * 0.42)
    for y in range(topo_veu, altura):
        alpha = int(235 * ((y - topo_veu) / (altura - topo_veu)) ** 1.35)
        desenho.line([(0, y), (largura, y)], fill=(18, 20, 24, alpha))
    margem = 84
    largura_texto = largura - 2 * margem
    f_tag = _fonte(34, serif=False)
    f_titulo = _fonte(92, serif=True)
    f_corpo = _fonte(44, serif=False)
    f_handle = _fonte(36, serif=False)
    linhas_titulo = _quebrar(desenho, tela.get("titulo"), f_titulo, largura_texto)[:5]
    linhas_corpo = _quebrar(desenho, tela.get("corpo"), f_corpo, largura_texto)[:5]
    altura_bloco = 54 + len(linhas_titulo) * 108 + 26 + len(linhas_corpo) * 60
    y = altura - 210 - altura_bloco
    desenho.rectangle([margem, y, margem + 72, y + 8], fill=(198, 244, 50, 255))
    y += 30
    desenho.text((margem, y), str(tela.get("tag") or "VivioMed").upper(),
                 font=f_tag, fill=(198, 244, 50, 255))
    y += 62
    for linha in linhas_titulo:
        desenho.text((margem, y), linha, font=f_titulo, fill=(244, 243, 239, 255))
        y += 108
    y += 14
    for linha in linhas_corpo:
        desenho.text((margem, y), linha, font=f_corpo, fill=(220, 222, 226, 255))
        y += 60
    desenho.text((margem, altura - 132), "@vivio.med", font=f_handle,
                 fill=(198, 244, 50, 255))
    img.save(caminho)
    return caminho


def _baixar_para(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        dados = resp.read(25_000_000)
    Path(destino).write_bytes(dados)
    return destino


def _rodar(cmd, timeout=900):
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg falhou: " + (r.stderr or "")[-600:])
    return r


def render_reels(spec, fotos, saida_dir=None, duracao_tela=6.8, manchete="",
                 numero="", fonte="", nome=None, ffmpeg=None):
    """Reels vertical com o movimento aprovado: push-in lento contínuo,
    pan suave, texto subindo com fade separado da foto, crossfade entre
    telas. Uma foto distinta por tela quando há fotos; se faltar, varia
    corte e direção do pan e avisa. Sem música."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac. Instale com: brew install ffmpeg")
    try:
        import PIL  # noqa: F401
    except Exception:
        raise RuntimeError(
            "Pillow não encontrado no Python deste Mac (o texto do Reels é "
            "desenhado com fonte real). Instale com: python3 -m pip install Pillow")
    fotos = [f for f in (fotos or []) if f]
    if not fotos:
        raise ValueError("Reels precisa de pelo menos uma foto ou imagem gerada.")
    telas = telas_do_spec(spec, manchete=manchete, numero=numero, fonte=fonte)
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("viviomed-reels-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    fps, cross = 30, 0.6
    frames = max(30, int(duracao_tela * fps))
    with tempfile.TemporaryDirectory(prefix="viviomed-reels-") as tmp:
        tmp = Path(tmp)
        arquivos_foto = []
        for i, foto in enumerate(fotos):
            foto = foto.get("url_local") or foto.get("url") if isinstance(foto, dict) else foto
            if str(foto).startswith("/midia/"):
                arquivos_foto.append(str((SAIDAS / Path(str(foto)).name)))
            elif str(foto).startswith("http"):
                ext = ".jpg" if ".png" not in str(foto).lower() else ".png"
                arquivos_foto.append(_baixar_para(foto, tmp / f"foto{i}{ext}"))
            else:
                arquivos_foto.append(str(foto))
        segmentos = []
        for i, tela in enumerate(telas):
            foto = arquivos_foto[i % len(arquivos_foto)]
            png = tmp / f"texto{i}.png"
            png_texto_reels(tela, png)
            direcao = 1 if i % 2 == 0 else -1
            zoom = "min(1+0.0011*on,1.14)"
            pan_x = f"iw/2-(iw/zoom/2)+{direcao}*sin(on/{frames}*3.14159)*26"
            filtro = (
                "[0:v]scale=1620:2880:force_original_aspect_ratio=increase,"
                "crop=1620:2880,"
                f"zoompan=z='{zoom}':x='{pan_x}':y='ih/2-(ih/zoom/2)'"
                f":d={frames}:s=1080x1920:fps={fps},setsar=1[bg];"
                "[1:v]format=rgba,"
                f"fade=t=in:st=0.5:d=0.9:alpha=1,"
                f"fade=t=out:st={max(0.6, duracao_tela - 0.7):.2f}:d=0.6:alpha=1[tx];"
                "[bg][tx]overlay=x=0:"
                "y='44*(1-min(max((t-0.5)/0.9\\,0)\\,1))':shortest=1,"
                "format=yuv420p[v]"
            )
            seg = tmp / f"seg{i}.mp4"
            _rodar([ffmpeg, "-y", "-i", str(foto), "-loop", "1", "-i", str(png),
                    "-filter_complex", filtro, "-map", "[v]",
                    "-t", f"{duracao_tela:.2f}", "-r", str(fps),
                    "-c:v", "libx264", "-crf", "18", "-preset", "medium",
                    "-an", str(seg)])
            segmentos.append(seg)
        if len(segmentos) == 1:
            filtro_final = "[0:v]format=yuv420p[v]"
            entradas = ["-i", str(segmentos[0])]
        else:
            entradas = []
            for seg in segmentos:
                entradas += ["-i", str(seg)]
            partes, atual = [], "[0:v]"
            for i in range(1, len(segmentos)):
                offset = i * duracao_tela - cross * i
                saida = f"[x{i}]"
                partes.append(
                    f"{atual}[{i}:v]xfade=transition=fade:duration={cross}:"
                    f"offset={offset:.2f}{saida}")
                atual = saida
            filtro_final = ";".join(partes) + f";{atual}format=yuv420p[v]"
        duracao_total = len(segmentos) * duracao_tela - cross * (len(segmentos) - 1)
        _rodar([ffmpeg, "-y", *entradas,
                "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-filter_complex", filtro_final,
                "-map", "[v]", "-map", f"{len(segmentos)}:a",
                "-t", f"{duracao_total:.2f}",
                "-c:v", "libx264", "-profile:v", "high", "-crf", "18",
                "-preset", "medium", "-c:a", "aac", "-b:a", "128k",
                "-movflags", "+faststart", str(arquivo)])
    return {
        "arquivo": str(arquivo), "nome": nome, "duracao": round(duracao_total, 1),
        "telas": len(telas), "resolucao": "1080x1920", "sem_musica": True,
        "fotos_distintas": min(len(arquivos_foto), len(telas)),
        "aviso": ("" if len(arquivos_foto) >= len(telas) else
                  "Faltou foto distinta para cada tela; variei corte e pan. "
                  "Busque mais fotos ou gere imagens para fechar no padrão."),
    }


# ---------------------------------------------------------------- Rabisco
_FONTES_CURSIVA = [
    os.environ.get("RABISCO_FONT_CURSIVA") or "",
    str(Path.home() / "Library/Fonts/SnellRoundhand.ttc"),
    "/System/Library/Fonts/Supplemental/SnellRoundhand.ttc",
    "/System/Library/Fonts/Supplemental/Apple Chancery.ttf",
    "/System/Library/Fonts/Supplemental/Zapfino.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Italic.ttf",
]


def _fonte_cursiva(tamanho):
    from PIL import ImageFont
    for caminho in _FONTES_CURSIVA:
        if caminho and Path(caminho).exists():
            try:
                return ImageFont.truetype(caminho, tamanho)
            except Exception:
                continue
    return ImageFont.load_default()


def quebrar_frase(frase, max_chars=30):
    """Quebra a frase em linhas para a arte, sem mudar nenhuma palavra."""
    palavras = str(frase or "").split()
    linhas, atual = [], ""
    for palavra in palavras:
        teste = (atual + " " + palavra).strip()
        if len(teste) <= max_chars or not atual:
            atual = teste
        else:
            linhas.append(atual)
            atual = palavra
    if atual:
        linhas.append(atual)
    return linhas[:4]


def png_frase_rabisco(frase, caminho, largura=1080, altura=1920):
    """PNG transparente: frase cursiva centralizada abaixo do desenho e
    assinatura pequena com ponto vermelho no centro inferior.
    A frase entra com fonte real, nunca escrita por difusão."""
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (largura, altura), (0, 0, 0, 0))
    desenho = ImageDraw.Draw(img)
    fonte = _fonte_cursiva(72)
    linhas = quebrar_frase(frase)
    y = int(altura * 0.615)
    for linha in linhas:
        caixa = desenho.textbbox((0, 0), linha, font=fonte)
        x = (largura - (caixa[2] - caixa[0])) // 2 - caixa[0]
        desenho.text((x, y), linha, font=fonte, fill=(30, 28, 25, 255))
        y += 110
    # Assinatura dele: laço fechado com um traço horizontal saindo para
    # a direita, terminando no ponto vermelho na ponta, na mesma altura.
    cx, cy = largura // 2 - 26, altura - 118
    desenho.ellipse([cx - 17, cy - 17, cx + 17, cy + 17],
                    outline=(30, 28, 25, 255), width=4)
    desenho.line([cx + 14, cy, cx + 62, cy], fill=(30, 28, 25, 255), width=4)
    desenho.ellipse([cx + 62, cy - 7, cx + 76, cy + 7], fill=(200, 30, 30, 255))
    img.save(caminho)
    return caminho


def videos_recentes(limite=8, pastas=None):
    """Vídeos locais recentes (LTX/Draw Things) para montar o reel
    Rabisco sem ele precisar caçar arquivo: Downloads e saídas."""
    pastas = pastas or [Path.home() / "Downloads", SAIDAS]
    achados = []
    for pasta in pastas:
        try:
            for arquivo in Path(pasta).glob("*.mp4"):
                if arquivo.is_file():
                    achados.append(arquivo)
        except OSError:
            continue
    achados.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"nome": p.name, "arquivo": str(p), "bytes": p.stat().st_size}
            for p in achados[:limite]]


def montar_reels_rabisco(video, frase, saida_dir=None, respiro_seg=3.0,
                         nome=None, ffmpeg=None):
    """Montagem local do reel Rabisco: frase exata + assinatura com
    fonte real sobre o clipe local, upscale 1080x1920 e respiro no
    quadro final para leitura. Sem música. É o mesmo trabalho que o
    vigia em ~/IA-Local/jobs fazia solto, agora dentro do app."""
    ffmpeg = ffmpeg or shutil.which("ffmpeg") or (
        "/opt/homebrew/bin/ffmpeg" if Path("/opt/homebrew/bin/ffmpeg").exists() else None)
    if not ffmpeg:
        raise RuntimeError("ffmpeg não encontrado neste Mac. Instale com: brew install ffmpeg")
    try:
        import PIL  # noqa: F401
    except Exception:
        raise RuntimeError(
            "Pillow não encontrado no Python deste Mac (a frase é desenhada "
            "com fonte real). Rode o abrir.sh, que usa o Python do ComfyUI.")
    origem = Path(os.path.expanduser(str(video or "")))
    if not origem.is_file():
        raise ValueError(f"Vídeo local não encontrado: {origem}")
    if not str(frase or "").strip():
        raise ValueError("Falta a frase do Rabisco para montar o reel.")
    destino = Path(saida_dir) if saida_dir else SAIDAS
    destino.mkdir(parents=True, exist_ok=True)
    nome = nome or ("rabisco-reels-" + datetime.now().strftime("%Y%m%d-%H%M%S") + ".mp4")
    arquivo = destino / nome
    with tempfile.TemporaryDirectory(prefix="rabisco-reels-") as tmp:
        overlay = Path(tmp) / "frase.png"
        png_frase_rabisco(frase, overlay)
        filtro = ("[0:v]scale=1080:1920:flags=lanczos,"
                  f"tpad=stop_mode=clone:stop_duration={float(respiro_seg):.2f}[base];"
                  "[base][1:v]overlay=0:0,format=yuv420p[v]")
        _rodar([ffmpeg, "-y", "-i", str(origem), "-i", str(overlay),
                "-filter_complex", filtro, "-map", "[v]", "-map", "0:a?",
                "-c:v", "libx264", "-profile:v", "high", "-crf", "16",
                "-preset", "slow", "-r", "24", "-c:a", "aac", "-b:a", "192k",
                "-shortest", "-movflags", "+faststart", str(arquivo)])
    return {"arquivo": str(arquivo), "nome": nome, "resolucao": "1080x1920",
            "sem_musica": True, "frase": str(frase)}
