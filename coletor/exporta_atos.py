"""Gera site/dados/atos.js: sanções, vetos e medidas provisórias de prefeito, governador e presidente.

Uso (com o JSON revisado, que junta o que executivo.py coletou e as explicações):
    python exporta_atos.py /mnt/project-files/revisao/atos-2026-12.json --so-conferidos

O que chega à branch main vai ao ar: use sempre --so-conferidos. Ele só deixa passar o texto
conferido na fonte oficial (`conferido`) ou lido por uma pessoa (`revisado`). Se nada estiver
conferido, a lista sai vazia e o site volta a mostrar "Dados em breve" nesses cargos.
"""

import argparse
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser(description="Gera os dados de quem governa para o site")
    ap.add_argument("arquivo")
    ap.add_argument("--so-conferidos", action="store_true")
    ap.add_argument("--destino", default=str(RAIZ / "site" / "dados" / "atos.js"))
    args = ap.parse_args()
    d = json.loads(Path(args.arquivo).read_text(encoding="utf-8"))
    atos = []
    for a in sorted(d["itens"], key=lambda a: (a["data"], a["id"]), reverse=True):
        if args.so_conferidos and not (a["revisado"] or a.get("conferido")):
            continue
        t = a["textos"]
        atos.append({"id": a["id"], "c": a["cargo"], "t": a["tipo"], "d": a["data"], "ti": a["titulo"], "pr": a["projeto"], "em": a["ementa"],
                     "q": a["assinado_por"], "vice": a["interino"], "pa": a["pauta"], "url": a["fonte"],
                     "s": {"f": t["frase_simples"], "h": t["como_era_antes"], "m": t["o_que_muda"], "a": t["a_favor_diz"], "c": t["contra_diz"],
                           "ok": t["informacao_suficiente"], "rev": a["revisado"]}})
    dados = {"ini": d["periodo"]["inicio"], "fim": d["periodo"]["fim"], "atos": atos}
    Path(args.destino).write_text("window.DADOS_ATOS=" + json.dumps(dados, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{len(atos)} decisões em {args.destino}")


if __name__ == "__main__":
    main()
