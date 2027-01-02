"""Gera os dados das câmaras e assembleias do SAPL para o site: um arquivo por casa.

    python exporta_casas.py saida/sapl-2026-12-01.json

Saídas: site/dados/casas.js (lista das casas) e site/dados/casas/<casa>.js (nomes e votações).
Cada casa leva o próprio período (`ini`, `fim` = última votação): o recesso começa em dias
diferentes. Ficam de fora:
- votação em que a soma dos votos não bate com o placar oficial;
- voto `semreg` (a fonte não permite dizer se a pessoa faltou ou presidiu a sessão);
- emendas impositivas: são dezenas por sessão, uma por vereador, e inflariam a conta de faltas.
"""

import json
import re
import sys
from pathlib import Path

DADOS = Path(__file__).resolve().parent.parent / "site" / "dados"
IMPOSITIVA = re.compile(r"impositiva", re.I)


def limpa(t):
    return " ".join(re.sub(r"[<>\"&]", " ", t or "").split())


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def casa(c):
    cargo = "ver" if c["municipio"] else "est"
    vot, fora = [], {"placar": 0, "impositiva": 0}
    for v in c["votacoes"]:
        motivo = "impositiva" if IMPOSITIVA.search(v["materia"]) else None if v["conferencia_ok"] else "placar"
        if motivo:
            fora[motivo] += 1
            continue
        meus = [x for x in v["votos"] if x["voto"] != "semreg"]
        vot.append({"id": v["id"], "k": c["casa"], "casa": cargo, "d": v["data"], "t": v["materia"], "f": v["ementa"] or v["materia"], "em": "",
                    "s": None, "pa": None, "r": {True: "Aprovado", False: "Rejeitado"}.get(v["aprovada"], v["resultado_oficial"] or "Não informado"), "url": v["fonte"],
                    "vt": {x["politico_id"]: x["voto"] for x in meus}, "fd": {x["politico_id"]: x["falta_detalhe"] for x in meus if x["falta_detalhe"]}})
    usados = {p for v in vot for p in v["vt"]}
    pol = [{"id": p["id"], "n": limpa(p["nome"]), "c": cargo, "p": limpa(p["partido"]), "uf": c["uf"], **({"cid": c["municipio"]} if c["municipio"] else {}),
            "email": p["email"], "pag": p["pagina"]} for p in c["politicos"] if p["id"] in usados]
    return {"politicos": pol, "votacoes": vot[::-1]}, fora


def main():
    lista, pasta = [], DADOS / "casas"
    pasta.mkdir(exist_ok=True)
    for a in pasta.glob("*.js"):
        a.unlink()
    dados = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    for c in dados["casas"]:
        d, fora = casa(c)
        print(f"{c['casa']}: {len(d['votacoes'])} votações, {len(d['politicos'])} nomes; fora: {fora}")
        if not d["votacoes"]:
            continue
        d = {"ini": dados["periodo"]["inicio"], "fim": max(v["d"] for v in d["votacoes"]), **d}
        lista.append({"k": c["casa"], "uf": c["uf"], "m": c["municipio"], "c": "ver" if c["municipio"] else "est"})
        (pasta / f"{c['casa']}.js").write_text(f"(window.DADOS_CASA??={{}})[{js(c['casa'])}]={js(d)};\n", encoding="utf-8")
    lista.sort(key=lambda k: k["m"] or "")
    (DADOS / "casas.js").write_text(f"window.CASAS={js(lista)};\n", encoding="utf-8")
    print(len(lista), "casas no site")


if __name__ == "__main__":
    main()
