"""Coletor de quem governa: prefeito de São Paulo, governador de SP e presidente.

Quem governa não vota. O que conta aqui são as decisões sobre leis: sanção, veto
e, no caso do presidente, medida provisória. Uso:
    python executivo.py --inicio 2026-12-01 --fim 2026-12-31

Fontes oficiais (nenhuma usa IA):
  presidente   legis.senado.leg.br: lista de leis e medidas provisórias, texto publicado
               no Diário Oficial e vetos do ano (com a mensagem que explica o motivo)
  governador   API do site da ALESP: tramitações do dia ("Publicada a Lei nº...") e vetos
  prefeito     www.saopaulo.sp.leg.br/iah/fulltext: PDF de cada lei e das razões de veto;
               o SPLegis (ws2.asmx) diz quais projetos voltaram com veto

Cuidados:
  - Nem toda lei do período foi assinada por quem ocupa o cargo. O texto publicado diz
    quem assinou: `assinado_por`, e `interino` quando foi o vice no exercício do cargo.
    Lei que nasce de veto derrubado não é sanção, mesmo com a assinatura do presidente:
    sai com o tipo "derrubado". Outras promulgações do Congresso ficam de fora.
  - A ALESP não informa quem assinou (o site com o texto da lei está fora do ar):
    nesses atos, `assinado_por` sai vazio.
  - Decretos ainda não entram.
Validado em 02/01/2027 com dezembro de 2026. A Lei federal 15.603/2026 não aparecia na
lista do Senado nessa data: o coletor avisa quando falta um número na sequência.
"""

import argparse
import html
import io
import json
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import pdfplumber
import requests

SENADO = "https://legis.senado.leg.br"
ALESP = "https://legis-api-portal-prd.al.sp.gov.br"
CMSP_PDF = "https://www.saopaulo.sp.leg.br/iah/fulltext"
CMSP_WS = "https://splegisws.saopaulo.sp.leg.br/ws/ws2.asmx"
LEI_SP_CONHECIDA = 18594  # 18/12/2026: ponto de partida para achar a lei municipal mais nova
MES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
sessao = requests.Session()
sessao.headers["User-Agent"] = "eaieleito-coletor/0.1"


def _get(url, **params):
    erro = None
    for _ in range(3):
        try:
            r = sessao.get(url, params=params, headers={"Accept": "application/json, text/html, */*"}, timeout=60)
        except (requests.ConnectionError, requests.Timeout) as e:
            erro = e
            continue
        if r.status_code == 404:
            return None
        if r.ok:
            return r
        erro = requests.HTTPError(f"{r.status_code} em {url}")
    raise erro


def _texto(pagina):
    sem = re.sub(r"(?s)<(script|style).*?</\1>", "", pagina)
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", sem)).split())


def _pdf(conteudo):
    with pdfplumber.open(io.BytesIO(conteudo)) as p:
        return " ".join(" ".join((g.extract_text() or "") for g in p.pages).split())


def _data(dia, mes, ano):
    return date(int(ano), MES.index(mes.lower()) + 1, int(dia)).isoformat()


def _br(d):
    return "-".join(reversed(d.split("/")))


def _ato(**k):
    return {"projeto": None, "assinado_por": None, "interino": False, "motivo_oficial": None, **k}


# ---------- presidente ----------
def _texto_norma(codigo):
    pagina = _get(f"{SENADO}/norma/{codigo}").text
    m = re.search(rf"{codigo}/publicacao/(\d+)", pagina)
    return _texto(_get(f"{SENADO}/norma/{codigo}/publicacao/{m[1]}").text) if m else ""


def _motivo(texto):
    """Trecho da mensagem com a decisão e as razões do veto."""
    m = re.search(r"decidi vetar.*?(?=Essas, Senhor Presidente)", texto)
    return m[0][:6000] if m else None


def _mensagem_de_veto(codigo):
    """(texto da mensagem, foi o vice?) lidos do documento que o Senado recebeu."""
    for d in _get(f"{SENADO}/dadosabertos/processo/documento", codigoMateria=codigo).json():
        if d.get("siglaTipo") == "MENSAGEM" and "VET" in d.get("identificacao", ""):
            t = _pdf(_get(d["urlDocumento"].replace("http://", "https://")).content)
            return t, bool(re.search(r"Vice-Presidente da República, no exercício", t))
    return "", False


def presidente(ini, fim):
    normas, vetos = [], []
    for ano in range(int(ini[:4]), int(fim[:4]) + 1):
        for tipo in ("LEI", "LCP", "MPV"):
            d = _get(f"{SENADO}/dadosabertos/legislacao/lista", tipo=tipo, ano=ano).json()["ListaDocumento"]
            lista = (d.get("documentos") or {}).get("documento") or []
            for x in [lista] if isinstance(lista, dict) else lista:
                if ini <= _br(x["dataassinatura"]) <= fim:
                    normas.append({**x, "sigla": tipo})
        vetos += _get(f"{SENADO}/dadosabertos/materia/vetos/{ano}").json()["ListaVetosAnoCN"]["Vetos"]["Veto"]
    for tipo in ("LEI", "LCP", "MPV"):
        ns = sorted(int(x["numero"]) for x in normas if x["sigla"] == tipo)
        faltam = sorted(set(range(ns[0], ns[-1] + 1)) - set(ns)) if ns else []
        if faltam:
            print(f"  aviso: {tipo} sem registro na lista do Senado: {faltam}")
    por_norma = {(v["MateriaVetada"].get("NormaGerada") or {}).get("CodigoNorma"): v for v in vetos}
    with ThreadPoolExecutor(6) as ex:
        textos = list(ex.map(lambda x: _texto_norma(x["id"]), normas))
    atos = []
    for x, t in zip(normas, textos):
        fecho = t[t.rfind("Brasília,"):][:260].upper()
        # Veto derrubado: o presidente ainda pode promulgar (art. 66, § 5º da Constituição); se não, promulga o presidente do Senado (§ 7º).
        derrubado = bool(re.search(r"rejeitou o veto|promulgo, nos termos do (?:parágrafo|§) ?5º do art\. 66", t, re.I))
        if "ALCOLUMBRE" in fecho or "CONGRESSO NACIONAL" in fecho or "PRESIDENTE DO SENADO" in fecho:
            if not derrubado:
                continue
            tipo, quem, interino = "derrubado", "Presidente do Senado", False
        else:
            tipo = "derrubado" if derrubado else "mp" if x["sigla"] == "MPV" else "sancao_veto" if "(VETADO)" in t else "sancao"
            interino = "ALCKMIN" in fecho
            quem = "Geraldo Alckmin" if interino else "Lula" if "LULA DA SILVA" in fecho else None
            if not quem:
                print(f"  aviso: não reconheci quem assinou {x['normaNome']}")
        v = por_norma.get(x["id"])
        m = re.search(r"veto (?:total|parcial) aposto ao (Projeto de Lei(?: Complementar)?) nº ([\d.]+), de (\d{4})", t)
        projeto = "{Sigla} {Numero}/{Ano}".format(**v["MateriaVetada"]) if v else f"{'PLP' if 'Compl' in m[1] else 'PL'} {m[2].replace('.', '')}/{m[3]}" if m else None
        atos.append(_ato(id=f"br-{x['sigla'].lower()}-{x['numero']}-{x['anoassinatura']}", cargo="pres", tipo=tipo, data=_br(x["dataassinatura"]),
                         titulo=x["normaNome"].split(" de ")[0], ementa=x["ementa"], projeto=projeto, assinado_por=quem, interino=interino,
                         motivo_oficial=_motivo(_mensagem_de_veto(v["Materia"]["Codigo"])[0]) if v and tipo == "sancao_veto" else None,
                         fonte=f"{SENADO}/norma/{x['id']}"))
    for v in vetos:
        if v["Total"] != "Sim" or not ini <= v["DataPublicacao"] <= fim:
            continue
        t, vice = _mensagem_de_veto(v["Materia"]["Codigo"])
        mv = v["MateriaVetada"]
        atos.append(_ato(id=f"br-vet-{v['Materia']['Numero']}-{v['Materia']['Ano']}", cargo="pres", tipo="veto", data=v["DataPublicacao"],
                         titulo=f"Veto {v['Materia']['Numero']}/{v['Materia']['Ano']}", ementa=mv["Ementa"], projeto="{Sigla} {Numero}/{Ano}".format(**mv),
                         assinado_por="Geraldo Alckmin" if vice else "Lula", interino=vice, motivo_oficial=_motivo(t),
                         fonte=f"https://www.congressonacional.leg.br/materias/vetos/-/veto/detalhe/{v['Codigo']}"))
    return atos


# ---------- governador ----------
def governador(ini, fim):
    dias = [(date.fromisoformat(ini) + timedelta(n)).isoformat() for n in range((date.fromisoformat(fim) - date.fromisoformat(ini)).days + 8)]
    with ThreadPoolExecutor(6) as ex:
        listas = list(ex.map(lambda d: _get(f"{ALESP}/notificacao/tramitacoes/{d}"), dias))
    leis = {}
    for r in listas:
        for x in (r.json() if r is not None and r.content else []):
            if re.search(r"Publicada a Lei(?: Complementar)? nº", x["evento"]["descricao"]):
                leis[x["idProcesso"]] = True
    vetos = _get(f"{ALESP}/documento", listaIdTipoDocumento="20,21", dtInicio=ini, dtFim=fim, size=100).json()["content"]
    parciais = {v["processos"][0]["idProcesso"] for v in vetos if v["idTipoDocumento"] == 21}
    atos = []
    for i in leis:
        p = _get(f"{ALESP}/processo/detalhes/principais/{i}").json()
        m = re.match(r"(Lei(?: Complementar)? nº ([\d.]+)), de (\d\d/\d\d/\d{4})", p.get("descricaoNorma") or "")
        if m and ini <= _br(m[3]) <= fim:
            atos.append(_ato(id=f"sp-{'lc' if 'Compl' in m[1] else 'lei'}-{m[2].replace('.', '')}", cargo="gov", tipo="sancao_veto" if i in parciais else "sancao",
                             data=_br(m[3]), titulo=m[1], ementa=p["resumo"], projeto=p["descricao"], fonte=f"https://www.al.sp.gov.br/propositura/?id={i}"))
    for v in vetos:
        p = v["processos"][0]
        if v["idTipoDocumento"] == 20 and v["autorPrincipal"] == "Governador":
            atos.append(_ato(id=f"sp-veto-{v['numero']}-{v['ano']}", cargo="gov", tipo="veto", data=v["dtPublicacao"], titulo=v["descricao"], ementa=p["resumo"],
                             projeto=p["descricao"], fonte=f"https://www.al.sp.gov.br/propositura/?id={p['idProcesso']}"))
    return atos


# ---------- prefeito ----------
def _lei_sp(n):
    r = _get(f"{CMSP_PDF}/leis/L{n}.pdf")
    return _pdf(r.content) if r is not None else None


def prefeito(ini, fim):
    atos, n = [], LEI_SP_CONHECIDA
    while _get(f"{CMSP_PDF}/leis/L{n + 1}.pdf") is not None:
        n += 1
    while True:
        t = _lei_sp(n)
        m = t and re.search(r"LEI Nº ([\d.]+),? DE (\d+)º? DE (\w+) DE (\d{4})", t)
        if not m:
            print(f"  aviso: não consegui ler a lei municipal {n}")
            n -= 1
            continue
        d = _data(m[2], m[3], m[4])
        if d < ini:
            break
        if d <= fim:
            p = re.search(r"projeto de lei nº ([\d]+)/(\d\d)", t, re.I)
            em = re.search(r"\)\s*((?:Altera|Cria|Dispõe|Concede|Denomina|Institui|Oficializa|Fica|Aprova|Autoriza|Revoga|Inclui|Estabelece|Estima|Declara)\b.*?)\s*RICARDO NUNES", t)
            assina = re.search(r"fundação de São Paulo\.\s*([A-ZÀ-Ú ]+?)\s*,?\s*(PREFEITO.*?)(?=[A-Z]{3,} [A-Z]{3,}|$)", t, re.I)
            quem = assina and assina[1].title().strip()
            atos.append(_ato(id=f"cmsp-lei-{n}", cargo="pref", tipo="sancao_veto" if "VETADO" in t.upper() else "sancao", data=d, titulo=f"Lei nº {m[1]}",
                             ementa=em[1] if em else None, projeto=f"PL {p[1]}/20{p[2]}" if p else None,
                             assinado_por=quem, interino="EXERC" in assina[2].upper() if assina else False, fonte=f"{CMSP_PDF}/leis/L{n}.pdf"))
        n -= 1
    dias = [(date.fromisoformat(ini) + timedelta(k)).isoformat() for k in range((date.fromisoformat(fim) - date.fromisoformat(ini)).days + 1)]
    with ThreadPoolExecutor(6) as ex:
        listas = list(ex.map(lambda d: _get(f"{CMSP_WS}/MateriasEventosJSON", dataPesquisa=d).json(), dias))
    for x in {(x["Numero"], x["Ano"]): x for l in listas for x in l if x["Sigla"] == "PL" and any("VETOS" in e["Descricao"] for e in x["Eventos"])}.values():
        url = f"{CMSP_PDF}/veto/VEPL{x['Numero']:04d}-{x['Ano']}.pdf"
        r = _get(url)
        if r is None:
            print(f"  aviso: PL {x['Numero']}/{x['Ano']} voltou com veto, mas não achei as razões")
            continue
        t = _pdf(r.content)
        m, integral = re.search(r"Cidade em (\d\d/\d\d/\d{4})", t), "vetar na íntegra" in t or "veto total" in t.lower()
        if not integral:
            continue  # veto parcial já aparece na lei
        quem = re.search(r"consideração\.\s*([A-ZÀ-Ú ]+?)\s*(Prefeito[^A]*)", t)
        motivo = re.search(r"(Todavia|Entretanto|Contudo|No entanto).*?(?=Na oportunidade|Nessas condições)", t)
        atos.append(_ato(id=f"cmsp-veto-pl-{x['Numero']}-{x['Ano']}", cargo="pref", tipo="veto", data=_br(m[1]), titulo="Veto total", ementa=x["Ementa"],
                         projeto=f"PL {x['Numero']}/{x['Ano']}", assinado_por=quem and quem[1].title(), interino=bool(quem and "exerc" in quem[2].lower()),
                         motivo_oficial=motivo and motivo[0], fonte=url))
    return atos


CARGOS = {"pref": prefeito, "gov": governador, "pres": presidente}


def main():
    ap = argparse.ArgumentParser(description="Sanções, vetos e medidas provisórias de quem governa")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    ap.add_argument("--cargos", default="pref,gov,pres")
    args = ap.parse_args()
    atos = []
    for c in args.cargos.split(","):
        print(c)
        novos = CARGOS[c](args.inicio, args.fim)
        atos += novos
        print("  " + ", ".join(f"{t}: {sum(a['tipo'] == t for a in novos)}" for t in sorted({a["tipo"] for a in novos})), "| interino:", sum(a["interino"] for a in novos))
    destino = Path(__file__).parent / "saida" / f"atos-{args.inicio}.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps({"periodo": {"inicio": args.inicio, "fim": args.fim}, "atos": sorted(atos, key=lambda a: (a["data"], a["id"]))}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(atos)} atos em {destino}")


if __name__ == "__main__":
    main()
