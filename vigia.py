#!/usr/bin/env python3
"""Vigia do corte silencioso por IA no Brasil.

Lê o Google News (RSS) com buscas em português, pontua sinais de
congelamento de contratação / não reposição / corte ligado a IA,
deduplica pelo estado salvo e gera alerta só do que é novo.

Uso:
  python3 vigia.py            # rodada normal
  python3 vigia.py --teste    # teste offline, sem rede
Saída: vigia/estado.json, vigia/alertas.md (só novidades)
Nunca publica nada sozinho: alerta é para a Muse confirmar na fonte.
"""
import hashlib, json, re, sys, unicodedata, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
ESTADO = BASE / "vigia" / "estado.json"
ALERTAS = BASE / "vigia" / "alertas.md"

BUSCAS = [
    "empresa congela contratação inteligência artificial Brasil",
    "não vai repor funcionários inteligência artificial",
    "reduzir quadro inteligência artificial sem demissão",
    "congelamento de vagas IA empresa Brasil",
    "demissões inteligência artificial atendimento Brasil",
    "banco reduz funcionários inteligência artificial",
    "empresa para de contratar IA Brasil",
    "corte silencioso empregos inteligência artificial",
]
SINAIS = {
    "congela contratacao": 4, "congelamento das contratacoes": 4,
    "congelar vagas": 4, "congela vagas": 4, "nao repor": 4,
    "nao vai repor": 4, "sem repor": 4, "para de contratar": 4,
    "parou de contratar": 4, "reduzir quadro": 3, "reducao do quadro": 3,
    "reduzir o quadro": 3, "inteligencia artificial": 2,
    "automacao": 1, "chatbot": 1, "demissao": 1, "demissoes": 1,
    "demite": 2, "funcionarios": 1,
}
FORTES = ["congela", "congelamento", "nao repor", "para de contratar",
          "parou de contratar", "reduzir quadro", "reducao do quadro", "demite"]
NEGATIVOS = ["congelamento de ovulos", "licenca pet", "home office"]
LIMIAR = 5

def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", " ", texto).strip()

def chave(titulo, link):
    base = normalizar(titulo)[:120] or link
    return hashlib.sha256(base.encode()).hexdigest()[:16]

def pontuar(titulo, resumo=""):
    texto = normalizar(titulo + " " + resumo)
    if any(n in texto for n in NEGATIVOS):
        return 0, []
    pontos, achados = 0, []
    for termo, peso in SINAIS.items():
        if normalizar(termo) in texto:
            pontos += peso; achados.append(termo)
    return pontos, achados

def ler_rss(busca):
    q = urllib.parse.quote(busca)
    url = f"https://news.google.com/rss/search?q={q}&hl=pt-BR&gl=BR&ceid=BR:pt-419"
    req = urllib.request.Request(url, headers={"User-Agent": "vigia-corte-silencioso/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raiz = ET.fromstring(r.read())
    itens = []
    for item in raiz.iter("item"):
        itens.append({
            "titulo": (item.findtext("title") or "").strip(),
            "link": (item.findtext("link") or "").strip(),
            "data": (item.findtext("pubDate") or "").strip(),
            "fonte": (item.findtext("source") or "").strip(),
            "busca": busca,
        })
    return itens

def carregar_estado():
    if ESTADO.exists():
        try: return json.loads(ESTADO.read_text(encoding="utf-8"))
        except Exception: pass
    return {"vistos": {}, "ultima_rodada": None}

def rodar(itens):
    estado = carregar_estado()
    novos = []
    for item in itens:
        pontos, sinais = pontuar(item["titulo"])
        if pontos < LIMIAR or not any(f in normalizar(item["titulo"]) for f in FORTES):
            continue
        # só notícia recente (45 dias), quando a data vem no RSS
        try:
            from email.utils import parsedate_to_datetime
            quando = parsedate_to_datetime(item["data"])
            if (datetime.now(timezone.utc) - quando).days > 45:
                continue
        except Exception:
            pass
        k = chave(item["titulo"], item["link"])
        if k in estado["vistos"]:
            continue
        item = {**item, "pontos": pontos, "sinais": sinais, "chave": k}
        estado["vistos"][k] = {"titulo": item["titulo"], "link": item["link"],
                                "visto_em": datetime.now(timezone.utc).isoformat()}
        novos.append(item)
    estado["ultima_rodada"] = datetime.now(timezone.utc).isoformat()
    ESTADO.parent.mkdir(parents=True, exist_ok=True)
    ESTADO.write_text(json.dumps(estado, ensure_ascii=False, indent=2), encoding="utf-8")
    linhas = [f"# Alertas do vigia — {estado['ultima_rodada']}", ""]
    if novos:
        for n in novos:
            linhas += [f"## {n['titulo']}", f"- Fonte: {n['fonte'] or 'não informada'} · {n['data']}",
                       f"- Sinais ({n['pontos']} pts): {', '.join(n['sinais'])}",
                       f"- Link: {n['link']}", "- Confirmar na fonte antes de entrar no site.", ""]
    else:
        linhas.append("Nenhum sinal novo nesta rodada.")
    ALERTAS.write_text("\n".join(linhas), encoding="utf-8")
    return novos

def teste():
    exemplos = [
        {"titulo": "Banco congela contratação e não vai repor funcionários por inteligência artificial",
         "link": "https://exemplo.invalid/1", "data": "", "fonte": "Teste", "busca": "teste"},
        {"titulo": "Empresa inaugura loja e contrata 200 funcionários",
         "link": "https://exemplo.invalid/2", "data": "", "fonte": "Teste", "busca": "teste"},
    ]
    # estado temporário para não sujar o real
    global ESTADO, ALERTAS
    import tempfile
    tmp = Path(tempfile.mkdtemp())
    ESTADO, ALERTAS = tmp / "estado.json", tmp / "alertas.md"
    primeira = rodar(exemplos)
    segunda = rodar(exemplos)  # dedupe: nada novo
    assert len(primeira) == 1, primeira
    assert len(segunda) == 0, segunda
    print("teste ok: 1 sinal novo, dedupe segurou a repetição")

if __name__ == "__main__":
    if "--teste" in sys.argv:
        teste(); sys.exit(0)
    todos, falhas = [], []
    for busca in BUSCAS:
        try: todos += ler_rss(busca)
        except Exception as e: falhas.append(f"{busca}: {e}")
    novos = rodar(todos)
    print(f"rodada: {len(todos)} itens lidos, {len(novos)} sinal(is) novo(s), {len(falhas)} busca(s) falharam")
    for f in falhas: print("falha:", f)
    for n in novos: print("NOVO:", n["titulo"], "|", n["link"])
