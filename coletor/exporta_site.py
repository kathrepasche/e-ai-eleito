"""Gera site/dados/sp.js: os dados reais do piloto de São Paulo no formato do protótipo.

Uso (junta um ou mais JSONs do coletor):
    python exporta_site.py saida/semana-2026-12-01.json

O arquivo gerado vai ao ar com o site (GitHub Pages) quando entra na main. Para publicar,
use sempre --so-conferidos: só passa o texto conferido na fonte oficial (`conferido: true`)
ou lido por uma pessoa (`revisado: true`). Para ver: site/index.html

Com --textos (JSON de linguagem/saida/), junta a frase simples, a explicação e a pauta
de cada votação. O que tem `revisado: false` sai marcado, e o site diz que nenhuma pessoa revisou o texto.

Com --juntar, acrescenta o período novo ao sp.js que já existe, sem recoletar o resto:
    python exporta_site.py saida/semana-2026-12-18.json --textos textos.json --so-conferidos --juntar
"""

import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

from coletor import SENADO, get_json, paginas_camara

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "linguagem"))
from simplificar import CASAS  # noqa: E402

CARGO = {"camara": "dep", "senado": "sen", "cmsp": "ver", "alesp": "est"}
PAGINA_VEREADORES = "https://www.saopaulo.sp.leg.br/vereadores/"
PAGINA_DEPUTADOS = "https://www.al.sp.gov.br/deputado/lista/"
# Quem governa: nome de quem está no cargo, conferido em fonte oficial. Reconferir
# a cada posse, licença ou renúncia. Prefeito: notícias da Câmara Municipal de dez/2026.
# Governador e presidente: reeleitos em 2026 (posses em 6 e 5/1/2027).
EXECUTIVO = [
    {"id": "pf", "n": "Ricardo Nunes", "c": "pref", "p": "MDB", "pag": "https://prefeitura.sp.gov.br/"},
    {"id": "gv", "n": "Tarcísio de Freitas", "c": "gov", "p": "REPUBLICANOS", "pag": "https://www.saopaulo.sp.gov.br/"},
    {"id": "pr", "n": "Lula", "c": "pres", "p": "PT", "pag": "https://www.gov.br/planalto/"},
]


def nome_bonito(nome):
    """"Danilo Do Posto De Saúde" -> "Danilo do Posto de Saúde"."""
    return re.sub(r"(?<= )(Da|De|Do|Das|Dos|E)(?= )", lambda m: m[0].lower(), nome)


def arruma(texto):
    """"PL 752 /2026 , DO EXECUTIVO" -> "PL 752/2026, DO EXECUTIVO" (só espaços)."""
    return re.sub(r"\s+([,/])", r"\1", " ".join((texto or "").split()))


def federais():
    deputados = paginas_camara("deputados", {"siglaUf": "SP"})
    yield from ({"id": f"dep-{d['id']}", "n": d["nome"], "c": "dep", "p": d["siglaPartido"], "email": d.get("email"),
                 "pag": f"https://www.camara.leg.br/deputados/{d['id']}"} for d in deputados)
    lista = get_json(f"{SENADO}/senador/lista/atual.json", {"uf": "SP"})
    for s in lista["ListaParlamentarEmExercicio"]["Parlamentares"]["Parlamentar"]:
        i = s["IdentificacaoParlamentar"]
        yield {"id": f"sen-{i['CodigoParlamentar']}", "n": i["NomeParlamentar"], "c": "sen", "p": i.get("SiglaPartidoParlamentar"),
               "email": i.get("EmailParlamentar"), "pag": i.get("UrlPaginaParlamentar", "").replace("http://", "https://")}


def locais(votacoes):
    """Vereadores e deputados estaduais que aparecem na votação nominal mais recente."""
    for casa, pagina in (("cmsp", PAGINA_VEREADORES), ("alesp", PAGINA_DEPUTADOS)):
        nominais = [v for v in votacoes if v["casa"] == casa and v["nominal"]]
        if nominais:
            for x in max(nominais, key=lambda v: v["data"])["votos"]:
                if x["politico_id"]:
                    yield {"id": x["politico_id"], "n": nome_bonito(x["nome"]), "c": CARGO[casa], "p": x["partido"], "email": None, "pag": pagina}


def texto_simples(item):
    """Explicação em linguagem simples. Sem informação suficiente, os argumentos não vão para o site."""
    t = item["textos"]
    ok = t["informacao_suficiente"]
    return {"f": t["frase_simples"], "h": t.get("como_era_antes", ""), "m": t["o_que_muda"], "a": t["a_favor_diz"] if ok else "", "c": t["contra_diz"] if ok else "",
            "ok": ok, "rev": item["revisado"], "conf": item["revisado"] or item.get("conferido", False)}


def votacao(v, ids, textos):
    item = textos.get(v["id"])
    contexto = CASAS[v["casa"]][1](v)
    meus = [x for x in v["votos"] if x["politico_id"] in ids]
    descricao = v["descricao_oficial"] or ""
    return {
        "id": v["id"], "casa": CARGO[v["casa"]], "d": v["data"],
        "t": arruma(contexto.get("projeto") or v.get("materia")),
        "f": arruma(v.get("materia") if v["casa"] == "cmsp" else descricao),
        "em": arruma(contexto.get("ementa_projeto")),
        "s": texto_simples(item) if item and item.get("textos") else None,
        "pa": (item or {}).get("pauta"),
        "r": (item or {}).get("resultado") or {True: "Aprovado", False: "Rejeitado"}.get(v.get("aprovada"), "Não informado"),
        "url": (v.get("fonte_pagina") if v["casa"] in ("camara", "senado", "cmsp") else None) or v["fonte"],
        "vt": {x["politico_id"]: x["voto"] for x in meus},
        "fd": {x["politico_id"]: x["falta_detalhe"] for x in meus if x.get("falta_detalhe")},
    }


def main():
    ap = argparse.ArgumentParser(description="Gera os dados do piloto para o site")
    ap.add_argument("arquivos", nargs="+", help="JSONs gerados pelo coletor")
    ap.add_argument("--textos", nargs="*", default=[], help="JSONs de linguagem/saida/ com os textos simples")
    ap.add_argument("--so-conferidos", action="store_true", help="para publicar: deixa de fora a votação sem texto conferido na fonte oficial")
    ap.add_argument("--juntar", action="store_true", help="acrescenta ao site/dados/sp.js que já existe")
    args = ap.parse_args()
    textos = {i["id"]: i for a in args.textos for i in json.loads(Path(a).read_text(encoding="utf-8"))["itens"]}
    votacoes, presencas, periodos = {}, {}, []
    for a in args.arquivos:
        d = json.loads(Path(a).read_text(encoding="utf-8"))
        periodos.append(d["periodo"])
        votacoes.update({v["id"]: v for v in d["votacoes"]})
        presencas.update({e["id"]: e for e in d.get("presencas", [])})

    destino = RAIZ / "site" / "dados" / "sp.js"
    antes = {"politicos": [], "votacoes": [], "eventos": []}
    if args.juntar:
        t = destino.read_text(encoding="utf-8")
        antes = json.loads(t[t.index("{"):t.rindex("}") + 1])
        periodos.append({"inicio": antes["ini"], "fim": antes["fim"]})
    fixos = {p["id"] for p in EXECUTIVO}
    atuais = {p["id"]: p for p in [*antes["politicos"], *federais(), *locais(votacoes.values())] if p["id"] not in fixos}
    politicos = sorted(atuais.values(), key=lambda p: p["n"])
    ids = {p["id"] for p in politicos}
    nominais = [v for v in votacoes.values() if v["nominal"]]
    with ThreadPoolExecutor(4) as ex:
        vot = list(ex.map(lambda v: votacao(v, ids, textos), nominais))
    if args.so_conferidos:
        vot = [v for v in vot if v["s"] and v["s"]["conf"]]
    for v in vot:
        if v["s"]:
            del v["s"]["conf"]
    vot = list({v["id"]: v for v in [*antes["votacoes"], *vot]}.values())
    eventos = [{
        "id": e["id"], "casa": CARGO[e["casa"]], "tipo": e["tipo"], "d": e["data"], "com": e["comissao"],
        "t": e["titulo"], "tema": e["tema"], "url": e["fonte_pagina"],
        "s": {r["politico_id"]: r["situacao"] for r in e["registros"] if r["politico_id"] in ids},
    } for e in presencas.values()]
    eventos = list({e["id"]: e for e in [*antes["eventos"], *eventos]}.values())
    dados = {
        # fim = última votação, e não a última coleta: no recesso, o Tô de olho mostraria uma semana vazia.
        "ini": min(p["inicio"] for p in periodos), "fim": max((v["d"] for v in vot), default=max(p["fim"] for p in periodos)), "gerado": date.today().isoformat(),
        "politicos": EXECUTIVO + politicos,
        "votacoes": sorted(vot, key=lambda v: (v["d"], v["id"]), reverse=True),
        "eventos": sorted(eventos, key=lambda e: (e["d"], e["id"]), reverse=True),
    }
    destino.parent.mkdir(exist_ok=True)
    corpo = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    destino.write_text(f"window.DADOS_SP={corpo};\n", encoding="utf-8")
    print(f"{len(politicos)} políticos, {len(vot)} votações e {len(eventos)} listas de presença em {destino} ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
