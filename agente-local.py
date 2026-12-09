#!/usr/bin/env python3
"""Ajudante local do chat VivioMed.

Serve o app texto no traço e expõe ferramentas JSON só para 127.0.0.1:
  POST /api/buscar  {"consulta": "..."}  -> busca na web aberta
  POST /api/abrir   {"url": "..."}       -> texto legível da página
  POST /api/fotos   {"consulta": "..."}  -> fotos do Openverse
  GET  /api/status                       -> saúde do ajudante

Só biblioteca padrão do Python 3. Sem chave de API.
Uso: python3 agente-local.py [--port 8765] [--directory CAMINHO]
"""
import argparse
import html
import ipaddress
import json
import re
import shutil
import os
import subprocess
import threading
import time
import uuid
from datetime import datetime
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import midia_local as midia
except Exception:  # sem o módulo, o agente segue só com texto e avisa
    midia = None

VERSAO_AJUDANTE = 3
ENDPOINTS = ["/api/status", "/api/buscar", "/api/abrir", "/api/fotos",
             "/api/midia/status", "/api/midia/foto", "/api/midia/gerar-imagem",
             "/api/midia/reels", "/api/midia/videos-recentes",
             "/api/midia/montagem-rabisco", "/api/midia/job/", "/api/agente/status",
             "/api/agente/rodar", "/api/agente/memoria", "/api/agente/config"]
UA = "VivioMedLocal/2.0 (app local no Mac do Victor; busca a pedido dele)"
TIMEOUT = 10
MAX_BODY = 64 * 1024
MAX_PAGE = 1_500_000


def fetch(url, timeout=TIMEOUT, accept="text/html,application/json"):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": accept})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = resp.read(MAX_PAGE + 1)
        return resp.geturl(), resp.headers.get_content_charset() or "utf-8", data[:MAX_PAGE]


def clean_text(s):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    return re.sub(r"\s+", " ", s).strip()


# ---------------------------------------------------------------- busca web
def parse_bing(page):
    results = []
    for block in re.findall(r'<li class="b_algo".*?</li>', page, re.S | re.I):
        m = re.search(r'<h2[^>]*>\s*<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', block, re.S | re.I)
        if not m:
            continue
        url = html.unescape(m.group(1))
        # Bing às vezes embrulha o destino em /ck/a?...&u=a1<base64>
        if "bing.com/ck/a" in url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            u = (q.get("u") or [""])[0]
            if u.startswith("a1"):
                import base64
                try:
                    url = base64.urlsafe_b64decode(u[2:] + "=" * (-len(u[2:]) % 4)).decode()
                except Exception:
                    pass
        p = re.search(r"<p[^>]*>(.*?)</p>", block, re.S | re.I)
        results.append({
            "titulo": clean_text(m.group(2)),
            "url": url,
            "trecho": clean_text(p.group(1))[:400] if p else "",
        })
        if len(results) >= 6:
            break
    return [r for r in results if r["titulo"] and r["url"].startswith("http")]


def parse_ddg(page):
    results = []
    for m in re.finditer(
        r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>'
        r'(?:.*?<a[^>]+class="result__snippet"[^>]*>(.*?)</a>)?',
        page, re.S | re.I,
    ):
        url = html.unescape(m.group(1))
        if "uddg=" in url:
            q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            url = (q.get("uddg") or [url])[0]
        if url.startswith("//"):
            url = "https:" + url
        results.append({
            "titulo": clean_text(m.group(2)),
            "url": url,
            "trecho": clean_text(m.group(3) or "")[:400],
        })
        if len(results) >= 6:
            break
    return [r for r in results if r["titulo"] and r["url"].startswith("http")]


def buscar_web(consulta):
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a consulta da busca.")
    erros = []
    fontes = [
        ("Bing", "https://www.bing.com/search?" + urllib.parse.urlencode(
            {"q": consulta, "cc": "BR", "setlang": "pt-BR", "mkt": "pt-BR"}), parse_bing),
        ("DuckDuckGo", "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote(consulta), parse_ddg),
    ]
    for nome, url, parser in fontes:
        try:
            _, charset, data = fetch(url)
            results = parser(data.decode(charset, "ignore"))
            # Relevância mínima: resultado sem nenhum termo da consulta
            # no título/trecho é ruído de locale do buscador, não serve.
            termos = {t for t in re.findall(r"[a-z0-9-]{4,}", consulta.lower())}
            if termos:
                results = [r for r in results
                           if termos & set(re.findall(r"[a-z0-9-]{4,}",
                                                       (r["titulo"] + " " + r["trecho"]).lower()))]
            if results:
                return {"consulta": consulta, "fonte": nome, "resultados": results}
            erros.append(f"{nome}: nenhum resultado legível")
        except Exception as e:
            erros.append(f"{nome}: {e}")
    raise RuntimeError("A busca na web não respondeu agora (" + "; ".join(erros) + ").")


# ---------------------------------------------------------------- abrir página
class TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "aside", "form", "button"}
    BLOCK = {"p", "h1", "h2", "h3", "h4", "li", "blockquote", "td", "div", "section", "article"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self._skip = 0
        self.parts = []
        self._buf = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self._in_title = True
        if tag in self.SKIP:
            self._skip += 1
        if tag in self.BLOCK:
            self._flush()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        if tag in self.SKIP and self._skip:
            self._skip -= 1
        if tag in self.BLOCK:
            self._flush()

    def _flush(self):
        text = re.sub(r"\s+", " ", "".join(self._buf)).strip()
        self._buf = []
        if len(text) >= 40:
            self.parts.append(text)

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self._skip:
            self._buf.append(data)

    def text(self, limit=12000):
        self._flush()
        seen, out, total = set(), [], 0
        for p in self.parts:
            if p in seen:
                continue
            seen.add(p)
            out.append(p)
            total += len(p) + 2
            if total >= limit:
                break
        return "\n\n".join(out)[:limit]


def _host_publico(host):
    host = (host or "").lower()
    if host in ("localhost", "") or host.endswith(".local"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        return ip.is_global
    except ValueError:
        return True  # nome público; o fetch resolve


def abrir_pagina(url):
    url = str(url or "").strip()
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not _host_publico(parsed.hostname):
        raise ValueError("Só abro página pública http/https. Confira o link.")
    final, charset, data = fetch(url, timeout=12)
    if not _host_publico(urllib.parse.urlparse(final).hostname):
        raise ValueError("O link redirecionou para um endereço local. Não abri.")
    page = data.decode(charset, "ignore")
    ex = TextExtractor()
    try:
        ex.feed(page)
    except Exception:
        pass
    texto = ex.text()
    if len(texto) < 80:
        texto = clean_text(page)[:12000]
    if not texto:
        raise RuntimeError("A página abriu, mas não tinha texto legível (pode exigir login ou JavaScript).")
    return {"url": final, "titulo": clean_text(ex.title)[:300], "texto": texto}


# ---------------------------------------------------------------- fotos
def buscar_fotos_legado(consulta):
    consulta = str(consulta or "").strip()
    if not consulta:
        raise ValueError("Faltou a cena da foto.")
    # Cena específica demais volta vazia no Openverse: simplifica aos poucos.
    tentativas = [consulta]
    palavras = consulta.split()
    while len(palavras) > 2:
        palavras = palavras[:-1]
        tentativas.append(" ".join(palavras))
    payload = None
    for tentativa in tentativas:
        url = "https://api.openverse.org/v1/images/?" + urllib.parse.urlencode({
            "q": tentativa, "page_size": 20,
            "fields": "title,url,foreign_landing_url,license,license_url,width,height,creator",
        })
        ultimo_erro = None
        for _retry in range(2):
            try:
                _, _, data = fetch(url, timeout=20, accept="application/json")
                break
            except Exception as e:
                ultimo_erro = e
        else:
            raise RuntimeError(f"O banco de fotos não respondeu agora ({ultimo_erro}). Tente de novo em instantes.")
        payload = json.loads(data.decode("utf-8", "ignore"))
        termos = {t for t in re.findall(r"[a-z]{3,}", tentativa.lower())}
        relevantes = [r for r in payload.get("results") or []
                      if termos & set(re.findall(r"[a-z]{3,}", (r.get("title") or "").lower()))]
        if relevantes:
            payload["results"] = relevantes
            consulta = tentativa
            break
    fotos, seen = [], set()
    for r in payload.get("results") or []:
        img = r.get("url") or ""
        if not img.startswith("http") or img in seen:
            continue
        seen.add(img)
        fotos.append({
            "titulo": r.get("title") or "Foto sem título",
            "url": img,
            "origem": r.get("foreign_landing_url") or "",
            "licenca": (r.get("license") or "").upper(),
            "licenca_url": r.get("license_url") or "",
            "autor": r.get("creator") or "",
            "largura": r.get("width") or 0,
            "altura": r.get("height") or 0,
        })
    fotos.sort(key=lambda f: (f["largura"] * f["altura"]), reverse=True)
    if not fotos:
        raise RuntimeError(f"Nenhuma foto encontrada para “{consulta}”. Tente a cena em inglês, mais simples.")
    return {"consulta": consulta, "fonte": "Openverse", "fotos": fotos[:8]}


def buscar_fotos(consulta):
    """Fotos pontuadas pelo gosto VivioMed, melhor primeiro, com nota,
    motivos, escolhida e alternativas para trocar com um toque."""
    if midia is None:
        r = buscar_fotos_legado(consulta)
        return {**r, "escolhida": r["fotos"][0], "alternativas": r["fotos"][1:3],
                "aviso": "midia_local.py não está ao lado do agente; foto sem pontuação de gosto."}
    r = midia.buscar_fotos_pontuadas(consulta)
    return {"consulta": r["consulta"], "fonte": ", ".join(r["bancos"]),
            "bancos": r["bancos"], "fotos": r["fotos"],
            "escolhida": r["escolhida"], "alternativas": r["alternativas"],
            "aviso": r.get("aviso") or ""}


# ---------------------------------------------------------------- agente autônomo
# Memória persistente + rotina de pauta + fila de aprovação.
# A autonomia vale enquanto este processo estiver rodando no Mac.
# Nada publica sem o toque do Victor: aprovar só abre a peça no app.
AGENT_HOME = Path(os.environ.get("VIVIOMED_AGENT_HOME") or (Path.home() / "IA-Local" / "agente-viviomed"))
MEMORY_FILE = AGENT_HOME / "memoria.json"
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.environ.get("VIVIOMED_MODEL", "qwen4:35b-a3b")
TIPOS = ["carrossel", "cartao", "reels", "texto", "story"]
SPEC_TIPO = {"reels": "cartao", "story": "cartao"}
_mem_lock = threading.Lock()
_agent_state = {"rodando": False, "ultima_rodada": None, "ultimo_erro": None, "_slots_feitos": set()}


def _memoria_padrao():
    return {
        "config": {"ligado": True, "horarios": ["09:10", "15:00"]},
        "ultimo_tipo": None,
        "pautas_propostas": [],
        "aprovados": [],
        "rejeitados": [],
        "preferencias": [],
        "fila": [],
    }


def carregar_memoria(path=None):
    path = Path(path) if path else MEMORY_FILE
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        base = _memoria_padrao()
        base.update({k: v for k, v in data.items() if k in base})
        base["config"] = {**_memoria_padrao()["config"], **(data.get("config") or {})}
        return base
    except Exception:
        return _memoria_padrao()


def salvar_memoria(mem, path=None):
    path = Path(path) if path else MEMORY_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(mem, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)
    return mem


def proximo_tipo(mem):
    ultimo = mem.get("ultimo_tipo")
    if ultimo in TIPOS:
        return TIPOS[(TIPOS.index(ultimo) + 1) % len(TIPOS)]
    return "carrossel"


def _ja_visto(mem, titulo):
    t = re.sub(r"\W+", " ", (titulo or "").lower()).strip()
    vistos = []
    for chave in ("pautas_propostas", "aprovados", "rejeitados", "fila"):
        for item in mem.get(chave) or []:
            vistos.append(re.sub(r"\W+", " ", str(item.get("titulo") or item.get("manchete") or "").lower()).strip())
    return any(t and (t in v or v in t) for v in vistos if v)


def buscar_estudos_recentes():
    q = ('TITLE_ABS:("GLP-1" OR tirzepatide OR semaglutide OR retatrutide) '
         'AND (FIRST_PDATE:[2025-01-01 TO 2026-12-31])')
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=" +
           urllib.parse.quote(q) +
           "&format=json&pageSize=8&resultType=core&sort=FIRST_PDATE_D%20desc")
    _, _, data = fetch(url, timeout=15, accept="application/json")
    payload = json.loads(data.decode("utf-8", "ignore"))
    out = []
    for r in (payload.get("resultList") or {}).get("result") or []:
        out.append({
            "titulo": r.get("title") or "",
            "autores": r.get("authorString") or "",
            "revista": ((r.get("journalInfo") or {}).get("journal") or {}).get("title") or "",
            "ano": r.get("pubYear") or "",
            "doi": r.get("doi") or "",
            "resumo": clean_text(r.get("abstractText") or "")[:900],
        })
    return [e for e in out if e["titulo"]]


def chamar_modelo(mensagens, timeout=240):
    body = json.dumps({
        "model": MODEL, "messages": mensagens, "stream": False,
        "options": {"temperature": 0.35, "num_ctx": 16384},
    }).encode("utf-8")
    req = urllib.request.Request(
        OLLAMA_URL + "/api/chat", data=body,
        headers={"Content-Type": "application/json", "User-Agent": UA})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        payload = json.loads(resp.read().decode("utf-8", "ignore"))
    return ((payload.get("message") or {}).get("content") or "").strip()


def _extrair_json(texto):
    m = re.search(r"```(?:spec-json|json)?\s*(\{.*?\})\s*```", texto or "", re.S)
    bruto = m.group(1) if m else (texto or "")
    inicio, fim = bruto.find("{"), bruto.rfind("}")
    if inicio < 0 or fim <= inicio:
        return None
    try:
        return json.loads(bruto[inicio:fim + 1])
    except Exception:
        return None


MARCAS = {
    "viviomed": {"tema": "viviomed", "handle": "@vivio.med", "swatch": "lima", "theme": "viviomed"},
    "webdiet": {"tema": None, "handle": "@webdiet.com.br", "swatch": "grafite", "theme": "webdiet"},
    "rabisco": {"tema": None, "handle": "@vicmartellacci", "swatch": "claro", "theme": "nanquim"},
}


def _link_do_post(tipo, spec, marca="viviomed"):
    import base64
    m = MARCAS.get(marca) or MARCAS["viviomed"]
    spec = dict(spec or {})
    spec.pop("tipo", None)
    if m["tema"]:
        spec["tema"] = m["tema"]
    else:
        spec.pop("tema", None)
    spec["handle"] = m["handle"]
    spec["swatch"] = m["swatch"]
    enc = base64.urlsafe_b64encode(
        json.dumps(spec, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
    if tipo == "texto" or (marca == "rabisco" and tipo in SPEC_TIPO):
        params = {"text": spec.get("text", ""), "theme": m["theme"],
                  "format": spec.get("format", "story" if tipo in SPEC_TIPO else "post")}
        if marca != "rabisco":
            params["handle"] = m["handle"]
        return f"./#texto?{urllib.parse.urlencode(params)}"
    if tipo in SPEC_TIPO:
        spec["formato"] = "story"
        enc = base64.urlsafe_b64encode(
            json.dumps(spec, ensure_ascii=False).encode("utf-8")).decode().rstrip("=")
        return f"./#cartao?spec={enc}"
    return f"./#{tipo}?spec={enc}"


def montar_proposta(mem, estudos, web, chamar_modelo_fn=None):
    """Escolhe a pauta mais forte e gera a proposta completa.
    Com modelo: ele escreve. Sem modelo: proposta determinística a
    partir do estudo, marcada como tal, para a fila nunca ficar muda."""
    tipo = proximo_tipo(mem)
    candidatos = [e for e in estudos if not _ja_visto(mem, e["titulo"])] or estudos
    if not candidatos:
        raise RuntimeError("Nenhum estudo recente encontrado para propor pauta agora.")
    estudo = candidatos[0]
    prefs = "; ".join(mem.get("preferencias") or []) or "nenhuma registrada"
    rejeitados = "; ".join(
        f"{r.get('titulo', '')} ({r.get('motivo', 'sem motivo')})"
        for r in (mem.get("rejeitados") or [])[-5:]) or "nenhum"
    contexto = "\n".join(
        f"{i+1}. {e['titulo']} — {e['revista']} {e['ano']} doi:{e['doi']}\n   {e['resumo']}"
        for i, e in enumerate(candidatos[:5]))
    web_txt = "\n".join(
        f"- {r['titulo']} ({r['url']}): {r['trecho']}" for r in (web or {}).get("resultados", [])[:4])
    prompt = [
        {"role": "system", "content": (
            "Você é o Ême, agente local da VivioMed. Tema VivioMed sempre. Manchete nunca "
            "promete mais que o estudo, sem clickbait, número só com fonte do contexto, "
            "nada de rótulo clínico em pessoas. Responda SÓ com um JSON válido, sem markdown, "
            "neste formato: {\"manchete\":\"...\",\"numero\":\"...\",\"fonte\":\"revista ano doi\","
            "\"legenda\":\"...\",\"cena_foto\":\"english editorial scene, object close up\",\"spec\":{\"tipo\":\"" + tipo + "\",\"tema\":\"viviomed\","
            "\"handle\":\"@vivio.med\",\"layout\":\"cartao\",\"swatch\":\"lima\",\"formato\":\"post\","
            "\"capa\":{\"tag\":\"Estudo · Revista Ano\",\"headline\":\"...\",\"sub\":\"...\"},\"legenda\":\"...\"}} "
            "Se o tipo for carrossel, inclua slides (uma foto distinta por tela é buscada pelo Ême); "
            "se reels ou story, spec de cartão com formato story e slides curtos de leitura; "
            "se texto, spec com text/theme/format. A foto é escolhida e injetada pelo Ême, "
            "você só descreve a cena editorial em cena_foto, em inglês, objeto em close, sem gente sorrindo.")},
        {"role": "user", "content": (
            f"Tipo desta rodada (intercalação): {tipo}. Preferências do Victor: {prefs}. "
            f"Rejeitados recentes, evite repetir: {rejeitados}.\n\nESTUDOS:\n{contexto}\n\nWEB:\n{web_txt}\n\n"
            "Escolha a pauta mais forte e monte a proposta completa.")},
    ]
    proposta = None
    if chamar_modelo_fn is not None:
        proposta = _extrair_json(chamar_modelo_fn(prompt))
    if not proposta or not proposta.get("manchete"):
        proposta = {
            "manchete": estudo["titulo"][:110],
            "numero": "",
            "fonte": f"{estudo['revista']} {estudo['ano']} doi:{estudo['doi']}".strip(),
            "legenda": f"{estudo['titulo']}\n\nFonte: {estudo['revista']} {estudo['ano']}. {estudo['doi']}",
            "spec": {"tipo": tipo, "tema": "viviomed", "handle": "@vivio.med",
                     "layout": "cartao", "swatch": "lima", "formato": "post",
                     "capa": {"tag": f"Estudo · {estudo['revista']} {estudo['ano']}",
                              "headline": estudo["titulo"][:110], "sub": estudo["autores"][:90]},
                     "legenda": estudo["titulo"]},
            "sem_modelo": True,
        }
    spec = proposta.get("spec") or {}
    spec["tipo"] = tipo
    if proposta.get("legenda") and not spec.get("legenda"):
        spec["legenda"] = proposta["legenda"]
    return {
        "id": uuid.uuid4().hex[:12],
        "criado_em": datetime.now().isoformat(timespec="seconds"),
        "status": "aguardando",
        "tipo": tipo,
        "titulo": estudo["titulo"],
        "manchete": proposta.get("manchete") or estudo["titulo"],
        "numero": proposta.get("numero") or "",
        "fonte": proposta.get("fonte") or f"{estudo['revista']} {estudo['ano']} doi:{estudo['doi']}",
        "legenda": proposta.get("legenda") or spec.get("legenda") or "",
        "spec": spec,
        "cena_foto": proposta.get("cena_foto") or "",
        "link": _link_do_post(tipo, spec),
        "sem_modelo": bool(proposta.get("sem_modelo")),
    }


def _notificar(titulo, texto):
    try:
        subprocess.run(
            ["osascript", "-e",
             f'display notification "{texto}" with title "{titulo}"'],
            timeout=5, capture_output=True)
    except Exception:
        pass


def anexar_midia(proposta, fotos_fn=None, reels_fn=None):
    """Entrega completa: foto escolhida injetada no spec, alternativas,
    fotos distintas por tela e, se o formato for Reels, o vídeo pronto.
    Falha de mídia vira aviso honesto na proposta, nunca trava a pauta."""
    proposta = dict(proposta)
    tipo = proposta.get("tipo")
    if midia is None:
        proposta["midia"] = {"aviso": "midia_local.py não está ao lado do agente; proposta só com texto."}
        return proposta
    if tipo == "texto":
        proposta["midia"] = {"aviso": "Texto no traço vive da frase e do traço; sem foto de banco."}
        return proposta
    cena = midia.cena_editorial(
        (proposta.get("manchete") or "") + " " + (proposta.get("titulo") or ""),
        proposta.get("cena_foto") or "")
    midia_info = {"cena": cena}
    try:
        busca = (fotos_fn or (lambda q: midia.buscar_fotos_pontuadas(q, quantas=8)))(cena)
        escolhida = busca["escolhida"]
        proposta["spec"] = midia.injetar_foto_no_spec(proposta.get("spec"), escolhida)
        proposta["link"] = _link_do_post(tipo, proposta["spec"])
        midia_info.update({
            "foto": escolhida,
            "alternativas": busca.get("alternativas") or [],
            "fotos_telas": [f.get("url_local") or f["url"] for f in busca.get("fotos") or []],
            "bancos": busca.get("bancos") or [],
        })
    except Exception as e:
        midia_info["aviso_foto"] = f"Foto não entrou nesta rodada: {e}"
    if tipo == "reels":
        fotos = midia_info.get("fotos_telas") or []
        if fotos:
            try:
                video = (reels_fn or (lambda: midia.render_reels(
                    proposta.get("spec"), fotos,
                    manchete=proposta.get("manchete") or "",
                    numero=proposta.get("numero") or "",
                    fonte=proposta.get("fonte") or "")))()
                video = {**video, "url": "/midia/" + video["nome"]}
                midia_info["video"] = video
            except Exception as e:
                midia_info["aviso_video"] = f"Reels não renderizou nesta rodada: {e}"
        else:
            midia_info["aviso_video"] = "Sem foto, o Reels não renderiza. Gere a imagem local ou busque outra cena."
    proposta["midia"] = midia_info
    return proposta


def rodar_pauta_agora(memoria_path=None, estudos_fn=None, web_fn=None, modelo_fn=None, notificar=True, fotos_fn=None, reels_fn=None):
    """Uma rodada completa: busca, escolhe, propõe e enfileira."""
    with _mem_lock:
        if _agent_state["rodando"]:
            return {"ok": False, "erro": "O Ême já está rodando uma pauta."}
        _agent_state["rodando"] = True
    try:
        mem = carregar_memoria(memoria_path)
        estudos = (estudos_fn or buscar_estudos_recentes)()
        try:
            web = (web_fn or buscar_web)("GLP-1 obesidade endocrinologia estudo novo notícia")
        except Exception:
            web = {"resultados": []}
        fn = modelo_fn
        if fn is None:
            try:
                fn = lambda msgs: chamar_modelo(msgs)  # noqa: E731
                proposta = montar_proposta(mem, estudos, web, fn)
            except Exception:
                proposta = montar_proposta(mem, estudos, web, None)
        else:
            proposta = montar_proposta(mem, estudos, web, fn)
        proposta = anexar_midia(proposta, fotos_fn=fotos_fn, reels_fn=reels_fn)
        with _mem_lock:
            mem = carregar_memoria(memoria_path)
            mem["fila"] = [p for p in mem["fila"] if p.get("status") == "aguardando"] + [proposta]
            mem["pautas_propostas"] = (mem["pautas_propostas"] + [{
                "titulo": proposta["titulo"], "manchete": proposta["manchete"],
                "tipo": proposta["tipo"], "em": proposta["criado_em"]}])[-60:]
            salvar_memoria(mem, memoria_path)
            _agent_state["ultima_rodada"] = proposta["criado_em"]
            _agent_state["ultimo_erro"] = None
        if notificar:
            _notificar("Ême · pauta nova", proposta["manchete"][:120])
        return {"ok": True, "proposta": proposta}
    except Exception as e:
        _agent_state["ultimo_erro"] = str(e)
        return {"ok": False, "erro": str(e)}
    finally:
        _agent_state["rodando"] = False


def decidir_fila(item_id, decisao, motivo="", memoria_path=None):
    with _mem_lock:
        mem = carregar_memoria(memoria_path)
        item = next((p for p in mem["fila"] if p.get("id") == item_id), None)
        if not item:
            return {"ok": False, "erro": "Essa pauta não está mais na fila."}
        mem["fila"] = [p for p in mem["fila"] if p.get("id") != item_id]
        registro = {**item, "decidido_em": datetime.now().isoformat(timespec="seconds")}
        if decisao == "aprovar":
            mem["aprovados"] = (mem["aprovados"] + [registro])[-60:]
            mem["ultimo_tipo"] = item.get("tipo") or mem.get("ultimo_tipo")
        else:
            registro["motivo"] = str(motivo or "sem motivo")[:300]
            mem["rejeitados"] = (mem["rejeitados"] + [registro])[-60:]
            if motivo:
                mem["preferencias"] = (mem["preferencias"] + [f"Evitar: {motivo}"]) [-30:]
        salvar_memoria(mem, memoria_path)
        return {"ok": True, "item": registro, "link": item.get("link")}


def status_agente(memoria_path=None):
    mem = carregar_memoria(memoria_path)
    agora = datetime.now()
    horarios = sorted((mem.get("config") or {}).get("horarios") or [])
    proximas = [h for h in horarios if h > agora.strftime("%H:%M")]
    return {
        "ok": True,
        "versao": VERSAO_AJUDANTE,
        "endpoints": ENDPOINTS,
        "ligado": bool((mem.get("config") or {}).get("ligado", True)),
        "rodando": _agent_state["rodando"],
        "horarios": horarios,
        "ultima_rodada": _agent_state["ultima_rodada"],
        "proxima_rodada": (proximas[0] if proximas else (horarios[0] + " (amanhã)" if horarios else None)),
        "ultimo_erro": _agent_state["ultimo_erro"],
        "ultimo_tipo": mem.get("ultimo_tipo"),
        "proximo_tipo": proximo_tipo(mem),
        "fila": [p for p in mem["fila"] if p.get("status") == "aguardando"],
        "memoria_em": str(Path(memoria_path) if memoria_path else MEMORY_FILE),
        "aviso": "A autonomia vale enquanto o ajudante local estiver rodando neste Mac.",
    }


def _agendador():
    while True:
        time.sleep(30)
        try:
            mem = carregar_memoria()
            cfg = mem.get("config") or {}
            if not cfg.get("ligado", True):
                continue
            agora = datetime.now()
            slot = agora.strftime("%Y-%m-%d %H:%M")
            if agora.strftime("%H:%M") in (cfg.get("horarios") or []) and slot not in _agent_state["_slots_feitos"]:
                _agent_state["_slots_feitos"].add(slot)
                threading.Thread(target=rodar_pauta_agora, daemon=True).start()
        except Exception:
            pass



# ---------------------------------------------------------------- mídia (Ême)
_jobs = {}
_jobs_lock = threading.Lock()


def _novo_job(fn):
    job_id = uuid.uuid4().hex[:12]
    with _jobs_lock:
        _jobs[job_id] = {"id": job_id, "status": "rodando", "criado_em": datetime.now().isoformat(timespec="seconds")}

    def correr():
        try:
            resultado = fn()
            with _jobs_lock:
                _jobs[job_id].update({"status": "pronto", "resultado": resultado})
        except Exception as e:
            with _jobs_lock:
                _jobs[job_id].update({"status": "erro", "erro": str(e)})
    threading.Thread(target=correr, daemon=True).start()
    return {"ok": True, "job": job_id, "status": "rodando"}


def midia_status():
    if midia is None:
        return {"ok": True, "midia": False,
                "aviso": "midia_local.py não está ao lado do agente-local.py. Copie os dois juntos."}
    return {"ok": True, "midia": True,
            "bancos_foto": midia.bancos_disponiveis(),
            "drawthings": midia.drawthings_disponivel(),
            "drawthings_passo": midia.DRAWTHINGS_PASSO,
            "ffmpeg": bool(shutil.which("ffmpeg")),
            "saidas": str(midia.SAIDAS)}


def _job_imagem(cena, formato):
    r = midia.gerar_ou_fallback(cena, formato)
    if r.get("imagem"):
        r["imagem"] = {**r["imagem"], "url": "/midia/" + r["imagem"]["nome"]}
        r["escolhida"] = {"titulo": "Imagem gerada no Draw Things", "url": r["imagem"]["url"],
                          "url_local": r["imagem"]["url"],
                          "arquivo": r["imagem"]["arquivo"], "banco": "drawthings",
                          "licenca": "local", "nota": 100, "motivos": ["gerada no seu Mac, no gosto VivioMed"]}
    return r


def _job_reels(spec, fotos, payload):
    fotos = [f for f in fotos if f]
    if not fotos:
        cena = midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "")
        busca = midia.buscar_fotos_pontuadas(cena, quantas=8)
        fotos = [f.get("url_local") or f["url"] for f in busca["fotos"]]
    video = midia.render_reels(
        spec, fotos,
        duracao_tela=float(payload.get("duracao_tela") or 6.8),
        manchete=payload.get("manchete") or "",
        numero=payload.get("numero") or "",
        fonte=payload.get("fonte") or "")
    return {**video, "url": "/midia/" + video["nome"]}


def _job_montagem_rabisco(payload):
    video = midia.montar_reels_rabisco(
        payload.get("video") or "",
        payload.get("frase") or payload.get("text") or "",
        respiro_seg=float(payload.get("respiro_seg") or 3))
    return {"ok": True, **video, "url": "/midia/" + video["nome"]}


def _exigir_midia():
    if midia is None:
        raise RuntimeError("Mídia indisponível: midia_local.py não está ao lado do agente-local.py.")


# ---------------------------------------------------------------- servidor
class Handler(SimpleHTTPRequestHandler):
    server_version = "VivioMedLocal/2.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("[agente-local] " + (fmt % args) + "\n")

    def _local_only(self):
        return self.client_address and self.client_address[0] in ("127.0.0.1", "::1")

    def _json(self, code, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "http://127.0.0.1:8765")
        self.end_headers()
        self.wfile.write(body)

    def _servir_midia(self, nome):
        nome = urllib.parse.unquote(nome)
        if midia is None or not re.match(r"^[A-Za-z0-9._-]+$", nome):
            return self._json(404, {"ok": False, "erro": "Arquivo de mídia não encontrado."})
        arquivo = (midia.SAIDAS / nome).resolve()
        if midia.SAIDAS.resolve() not in arquivo.parents or not arquivo.is_file():
            return self._json(404, {"ok": False, "erro": "Arquivo de mídia não encontrado."})
        tipos = {".mp4": "video/mp4", ".png": "image/png", ".jpg": "image/jpeg",
                 ".jpeg": "image/jpeg", ".webp": "image/webp"}
        tamanho = arquivo.stat().st_size
        inicio, fim, codigo = 0, tamanho - 1, 200
        faixa = self.headers.get("Range") or ""
        m = re.match(r"bytes=(\d*)-(\d*)$", faixa)
        if m and (m.group(1) or m.group(2)):
            inicio = int(m.group(1)) if m.group(1) else 0
            fim = int(m.group(2)) if m.group(2) else tamanho - 1
            fim = min(fim, tamanho - 1)
            codigo = 206
        dados = arquivo.read_bytes()[inicio:fim + 1]
        self.send_response(codigo)
        self.send_header("Content-Type", tipos.get(arquivo.suffix.lower(), "application/octet-stream"))
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Accept-Ranges", "bytes")
        if codigo == 206:
            self.send_header("Content-Range", f"bytes {inicio}-{fim}/{tamanho}")
        self.end_headers()
        self.wfile.write(dados)

    def do_GET(self):
        path = urllib.parse.urlparse(self.path).path
        if path in ("/api/agente/status", "/api/agente/memoria"):
            if not self._local_only():
                return self._json(403, {"ok": False, "erro": "Só aceito conexão local."})
            if path.endswith("/status"):
                return self._json(200, status_agente())
            mem = carregar_memoria()
            return self._json(200, {"ok": True, "memoria": {
                "ultimo_tipo": mem.get("ultimo_tipo"),
                "proximo_tipo": proximo_tipo(mem),
                "preferencias": mem.get("preferencias") or [],
                "aprovados": len(mem.get("aprovados") or []),
                "rejeitados": (mem.get("rejeitados") or [])[-5:],
            }})
        if path == "/api/midia/status" or path.startswith("/api/midia/job/"):
            if not self._local_only():
                return self._json(403, {"ok": False, "erro": "Só aceito conexão local."})
            if path == "/api/midia/status":
                return self._json(200, midia_status())
            job = _jobs.get(path.rsplit("/", 1)[-1])
            if not job:
                return self._json(404, {"ok": False, "erro": "Esse trabalho de mídia não existe mais."})
            return self._json(200, {"ok": True, **job})
        if path.startswith("/midia/"):
            if not self._local_only():
                return self._json(403, {"ok": False, "erro": "Só aceito conexão local."})
            return self._servir_midia(path[len("/midia/"):])
        if path == "/api/status":
            if not self._local_only():
                return self._json(403, {"ok": False, "erro": "Só aceito conexão local."})
            return self._json(200, {"ok": True, "agente": "vivio-med-local",
                                    "versao": VERSAO_AJUDANTE, "endpoints": ENDPOINTS,
                                    "ferramentas": ["buscar_web", "abrir_pagina", "buscar_fotos", "gerar_imagem_local", "gerar_reels"]})
        return super().do_GET()

    def do_POST(self):
        path = urllib.parse.urlparse(self.path).path
        fila_match = re.match(r"^/api/agente/fila/([A-Za-z0-9_-]+)/(aprovar|rejeitar)$", path)
        if path not in ("/api/buscar", "/api/abrir", "/api/fotos",
                        "/api/midia/foto", "/api/midia/gerar-imagem", "/api/midia/reels",
                        "/api/midia/videos-recentes", "/api/midia/montagem-rabisco",
                        "/api/agente/rodar", "/api/agente/memoria", "/api/agente/config") and not fila_match:
            return self._json(404, {"ok": False, "codigo": "endpoint_desconhecido",
                                    "versao": VERSAO_AJUDANTE, "erro": "Endpoint desconhecido."})
        if not self._local_only():
            return self._json(403, {"ok": False, "erro": "Só aceito conexão local (127.0.0.1)."})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > MAX_BODY:
                raise ValueError("Pedido vazio ou grande demais.")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if path == "/api/buscar":
                result = buscar_web(payload.get("consulta"))
            elif path == "/api/abrir":
                result = abrir_pagina(payload.get("url"))
            elif path == "/api/fotos":
                result = buscar_fotos(payload.get("consulta"))
            elif path == "/api/midia/foto":
                _exigir_midia()
                cena = midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "")
                r = midia.buscar_fotos_pontuadas(cena, quantas=8)
                return self._json(200, {"ok": True, "cena": cena, **r})
            elif path == "/api/midia/gerar-imagem":
                _exigir_midia()
                cena = midia.cena_editorial(payload.get("texto") or "", payload.get("cena") or "")
                formato = payload.get("formato") or "post"
                return self._json(200, _novo_job(lambda: _job_imagem(cena, formato)))
            elif path == "/api/midia/reels":
                _exigir_midia()
                spec = payload.get("spec") or {}
                fotos = payload.get("fotos") or ([payload["foto"]] if payload.get("foto") else [])
                return self._json(200, _novo_job(lambda: _job_reels(spec, fotos, payload)))
            elif path == "/api/midia/videos-recentes":
                _exigir_midia()
                return self._json(200, {"ok": True, "videos": midia.videos_recentes()})
            elif path == "/api/midia/montagem-rabisco":
                _exigir_midia()
                if not str(payload.get("frase") or payload.get("text") or "").strip():
                    raise ValueError("Falta a frase do Rabisco para montar o reel.")
                if not str(payload.get("video") or "").strip():
                    raise ValueError("Escolha o vídeo local (o clipe do LTX) para montar.")
                return self._json(200, _novo_job(lambda: _job_montagem_rabisco(payload)))
            elif path == "/api/agente/rodar":
                if _agent_state["rodando"]:
                    return self._json(200, {"ok": True, "rodando": True,
                                            "aviso": "O Ême já está preparando uma pauta."})
                threading.Thread(target=rodar_pauta_agora, daemon=True).start()
                return self._json(200, {"ok": True, "rodando": True,
                                        "aviso": "Ême buscando pauta agora, com foto e mídia. A proposta entra na fila de aprovação."})
            elif fila_match:
                decisao = "aprovar" if fila_match.group(2) == "aprovar" else "rejeitar"
                result = decidir_fila(fila_match.group(1), decisao, payload.get("motivo") or "")
                return self._json(200 if result.get("ok") else 404, result)
            elif path == "/api/agente/memoria":
                with _mem_lock:
                    mem = carregar_memoria()
                    if payload.get("preferencia"):
                        mem["preferencias"] = (mem["preferencias"] + [str(payload["preferencia"])[:300]])[-30:]
                    if payload.get("ultimo_tipo") in TIPOS:
                        mem["ultimo_tipo"] = payload["ultimo_tipo"]
                    salvar_memoria(mem)
                return self._json(200, {"ok": True, "preferencias": mem["preferencias"],
                                        "ultimo_tipo": mem.get("ultimo_tipo")})
            elif path == "/api/agente/config":
                with _mem_lock:
                    mem = carregar_memoria()
                    if "ligado" in payload:
                        mem["config"]["ligado"] = bool(payload["ligado"])
                    horarios = payload.get("horarios")
                    if isinstance(horarios, list):
                        mem["config"]["horarios"] = [
                            h for h in horarios
                            if isinstance(h, str) and re.match(r"^([01]\d|2[0-3]):[0-5]\d$", h)][:6]
                    salvar_memoria(mem)
                return self._json(200, status_agente())
            return self._json(200, {"ok": True, **result})
        except ValueError as e:
            return self._json(400, {"ok": False, "erro": str(e)})
        except Exception as e:
            return self._json(502, {"ok": False, "erro": str(e) or "A ferramenta falhou agora. Tente de novo."})


def main():
    ap = argparse.ArgumentParser(description="Ajudante local do chat VivioMed")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--directory", default=str(Path(__file__).resolve().parent))
    args = ap.parse_args()

    class BoundHandler(Handler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=args.directory, **kw)

    server = ThreadingHTTPServer(("127.0.0.1", args.port), BoundHandler)
    threading.Thread(target=_agendador, daemon=True).start()
    print(f"Ême (VivioMed local) em http://127.0.0.1:{args.port}/ (app + ferramentas de busca)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
