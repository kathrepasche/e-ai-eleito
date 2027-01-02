"""Gera site/dados/brasil.js: deputados federais e senadores dos outros estados, com os votos nas mesmas votações de sp.js.

Uso (rode depois de exporta_site.py, com o mesmo JSON do coletor):
    python exporta_brasil.py saida/semana-2026-12-01.json

Só entram votações que já estão em site/dados/sp.js, ou seja, as que já têm texto conferido.
O que não está nos JSONs passados vem do brasil.js que já existe (par do --juntar de exporta_site.py).
Formato compacto: `votacoes` é a lista de ids e `v` tem uma letra por votação, na mesma ordem
(`codigos` diz o voto e o detalhe da falta; "-" = não estava no cargo).
"""

import argparse
import json
from pathlib import Path

from coletor import SENADO, get_json, paginas_camara

RAIZ = Path(__file__).resolve().parent.parent
LETRAS = "abcdefghijklmnopqrstuvwxyz"


def federais():
    for d in paginas_camara("deputados", {}):
        yield {"id": f"dep-{d['id']}", "n": d["nome"], "c": "dep", "p": d["siglaPartido"], "uf": d["siglaUf"], "email": d.get("email"),
               "pag": f"https://www.camara.leg.br/deputados/{d['id']}"}
    for s in get_json(f"{SENADO}/senador/lista/atual.json")["ListaParlamentarEmExercicio"]["Parlamentares"]["Parlamentar"]:
        i = s["IdentificacaoParlamentar"]
        yield {"id": f"sen-{i['CodigoParlamentar']}", "n": i["NomeParlamentar"], "c": "sen", "p": i.get("SiglaPartidoParlamentar"),
               "uf": i["UfParlamentar"], "email": i.get("EmailParlamentar"), "pag": i.get("UrlPaginaParlamentar", "").replace("http://", "https://")}


def main():
    ap = argparse.ArgumentParser(description="Gera os dados federais dos outros estados para o site")
    ap.add_argument("arquivos", nargs="+", help="JSONs gerados pelo coletor")
    args = ap.parse_args()
    sp = (RAIZ / "site" / "dados" / "sp.js").read_text(encoding="utf-8")
    sp = json.loads(sp[sp.index("{"):sp.rindex("}") + 1])
    no_site = [v for v in sp["votacoes"] if v["casa"] in ("dep", "sen")]
    destino = RAIZ / "site" / "dados" / "brasil.js"
    votos = {}
    if destino.exists():
        t = destino.read_text(encoding="utf-8")
        velho = json.loads(t[t.index("{"):t.rindex("}") + 1])
        for i, vid in enumerate(velho["votacoes"]):
            votos[vid] = {p["id"]: tuple(velho["codigos"][p["v"][i]]) for p in velho["politicos"] if p["v"][i] != "-"}
    novas = set()
    for a in args.arquivos:
        for v in json.loads(Path(a).read_text(encoding="utf-8"))["votacoes"]:
            novas.add(v["id"])
            votos[v["id"]] = {x["politico_id"]: (x["voto"], x.get("falta_detalhe")) for x in v["votos"] if x["politico_id"]}
    faltando = [v["id"] for v in no_site if v["id"] not in votos]
    if faltando:
        raise SystemExit(f"Votações do site que não estão nos arquivos: {', '.join(faltando)}")
    # Conferência: os políticos de SP têm de bater, voto a voto, com o que já está no site.
    for v in no_site:
        for pid, voto in v["vt"].items() if v["id"] in novas else ():
            if votos[v["id"]].get(pid) != (voto, v["fd"].get(pid)):
                raise SystemExit(f"{v['id']}: o voto de {pid} é diferente do que está em sp.js")
    codigos, politicos = {}, []
    for p in sorted(federais(), key=lambda p: p["n"]):
        if p["uf"] == "SP":
            continue
        letras = ""
        for v in no_site:
            voto = votos[v["id"]].get(p["id"])
            letras += codigos.setdefault(voto, LETRAS[len(codigos)]) if voto else "-"
        politicos.append({**p, "v": letras})
    dados = {"votacoes": [v["id"] for v in no_site], "codigos": {k: list(x) for x, k in codigos.items()}, "politicos": politicos}
    corpo = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    destino.write_text(f"window.DADOS_BR={corpo};\n", encoding="utf-8")
    print(f"{len(politicos)} políticos em {len(no_site)} votações em {destino} ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
