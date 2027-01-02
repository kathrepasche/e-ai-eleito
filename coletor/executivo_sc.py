"""Coletor de quem governa em Santa Catarina: governador e prefeitos.

Mesmo formato de ato do executivo.py (sanção, veto), com `uf` e `municipio`. Uso:
    python executivo_sc.py --inicio 2026-12-01 --fim 2026-12-31 --municipios Florianópolis

Fontes oficiais (nenhuma usa IA):
  governador   e-Legis da ALESC: a página de cada projeto aprovado traz o número e a data
               da lei; os vetos são as "Mensagens de Veto" (tipo 10)
  prefeitos    dados.ciga.sc.gov.br: dados abertos do Diário Oficial dos Municípios (DOM/SC),
               com o texto completo de cada ato, em ZIPs por período do dia

Cuidados:
  - dados.ciga.sc.gov.br pede 10 s entre acessos e proíbe a /api/ no robots.txt: usamos só
    as páginas /dataset/. Os ZIPs ficam em coletor/cache (um mês leva uns 15 minutos).
  - O portal tem buracos: em dezembro de 2026 faltou o arquivo do fim do dia em 7 dias úteis, e com ele
    10 leis de Florianópolis (11.694 a 11.703). O coletor avisa; não publicar contagem total
    de leis enquanto houver buraco.
  - Cidades com diário próprio dentro do DOM/SC (como Florianópolis) vêm em
    `edicoes_ordinarias_exclusivas`; as outras, em `autopublicacoes` e `edicao_ordinaria`.
  - O DOM/SC traz as leis sancionadas. Não achamos nele, em dezembro de 2026, mensagem de veto do
    prefeito de Florianópolis: veto total só chega à Câmara, que barra robôs. Não dizer
    que o prefeito "não vetou nada".
  - A ALESC não informa quem assinou a lei estadual: `assinado_por` sai vazio.
  - Lei promulgada pela Assembleia ou pela Câmara não é sanção: sai como "derrubado" quando
    a fonte cita o veto, ou fica de fora com um aviso.
  - Decretos ainda não entram.
"""

import argparse
import html
import json
import re
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests

import alesc

CIGA = "https://dados.ciga.sc.gov.br"
CACHE = Path(__file__).parent / "cache"
MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]


def _br(d):
    return "-".join(reversed(d.split("/")))


def _ato(**k):
    return {"projeto": None, "assinado_por": None, "interino": False, "motivo_oficial": None, "uf": "SC", "municipio": None, **k}


# ---------- governador ----------
def _celula(pagina, rotulo):
    m = re.search(rf"<th>\s*{rotulo}\s*</th>\s*<td[^>]*>(.*?)</td>", pagina, re.S)
    return alesc._t(m[1]) if m else ""


def _n(ato):
    return int(ato["id"].rsplit("-", 1)[1])


def governador(ini, fim):
    # A lei sai até 15 dias úteis depois da aprovação: procura nos projetos votados desde 45 dias antes.
    antes = (date.fromisoformat(ini) - timedelta(45)).isoformat()
    with ThreadPoolExecutor(4) as ex:
        dias = list(ex.map(lambda s: alesc._get(f"/sessoes-plenarias/{s['id']}/ordem-do-dia"), alesc.sessoes(antes, fim)))
        projetos = {c: n for p in dias for c, n in re.findall(r'<a href="(/proposicoes/\w+)">((?:PL\.?|PLC)/\d+/\d+)</a>', p)}
        paginas = list(ex.map(alesc._get, projetos))
    atos, numeros = [], {}
    for (caminho, projeto), p in zip(projetos.items(), paginas):
        m = re.search(r"Nº 0*(\d+) de (\d\d/\d\d/\d{4})", _celula(p, "Informações"))
        if not m or not ini <= _br(m[2]) <= fim:
            continue
        compl = projeto.startswith("PLC")
        numeros.setdefault(compl, set()).add(int(m[1]))
        obs = _celula(p, "Observação")
        promulgada = re.search(r"promulgad", obs, re.I)
        if promulgada and "veto" not in obs.lower():
            print(f"  aviso: lei {m[1]} promulgada, não sancionada ({obs[:120]})")
            continue
        ementa = re.search(r'<p class="[^"]*fst-italic[^>]*>(.*?)</p>', p, re.S) or re.search(r'<p class="lead[^>]*>(.*?)</p>', p, re.S)
        numero = f"{int(m[1]):,}".replace(",", ".")
        atos.append(_ato(id=f"sc-{'lc' if compl else 'lei'}-{m[1]}", cargo="gov",
                         tipo="derrubado" if promulgada else "sancao_veto" if re.search(r"veto parcial", obs, re.I) else "sancao",
                         data=_br(m[2]), titulo=f"Lei {'Complementar ' if compl else ''}nº {numero}",
                         ementa=alesc._t(ementa[1]) if ementa else None, projeto=projeto.replace("PL./", "PL ").replace("PLC/", "PLC "),
                         fonte=alesc.SITE + caminho))
    # Número menor com data posterior é erro de digitação da fonte: fica de fora até conferir.
    for a in [a for a in atos if any(b["titulo"].rsplit(" ", 1)[0] == a["titulo"].rsplit(" ", 1)[0] and _n(b) > _n(a) and b["data"] < a["data"] for b in atos)]:
        print(f"  aviso: {a['titulo']} com data fora da ordem ({a['data']}), ficou de fora: {a['fonte']}")
        atos.remove(a)
        numeros["Complementar" in a["titulo"]].discard(_n(a))
    for compl, ns in numeros.items():
        faltam = sorted(set(range(min(ns), max(ns) + 1)) - ns)
        if faltam:
            print(f"  aviso: {'leis complementares' if compl else 'leis'} sem registro: {faltam}")
    return atos + _vetos(ini, fim)


def _vetos(ini, fim):
    atos, n = [], 1
    while True:
        p = alesc._get("/proposicoes/processo-legislativo", tipoPropositura=10, inicio=ini, fim=fim, page=n)
        for c in p.split('<div class="card card-alesc mb-3">')[1:]:
            m = re.search(r'<a href="(/proposicoes/\w+)">(MSV/0*(\d+)/(\d{4}))</a>', c)
            ementa = re.search(r'<p class="mb-1 fst-italic[^>]*>(.*?)</p>', c, re.S)
            d = re.search(r"(\d\d/\d\d/\d{4})</div>", c)
            texto = alesc._t(ementa[1]) if ementa else ""
            if not m or not d or not ini <= _br(d[1]) <= fim or not texto.startswith("Veto Total"):
                continue  # veto parcial já aparece na lei
            pr = re.search(r"Projeto de Lei( Complementar)? nº ([\d./]+)", texto)
            atos.append(_ato(id=f"sc-veto-{m[3]}-{m[4]}", cargo="gov", tipo="veto", data=_br(d[1]), titulo=f"Veto total (Mensagem nº {m[3]}/{m[4]})",
                             ementa=texto, projeto=f"{'PLC' if pr[1] else 'PL'} {pr[2]}" if pr else None, fonte=alesc.SITE + m[1]))
        if f"page={n + 1}" not in p:
            return atos
        n += 1


# ---------- prefeitos ----------
def _baixa(ini, fim):
    """Caminhos dos ZIPs do DOM/SC no período. Baixa só o que ainda não está no cache."""
    CACHE.mkdir(exist_ok=True)
    arquivos = []
    for mes in sorted({(date.fromisoformat(ini) + timedelta(k)).strftime("%m-%Y") for k in range((date.fromisoformat(fim) - date.fromisoformat(ini)).days + 1)}):
        r = requests.get(f"{CIGA}/dataset/domsc-publicacoes-de-{mes}", headers=alesc._sessao.headers, timeout=60)
        r.raise_for_status()
        time.sleep(10)
        for url in sorted(set(re.findall(r'https://dados\.ciga\.sc\.gov\.br/[^"]+/download/[^"]+\.zip', r.text))):
            dia = "-".join(re.search(r"(\d{4})_(\d\d)_(\d\d)", url).groups())
            if not ini <= dia <= fim:
                continue
            destino = CACHE / url.rsplit("/", 1)[1]
            if not destino.exists():
                z = requests.get(url, headers=alesc._sessao.headers, timeout=180)
                z.raise_for_status()
                destino.write_bytes(z.content)
                time.sleep(10)
            arquivos.append(destino)
    return arquivos


def _atos_do_zip(arquivo):
    """Todos os atos do ZIP, com o endereço do diário de onde saíram."""
    with zipfile.ZipFile(arquivo) as z:
        d = json.loads(z.read(z.namelist()[0]))
    edicoes = [d.get("edicao_ordinaria") or {}] + (d.get("edicoes_ordinarias_exclusivas") or [])
    for a in d.get("autopublicacoes") or []:
        yield a, a.get("link")
    for e in edicoes:
        for a in e.get("atos") or []:
            yield a, a.get("link") or e.get("url")


def _corpo(texto):
    sem = re.sub(r"(?s)<head>.*?</head>", "", texto or "")
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", sem)).split())


def prefeitos(ini, fim, municipios):
    alvo, atos = {alesc._sem_acento(m): m for m in municipios}, {}
    for arquivo in _baixa(ini, fim):
        for a, fonte in _atos_do_zip(arquivo):
            cidade = alvo.get(alesc._sem_acento(a.get("municipio") or ""))
            if not cidade or a.get("categoria") != "Leis":
                continue
            t = _corpo(a["texto"])
            m = re.search(r"LEI( COMPLEMENTAR)?(?: MUNICIPAL)? N[.ºo°]*\s*([\d.]+),? DE (\d+)[º°]? DE (\w+) DE (\d{4})\.?\s*(.*)", t, re.I)
            if not m or m[4].lower() not in MES:
                print(f"  aviso: não consegui ler {cidade}: {a['titulo']}")
                continue
            d = date(int(m[5]), MES.index(m[4].lower()) + 1, int(m[3])).isoformat()
            if not ini <= d <= fim:
                continue
            if not re.search(r"sanciono|sanciona", t, re.I):
                print(f"  aviso: {cidade}, {a['titulo']} não traz a sanção do prefeito")
                continue
            numero = m[2].strip(".")
            ementa = re.split(r"\s(?:O Povo de|O Prefeito|A Prefeita|Faço saber|Art\. 1)", m[6])[0].strip()
            pr = re.search(r"Projeto de Lei( Complementar)? n[.º°]*\s*([\d.]+)/(\d{4})", t)
            quem = re.search(r"\d{4}\.?\s*([A-ZÀ-Ú][A-ZÀ-Ú ]+?)\s+(PREFEIT[OA][A-ZÀ-Ú ]*)", t)
            chave = alesc._sem_acento(cidade).replace(" ", "-")
            id_ = f"{chave}-{'lc' if m[1] else 'lei'}-{numero.replace('.', '')}"
            # O mesmo ato pode vir em dois ZIPs do dia: a chave evita repetir.
            atos[id_] = _ato(id=id_, cargo="pref", municipio=cidade, tipo="sancao_veto" if re.search(r"\(?VETAD[OA]\)?", t) else "sancao",
                             data=d, titulo=f"Lei {'Complementar ' if m[1] else ''}nº {numero}", ementa=ementa[:600] or None,
                             projeto=f"{'PLC' if pr[1] else 'PL'} {pr[2].replace('.', '')}/{pr[3]}" if pr else None,
                             assinado_por=quem[1].title() if quem else None,
                             interino=bool(quem and "EXERC" in quem[2].upper()), fonte=fonte)
    _avisa_buracos(ini, fim, atos.values())
    return list(atos.values())


def _avisa_buracos(ini, fim, atos):
    """O portal às vezes não publica o ZIP do fim do dia, onde sai o diário da cidade."""
    dias = {re.search(r"(\d{4}_\d\d_\d\d)_1600", a.name)[1] for a in CACHE.glob("*_1600_*.zip")}
    uteis = (date.fromisoformat(ini) + timedelta(k) for k in range((date.fromisoformat(fim) - date.fromisoformat(ini)).days + 1))
    sem = [d.isoformat() for d in uteis if d.weekday() < 5 and d.strftime("%Y_%m_%d") not in dias]
    if sem:
        print(f"  aviso: sem o arquivo do fim do dia em dados.ciga.sc.gov.br: {sem}")
    series = {}
    for a in atos:
        series.setdefault((a["municipio"], "Complementar" in a["titulo"]), set()).add(int(a["id"].rsplit("-", 1)[1]))
    for (cidade, compl), ns in series.items():
        faltam = sorted(set(range(min(ns), max(ns) + 1)) - ns)
        if faltam:
            print(f"  aviso: {cidade}, {'leis complementares' if compl else 'leis'} que faltam na sequência: {faltam}")


def main():
    ap = argparse.ArgumentParser(description="Sanções e vetos do governador e dos prefeitos de SC")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    ap.add_argument("--cargos", default="pref,gov")
    ap.add_argument("--municipios", default="Florianópolis", help="separados por vírgula")
    args = ap.parse_args()
    atos = []
    if "gov" in args.cargos:
        atos += governador(args.inicio, args.fim)
    if "pref" in args.cargos:
        atos += prefeitos(args.inicio, args.fim, [m.strip() for m in args.municipios.split(",")])
    for cargo in ("gov", "pref"):
        tipos = [a["tipo"] for a in atos if a["cargo"] == cargo]
        print(cargo, {t: tipos.count(t) for t in sorted(set(tipos))})
    destino = Path(__file__).parent / "saida" / f"atos-sc-{args.inicio}.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps({"periodo": {"inicio": args.inicio, "fim": args.fim}, "atos": sorted(atos, key=lambda a: (a["data"], a["id"]))}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(atos)} atos em {destino}")


if __name__ == "__main__":
    main()
