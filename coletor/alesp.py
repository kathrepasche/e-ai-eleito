"""Coletor da Assembleia Legislativa de São Paulo (deputados estaduais).

Fontes oficiais, as mesmas das páginas "Votações no Plenário" e "Presença em
Plenário" do site da ALESP:
  /votacao/{ano}                                        votações nominais do ano
  PDF "Relatório de Verificação de Votação"             voto de cada deputado
  /lista-presenca-parlamentar/{matricula}/{mes}/{ano}   presença por sessão

O voto individual só existe no PDF. Ele é gerado por sistema (texto, não
imagem), então a leitura é direta, sem IA. Cada leitura é conferida com os
totais impressos no próprio PDF; se não bater, a votação sai com
"conferencia_ok": false e um aviso na tela.

Validado em 31/12/2026 com todas as votações nominais de 2026.

Limites da fonte:
  - votação simbólica não aparece na lista (não há voto individual);
  - a presença de um mês pode demorar a ser publicada. Enquanto isso, quem não
    votou sai como "falta" com falta_detalhe vazio, e o coletor precisa rodar
    de novo depois;
  - sessões não deliberativas não contam presença individual e ficam de fora.
"""

import io
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import pdfplumber
import requests

API = "https://legis-api-portal-prd.al.sp.gov.br"
PAGINA_VOTACOES = "https://www.al.sp.gov.br/sessao-plenaria/?tab=votacoes"
PAGINA_PRESENCA = "https://www.al.sp.gov.br/deputado/presenca-plenario/"
HEADERS = {"User-Agent": "eaieleito-coletor/0.1"}

VOTO = {"sim": "sim", "não": "nao", "abstenção": "abst", "em branco": "abst", "branco": "abst", "obstrução": "obstrucao"}

# Nomes abreviados no PDF -> nome no cadastro da ALESP.
APELIDOS = {
    "CARLA S MORANDO": "CARLA MORANDO",
    "JORGE WILSON": "JORGE WILSON XERIFE DO CONSUMIDOR",
    "LUIZ C MARCOLINO": "LUIZ CLAUDIO MARCOLINO",
    "LUIZ FERNANDO": "LUIZ FERNANDO T FERREIRA",
    "MONICA PRETAS": "MONICA SEIXAS DO MOVIMENTO PRETAS",
    "PAULA B FEMINISTA": "PAULA DA BANCADA FEMINISTA",
    "PROF BEBEL": "PROFESSORA BEBEL",
}

SITUACAO = {
    "presente": "presente",
    "não justificada": "ausente",
    "ausência em sessão extraordinária": "ausente",
    "justificada": "ausencia_justificada",
    "em comissão de representação": "ausencia_justificada",
    "a serviço do poder legislativo": "ausencia_justificada",
}


def _get(url, tentativas=3):
    for i in range(tentativas):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=60)
        except (requests.ConnectionError, requests.Timeout):
            if i == tentativas - 1:
                raise
        else:
            if resp.status_code == 200:
                return resp
            if i == tentativas - 1:
                resp.raise_for_status()
        time.sleep(3 * (i + 1))


def _chave(nome):
    """Nome sem acento, sem pontuação e em maiúsculas, para comparar fontes."""
    s = unicodedata.normalize("NFKD", nome.upper().replace("ª", ""))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^A-Z ]", " ", s).split())


def _cadastro():
    """{chave do nome: deputado}. Em nomes repetidos fica o da legislatura mais recente."""
    lista = _get(f"{API}/lista-presenca-parlamentar/parlamentares/").json()
    lista.sort(key=lambda p: max(p.get("listaLegislaturas") or [0]))
    return {_chave(p["txNomeParlamentar"]): p for p in lista}


def _deputado(nome, cadastro):
    k = _chave(nome)
    return cadastro.get(APELIDOS.get(k, k))


def _celulas(pagina):
    """Junta as letras em células, na ordem em que o PDF as desenha.

    Partidos longos invadem a coluna do voto; pela ordem de desenho cada texto
    continua separado, o que não acontece lendo a página por posição.
    """
    celulas, ant = [], None
    for c in pagina.chars:
        if ant and abs(c["top"] - ant["top"]) < 0.5 and -1 < c["x0"] - ant["x1"] < 1.5:
            celulas[-1][2] += c["text"]
        else:
            celulas.append([c["x0"], c["top"], c["text"]])
        ant = c
    return [(x, y, t.strip()) for x, y, t in celulas if t.strip()]


def le_pdf(conteudo):
    """(linhas, totais, resultado) do relatório. linhas = [(nome, partido, voto, marca)]."""
    linhas, totais, resultado = [], {}, None
    with pdfplumber.open(io.BytesIO(conteudo)) as pdf:
        for pagina in pdf.pages:
            cels = _celulas(pagina)
            titulos = [(x, y) for x, y, t in cels if t == "Parlamentar"]
            votos_x = sorted(x for x, _, t in cels if t == "Voto")
            partidos_x = sorted(x for x, _, t in cels if t == "Partido")
            fim = min([y for _, y, t in cels if t == "Votos Sim"] or [pagina.height])
            if not titulos or len(votos_x) != len(titulos) or len(partidos_x) != len(titulos):
                raise ValueError("formato do PDF de votação mudou")
            topo = titulos[0][1]
            for (nome_x, _), part_x, voto_x in zip(sorted(titulos), partidos_x, votos_x):
                corpo = [(x, y, t) for x, y, t in cels if topo + 5 < y < fim - 3]
                for x, y, nome in corpo:
                    if not nome_x + 6 < x < nome_x + 20:
                        continue
                    na_linha = lambda x0, x1: next(
                        (t for a, b, t in corpo if abs(b - y) < 3 and x0 <= a < x1), "")
                    linhas.append((nome, na_linha(part_x - 5, part_x + 10),
                                   na_linha(voto_x - 5, voto_x + 10), na_linha(nome_x - 6, nome_x + 6)))
            for rotulo in ("Votos Sim", "Votos Não", "Abstenção", "Em Branco", "Presidente", "Total"):
                for x, y, t in cels:
                    if t == rotulo and y >= fim - 3:
                        n = next((u for a, b, u in cels if abs(b - y) < 3 and x < a < x + 120 and u.isdigit()), None)
                        totais[rotulo] = int(n) if n else None
            resultado = resultado or next((t for _, y, t in cels if y > fim and t.lower().startswith(("aprovad", "rejeitad"))), None)
    return linhas, totais, resultado


def _situacao(texto):
    t = (texto or "").strip().lower()
    if t.startswith("sessão não deliberativa"):
        return None
    if t.startswith("licença"):
        return "ausencia_justificada"
    return SITUACAO.get(t, "desconhecida")


def _presencas_do_mes(deputados, mes, ano):
    """[(deputado, registro)] do mês, para cada deputado."""
    def busca(p):
        url = f"{API}/lista-presenca-parlamentar/{p['nuMatricula']}/{mes}/{ano}"
        return [(p, r) for r in _get(url).json() or []]
    with ThreadPoolExecutor(4) as ex:  # poucas conexões, por gentileza com o servidor
        return [i for lote in ex.map(busca, deputados) for i in lote]


def _pessoa(p):
    return {"politico_id": f"depest-sp-{p['nuMatricula']}", "nome": p["txNomeParlamentar"].title(),
            "partido": p.get("txPartido"), "uf": "SP"}


def coleta_alesp(inicio, fim):
    """(votações, presenças em plenário) entre as datas (AAAA-MM-DD, inclusivas)."""
    cadastro = _cadastro()
    d0, d1 = date.fromisoformat(inicio), date.fromisoformat(fim)

    # Todos que passaram pela legislatura mais recente, inclusive quem já saiu.
    atual = max(max(p["listaLegislaturas"] or [0]) for p in cadastro.values() if p.get("isEmExercicio"))
    deputados = [p for p in cadastro.values() if atual in (p["listaLegislaturas"] or [])]
    meses = sorted({(a, m) for a in range(d0.year, d1.year + 1) for m in range(1, 13)
                    if (d0.year, d0.month) <= (a, m) <= (d1.year, d1.month)})
    sessoes, situacoes = {}, {}
    for ano, mes in meses:
        for p, r in _presencas_do_mes(deputados, mes, ano):
            dia = "-".join(reversed(r["data"].split("/")))
            s = _situacao(r["situacao"])
            if s is None or not inicio <= dia <= fim:
                continue
            if s == "desconhecida":
                print(f"AVISO ALESP: situação de presença desconhecida: {r['situacao']!r}")
            situacoes[r["idSessaoPlenaria"], p["nuMatricula"]] = s
            ev = sessoes.setdefault(r["idSessaoPlenaria"], {
                "casa": "alesp", "id": f"alesp-sessao-{r['idSessaoPlenaria']}", "tipo": "plenario",
                "comissao": None, "titulo": r["tituloSessaoPlenaria"], "tema": None, "data": dia,
                "registros": [], "fonte": f"{API}/sessoes-plenarias/{r['idSessaoPlenaria']}",
                "fonte_pagina": PAGINA_PRESENCA,
            })
            ev["registros"].append({**_pessoa(p), "situacao": s, "situacao_oficial": r["situacao"]})

    votacoes = []
    for ano in range(d0.year, d1.year + 1):
        for v in _get(f"{API}/votacao/{ano}").json() or []:
            if inicio <= v["dataSessao"] <= fim:
                votacoes.append(_votacao(v, cadastro, situacoes))
                time.sleep(0.3)
    return votacoes, sorted(sessoes.values(), key=lambda e: (e["data"], e["id"]))


def _votacao(v, cadastro, situacoes):
    url = v["urlArquivoPrincipal"]
    linhas, totais, resultado = le_pdf(_get(url).content)
    votos = []
    for nome, partido, oficial, marca in linhas:
        p = _deputado(nome, cadastro)
        if p is None:
            print(f"AVISO ALESP: deputado sem cadastro: {nome!r} em {url}")
            pessoa, situacao = {"politico_id": None, "nome": nome.title(), "partido": partido, "uf": "SP"}, None
        else:
            pessoa, situacao = _pessoa(p), situacoes.get((v["idSessao"], p["nuMatricula"]))
        voto, detalhe = VOTO.get(oficial.lower()), None
        if voto is None and marca == "P" and oficial == "---":
            voto = "presidente"  # quem preside a sessão não vota
        elif voto is None:
            voto = "falta"
            if oficial.lower().startswith("licenciad"):
                detalhe = "ausencia_justificada"
            else:  # None enquanto a presença do mês não for publicada
                detalhe = {"presente": "nao_votou", "ausente": "nao_compareceu",
                           "ausencia_justificada": "ausencia_justificada"}.get(situacao)
        votos.append({**pessoa, "voto": voto, "falta_detalhe": detalhe, "voto_oficial": oficial})

    conta = lambda *nomes: sum(x["voto_oficial"].lower() in nomes for x in votos)
    ok = bool(votos) and (conta("sim"), conta("não"), conta("abstenção")) == (
        totais.get("Votos Sim"), totais.get("Votos Não"), totais.get("Abstenção"))
    if not ok:
        print(f"AVISO ALESP: a leitura não bate com os totais do PDF: {url}")
    r = (resultado or "").lower()
    return {
        "casa": "alesp",
        # A lista não traz id próprio: usamos a sessão e o nome do arquivo.
        "id": f"alesp-{v['idSessao']}-{url.rsplit('/', 1)[-1].removesuffix('.pdf')}",
        "data": v["dataSessao"],
        "sessao": v["tituloSessao"],
        "descricao_oficial": v["descricao"],
        "materia": f"{v['tipoProposicao']} {v['numeroProposicao']}/{v['anoProposicao']}" if v.get("numeroProposicao") else None,
        "ementa": v.get("ementaProposicao"),
        "aprovada": True if r.startswith("aprovad") else False if r.startswith("rejeitad") else None,
        "nominal": bool(votos),
        "conferencia_ok": ok,
        "votos": votos,
        "fonte": url,
        "fonte_pagina": PAGINA_VOTACOES,
        "frase_simples": None,
        "pauta": None,
    }


if __name__ == "__main__":
    import argparse
    from collections import Counter

    ap = argparse.ArgumentParser(description="Testa o coletor da ALESP")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    a = ap.parse_args()
    vs, ps = coleta_alesp(a.inicio, a.fim)
    for v in vs:
        print(v["data"], v["descricao_oficial"][:50], v["aprovada"], len(v["votos"]), "ok" if v["conferencia_ok"] else "ERRO",
              dict(Counter(x["voto"] for x in v["votos"])), dict(Counter(str(x["falta_detalhe"]) for x in v["votos"] if x["voto"] == "falta")))
    print(len(vs), "votações;", len(ps), "sessões com presença;", dict(Counter(r["situacao"] for e in ps for r in e["registros"])))
