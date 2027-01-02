"""Gera os dados das câmaras e assembleias do SAPL para o site: um arquivo por casa.

    python exporta_casas.py saida/sapl-2026-12-01.json --textos /mnt/project-files/revisao/textos-casas-2026-12.json

Saídas: site/dados/casas.js (lista das casas) e site/dados/casas/<casa>.js (nomes e votações).
Cada casa leva o próprio período (`ini`, `fim` = última votação): o recesso começa em dias
diferentes. Ficam de fora:
- votação em que a soma dos votos não bate com o placar oficial;
- voto `semreg` (a fonte não permite dizer se a pessoa faltou ou presidiu a sessão);
- emendas impositivas: são dezenas por sessão, uma por vereador, e inflariam a conta de faltas.

O arquivo de textos tem um item por matéria (`fonte` = página da matéria): `complemento` ("o projeto
que..."), `pauta`, `veto` e, quando já existem, `como_era_antes`, `o_que_muda`, `a_favor_diz` e
`contra_diz`. A frase é montada com o resultado de cada votação. Só entra o que tem `conferido`.
"""

import argparse
import json
import re
from pathlib import Path

DADOS = Path(__file__).resolve().parent.parent / "site" / "dados"
IMPOSITIVA = re.compile(r"impositiva", re.I)


def limpa(t):
    return " ".join(re.sub(r"[<>\"&]", " ", t or "").split())


def js(x):
    return json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


TURNO = ((re.compile(r"1ª|primeira", re.I), ", na primeira votação"), (re.compile(r"2ª|segunda", re.I), ", na segunda votação"))


def texto(t, v, quem):
    """Texto da votação: a frase sai do complemento conferido mais o resultado oficial."""
    if not t or not t.get("conferido") or v["aprovada"] is None:
        return None
    if t["veto"]:
        if not e_veto(v):
            return None
        parte, c = re.subn(r" \(veto a uma parte\)$", "", t["complemento"])[::-1]
        f = f"{quem} {'manteve' if v['aprovada'] else 'derrubou'} o veto {'a uma parte do' if parte else 'ao'} {c}"
    else:
        turno = next((x for r, x in TURNO if r.search(v["resultado_oficial"] or "")), "")
        f = f"{quem} {'aprovou' if v['aprovada'] else 'rejeitou'}{turno and turno + ','} {t['complemento']}"
    s = {"f": f + "."}
    for k, campo in (("h", "como_era_antes"), ("m", "o_que_muda"), ("a", "a_favor_diz"), ("c", "contra_diz")):
        if t.get(campo):
            s[k] = t[campo]
    return {**s, "ok": t.get("informacao_suficiente", True), "rev": bool(t["revisado"])}


def e_veto(v):
    """Veto em que o resultado combina com a maioria: "sim" mantém e "não" derruba."""
    if not re.search(r"\bveto\b", v["materia"], re.I) or v["aprovada"] is None:
        return False
    sim, nao = (sum(x["voto"] == o for x in v["votos"]) for o in ("sim", "nao"))
    return sim > nao if v["aprovada"] else nao > sim


def casa(c, textos):
    cargo = "ver" if c["municipio"] else "est"
    vot, fora = [], {"placar": 0, "impositiva": 0}
    for v in c["votacoes"]:
        motivo = "impositiva" if IMPOSITIVA.search(v["materia"]) else None if v["conferencia_ok"] else "placar"
        if motivo:
            fora[motivo] += 1
            continue
        t = textos.get(v["fonte_materia"])
        meus = [x for x in v["votos"] if x["voto"] != "semreg"]
        vot.append({"id": v["id"], "k": c["casa"], "casa": cargo, "d": v["data"], "t": v["materia"], "f": v["ementa"] or v["materia"], "em": "",
                    "s": texto(t, v, "A Câmara Municipal" if c["municipio"] else "A Assembleia"), "pa": t and t["pauta"], **({"vet": 1} if e_veto(v) else {}), "r": {True: "Aprovado", False: "Rejeitado"}.get(v["aprovada"], v["resultado_oficial"] or "Não informado"), "url": v["fonte"],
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
    ap = argparse.ArgumentParser()
    ap.add_argument("dados")
    ap.add_argument("--textos")
    args = ap.parse_args()
    dados = json.loads(Path(args.dados).read_text(encoding="utf-8"))
    textos = {t["fonte"]: t for t in json.loads(Path(args.textos).read_text(encoding="utf-8"))} if args.textos else {}
    for c in dados["casas"]:
        d, fora = casa(c, textos)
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
