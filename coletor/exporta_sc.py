"""Gera site/dados/sc.js: deputados estaduais de Santa Catarina, no formato de sp.js.

    python exporta_sc.py saida/semana-2026-12-01.json --textos textos-alesc-2026-12.json --so-conferidos

Para publicar, use sempre --so-conferidos: o arquivo vai ao ar quando entra na main.
O site junta este arquivo aos dados de sp.js; sem ele, nada de SC aparece.

Duas regras próprias daqui (prometidas à Kathleen em 01/01/2027):
- "semreg" (sem voto registrado), e não "faltou", quando a fonte não permite afirmar a falta:
  sessão sem lista de presença completa, ou quem pode ter presidido a sessão (a presidência não vota).
- "vet": true marca votação de veto, em que "sim" mantém o veto e "não" derruba.
"""

import argparse
import json
from datetime import date
from pathlib import Path

from alesc import DEPUTADOS
from exporta_site import RAIZ, arruma, texto_simples

PAGINA = "https://www.alesc.sc.gov.br/deputados/"


def voto(x, v):
    incerta = not v.get("presenca_publicada") or x.get("pode_ter_presidido")
    return "semreg" if x["voto"] == "falta" and incerta else x["voto"]


def votacao(v, item):
    vt = {x["politico_id"]: voto(x, v) for x in v["votos"]}
    return {
        "id": v["id"], "casa": "est", "d": v["data"], "t": v["materia"], "f": arruma(v["descricao_oficial"]), "em": arruma(v["ementa"]),
        "s": texto_simples(item) if item and item.get("textos") else None, "pa": (item or {}).get("pauta"),
        "r": (item or {}).get("resultado") or {True: "Aprovado", False: "Rejeitado"}.get(v.get("aprovada"), "Não informado"),
        "vet": v["materia"].startswith("MSV/"), "url": v.get("fonte_materia") or v["fonte"], "vt": vt,
        "fd": {x["politico_id"]: "pode_ter_presidido" if x.get("pode_ter_presidido") else x["falta_detalhe"] for x in v["votos"]
               if vt[x["politico_id"]] in ("falta", "semreg") and (x.get("pode_ter_presidido") or x.get("falta_detalhe"))},
    }


def main():
    ap = argparse.ArgumentParser(description="Gera os dados de Santa Catarina para o site")
    ap.add_argument("arquivos", nargs="+", help="JSONs gerados pelo coletor")
    ap.add_argument("--textos", nargs="*", default=[], help="JSONs com os textos simples")
    ap.add_argument("--so-conferidos", action="store_true", help="para publicar: deixa de fora a votação sem texto conferido na fonte oficial")
    args = ap.parse_args()
    textos = {i["id"]: i for a in args.textos for i in json.loads(Path(a).read_text(encoding="utf-8"))["itens"]}
    brutas = {v["id"]: v for a in args.arquivos for v in json.loads(Path(a).read_text(encoding="utf-8"))["votacoes"] if v["casa"] == "alesc" and v["nominal"]}
    vot = [votacao(v, textos.get(i)) for i, v in brutas.items()]
    if args.so_conferidos:
        vot = [v for v in vot if v["s"] and v["s"]["conf"]]
    if not vot:
        raise SystemExit("Nenhuma votação para publicar: sc.js não foi gerado.")
    nomes = {x["politico_id"]: x for v in sorted(brutas.values(), key=lambda v: v["data"]) for x in v["votos"]}
    politicos = [{"id": i, "n": x["nome"], "c": "est", "p": x["partido"], "uf": "SC", "email": DEPUTADOS[x["nome"]][1], "pag": PAGINA}
                 for i, x in sorted(nomes.items(), key=lambda kv: kv[1]["nome"])]
    dados = {"gerado": date.today().isoformat(), "politicos": politicos, "votacoes": sorted(vot, key=lambda v: (v["d"], v["id"]), reverse=True)}
    destino = RAIZ / "site" / "dados" / "sc.js"
    corpo = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    destino.write_text(f"window.DADOS_SC={corpo};\n", encoding="utf-8")
    print(f"{len(politicos)} deputados e {len(vot)} votações em {destino} ({destino.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
