"""Coletor das câmaras e assembleias que usam o SAPL (Interlegis/Senado).

O SAPL tem a mesma API pública, sem senha, em todas as casas: https://<host>/api/.
As casas ficam em casas_sapl.json; incluir uma cidade é acrescentar uma linha ali.

    python sapl.py baixa --inicio 2026-12-01 --fim 2026-12-31        # guarda as respostas em saida/sapl/
    python sapl.py monta --inicio 2026-12-01 --fim 2026-12-31        # gera saida/sapl-2026-12-01.json

O robots.txt do SAPL pede 60 s entre pedidos no mesmo site. O coletor respeita isso e lê várias
casas ao mesmo tempo; como muitas ficam no mesmo servidor do Senado, há também um intervalo
geral entre pedidos. "baixa" pode ser interrompido: o que já foi lido não é pedido de novo.
"""

import argparse
import json
import re
import threading
import time
import unicodedata
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import requests

AQUI = Path(__file__).resolve().parent
CASAS = json.loads((AQUI / "casas_sapl.json").read_text(encoding="utf-8"))
HEADERS = {"User-Agent": "eaieleito-coletor/0.1"}
INTERVALO_CASA = 60
INTERVALO_GERAL = 1.5

# Entram projetos, vetos, emendas e contas. Pedidos do dia a dia (indicação, requerimento,
# moção, ofício) ficam de fora: são milhares e quase sempre aprovados em bloco.
ENTRA = re.compile(r"projeto|proposta|veto|medida provis|emenda|mensagem|substitutivo|contas|lei\b", re.I)
NAO_ENTRA = re.compile(r"^(indica|requeri|mo[cç][aã]o|of[ií]cio|parecer|ata\b|pedido|voto de|dila[cç])", re.I)

_trava = threading.Lock()
_proximo = [0.0]


def materia_do_titulo(texto):
    """"Ordem do Dia/Expediente: 4 - Projeto de Lei nº 11 de 2026 em 42ª..." -> "Projeto de Lei nº 11 de 2026"."""
    m = re.search(r"Ordem do Dia/Expediente: \d+ - (.*?) em \d", texto or "")
    return m[1].strip() if m else ""


def interessa(item):
    t = materia_do_titulo(item["__str__"])
    return bool(ENTRA.search(t)) and not NAO_ENTRA.search(t)


class Casa:
    def __init__(self, dados, pasta):
        self.host, self.pasta, self.ultimo = dados["host"], pasta / dados["casa"], 0.0
        self.pasta.mkdir(parents=True, exist_ok=True)

    def _pede(self, caminho, params):
        for tentativa in range(5):
            espera = self.ultimo + INTERVALO_CASA - time.time()
            if espera > 0:
                time.sleep(espera)
            with _trava:  # reserva a vez no intervalo geral
                vez = max(time.time(), _proximo[0])
                _proximo[0] = vez + INTERVALO_GERAL
            time.sleep(max(0, vez - time.time()))
            self.ultimo = time.time()
            try:
                r = requests.get(f"https://{self.host}/api/{caminho}/", params=params, headers=HEADERS, timeout=60)
            except (requests.ConnectionError, requests.Timeout):
                continue
            if r.status_code == 200:
                return r.json()
            if r.status_code not in (429, 500, 502, 503, 504):
                r.raise_for_status()
            self.ultimo += INTERVALO_CASA * tentativa * 2  # pediu para esperar: espera cada vez mais
        raise RuntimeError(f"{self.host}/{caminho}: sem resposta depois de 5 tentativas")

    def tudo(self, nome, caminho, **params):
        """Todas as páginas de um recurso, guardadas em <nome>.json."""
        arquivo = self.pasta / f"{nome}.json"
        if arquivo.exists():
            return json.loads(arquivo.read_text(encoding="utf-8"))
        saida, pagina = [], 1
        while pagina:
            d = self._pede(caminho, {"page_size": 100, "page": pagina, "o": "id", **params})
            saida += d["results"]
            pagina = d["pagination"]["next_page"]
        arquivo.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")
        return saida

    def por_ids(self, nome, caminho, campo, ids, lote=100):
        ids, saida = sorted(set(ids)), []
        for i in range(0, len(ids), lote):
            saida += self.tudo(f"{nome}-{i // lote}", caminho, **{campo: ",".join(map(str, ids[i:i + lote]))})
        return saida


def baixa(dados, pasta, inicio, fim):
    c = Casa(dados, pasta)
    sessoes = [s["id"] for s in c.tudo("sessoes", "sessao/sessaoplenaria", data_inicio__range=f"{inicio},{fim}")]
    if not sessoes:
        return "sem sessões"
    # Um mês antes, só presença: mostra quem estava mesmo no cargo (ver `ativos` em monta).
    antes = (date.fromisoformat(inicio) - timedelta(days=30)).isoformat()
    vespera = (date.fromisoformat(inicio) - timedelta(days=1)).isoformat()
    sessoes_antes = c.tudo("antes-sessoes", "sessao/sessaoplenaria", data_inicio__range=f"{antes},{vespera}")
    c.por_ids("antes-presencas", "sessao/sessaoplenariapresenca", "sessao_plenaria__in", [s["id"] for s in sessoes_antes])
    itens = {k: [i for i in c.por_ids(k, f"sessao/{r}", "sessao_plenaria__in", sessoes) if interessa(i)]
             for k, r in (("ordem", "ordemdia"), ("expediente", "expedientemateria"))}
    registros = [r for k in itens for r in c.por_ids(f"registros-{k}", "sessao/registrovotacao", f"{k}__in", [i["id"] for i in itens[k]])]
    c.por_ids("votos", "sessao/votoparlamentar", "votacao__in", [r["id"] for r in registros])
    c.por_ids("materias", "materia/materialegislativa", "id__in", [r["materia"] for r in registros])
    c.por_ids("presencas", "sessao/sessaoplenariapresenca", "sessao_plenaria__in", sessoes)
    c.por_ids("presencas-ordem", "sessao/presencaordemdia", "sessao_plenaria__in", sessoes)
    c.por_ids("mesa-sessao", "sessao/integrantemesa", "sessao_plenaria__in", sessoes)
    c.por_ids("justificativas", "sessao/justificativaausencia", "sessao_plenaria__in", sessoes)
    c.tudo("resultados", "sessao/tiporesultadovotacao")
    mandatos = c.tudo("mandatos", "parlamentares/mandato", data_fim_mandato__gte=inicio)
    gente = [m["parlamentar"] for m in mandatos]
    c.por_ids("parlamentares", "parlamentares/parlamentar", "id__in", gente)
    c.por_ids("filiacoes", "parlamentares/filiacao", "parlamentar__in", gente)
    c.tudo("partidos", "parlamentares/partido")
    c.tudo("mesa", "parlamentares/composicaomesa", parlamentar__in=",".join(map(str, sorted(set(gente)))))
    c.tudo("cargos", "parlamentares/cargomesa")
    c.tudo("mesas", "parlamentares/mesadiretora")
    return f"{len(sessoes)} sessões, {len(registros)} votações"


# --- monta: das respostas guardadas para o formato comum do coletor -------------------------

VOTO = {"sim": "sim", "nao": "nao", "abstencao": "abst", "absteve-se": "abst"}


def simples(t):
    return unicodedata.normalize("NFD", t or "").encode("ascii", "ignore").decode().strip().lower()


def nome_de(p):
    """Nome parlamentar; nomes todos em maiúsculas viram "Maria das Dores"."""
    n = re.sub(r"^\d+\s*-\s*", "", " ".join(p["nome_parlamentar"].split())) or p["nome_completo"]  # Olinda numera: "05 - MIZAEL"
    n = re.sub(r"^(vereadora?|ver[ªa]?\.|deputad[oa]|dep\.)\s+", "", n, flags=re.I)
    return re.sub(r"(?<= )(Da|De|Do|Das|Dos|E)(?= )", lambda m: m[0].lower(), n.title()) if n.isupper() else n


def email_oficial(p):
    """Só endereço do próprio órgão: alguns cadastros têm e-mail pessoal."""
    e = (p.get("email") or "").strip().lower()
    return e if re.fullmatch(r"[^\s@]+@[\w.-]+\.(leg|gov)\.br", e) else None


def vale(ini, fim, dia):
    return (not ini or ini <= dia) and (not fim or dia <= fim)


def voto_de(oficial, listado, presente, lista_ok, preside, pode_presidir):
    """(voto, detalhe) de quem estava no cargo. `semreg` = a fonte não permite dizer se faltou; não conta como falta.

    O presidente da câmara só vota em casos previstos no regimento (em geral, para desempatar).
    Por isso, "Não Votou" de quem preside não é falta.
    """
    v = VOTO.get(simples(oficial))
    if v:
        return v, None
    if lista_ok and not presente:
        return "falta", "nao_compareceu"
    if preside:
        return "presidente", None
    if pode_presidir:
        return "semreg", "pode_ter_presidido"
    if not lista_ok and not listado:
        return "semreg", "sem_lista"
    return "falta", "nao_votou" if lista_ok else None


def monta(dados, pasta):
    """Votações nominais e parlamentares de uma casa. Devolve None se a coleta estiver incompleta."""
    pasta = pasta / dados["casa"]
    if not (pasta / "sessoes.json").exists():
        return None

    def le(nome):
        arqs = [pasta / f"{nome}.json"] if (pasta / f"{nome}.json").exists() else sorted(pasta.glob(f"{nome}-[0-9]*.json"))
        return [x for a in arqs for x in json.loads(a.read_text(encoding="utf-8"))]

    sessoes = {s["id"]: s for s in le("sessoes")}
    if sessoes and not ((pasta / "mesas.json").exists()):
        return None
    base, casa = f"https://{dados['host']}", dados["casa"]
    itens = {(k, i["id"]): i for k in ("ordem", "expediente") for i in le(k)}
    materias, resultados = {m["id"]: m for m in le("materias")}, {r["id"]: r for r in le("resultados")}
    gente, siglas = {p["id"]: p for p in le("parlamentares")}, {p["id"]: p["sigla"] for p in le("partidos")}
    cargos = {c["id"]: simples(c["descricao"]) for c in le("cargos")}
    mandatos, filiacoes = le("mandatos"), le("filiacoes")
    votos, presentes, justificados, mesa_da_sessao = defaultdict(dict), defaultdict(set), defaultdict(set), defaultdict(dict)
    for v in le("votos"):
        votos[v["votacao"]][v["parlamentar"]] = v["voto"]
    for p in le("presencas") + le("presencas-ordem"):
        presentes[p["sessao_plenaria"]].add(p["parlamentar"])
    for j in le("justificativas"):
        justificados[j["sessao_plenaria"]].add(j["parlamentar"])
    for m in le("mesa-sessao"):
        mesa_da_sessao[m["sessao_plenaria"]][m["parlamentar"]] = cargos.get(m["cargo"], "")
    mesas = {m["id"]: m for m in le("mesas")}
    eh_presidente, eh_vice = (lambda c: c.startswith("presidente")), (lambda c: "vice" in c)

    def mesa_em(dia):
        return {c["parlamentar"]: cargos.get(c["cargo"], "") for c in le("mesa")
                if (m := mesas.get(c["mesa_diretora"])) and m.get("data_inicio") and m.get("data_fim") and vale(m["data_inicio"], m["data_fim"], dia)}

    def partido(pid, dia):
        f = [x for x in filiacoes if x["parlamentar"] == pid and vale(x["data"], x["data_desfiliacao"], dia)]
        return siglas.get(max(f, key=lambda x: x["data"])["partido"]) if f else None

    # Regravação da mesma votação: fica a última.
    registros = {}
    for r in sorted(le("registros-ordem") + le("registros-expediente"), key=lambda r: r["id"]):
        if votos.get(r["id"]):
            registros[("ordem", r["ordem"]) if r["ordem"] else ("expediente", r["expediente"])] = r

    # Mandato de quem saiu às vezes continua aberto no cadastro. Só entra quem votou ou justificou
    # falta no período, ou esteve em pelo menos duas sessões contando o mês anterior: chamar de
    # faltoso quem já deixou o cargo seria erro grave.
    antes = defaultdict(set)
    for p in le("antes-presencas"):
        antes[p["sessao_plenaria"]].add(p["parlamentar"])
    votou = {p for v in votos.values() for p, x in v.items() if VOTO.get(simples(x))}
    idas = Counter(p for l in [*presentes.values(), *antes.values()] for p in l)
    ativos = ({p for p, n in idas.items() if n > 1 and gente.get(p, {}).get("ativo")} | {p for l in justificados.values() for p in l} | votou)
    # E sem nenhum sinal no período (licença longa, por exemplo) não dá para afirmar que faltou.
    ativos &= votou | {p for l in [*presentes.values(), *justificados.values()] for p in l}
    saida = []
    for chave, r in registros.items():
        item, m = itens[chave], materias[r["materia"]]
        sessao = sessoes[item["sessao_plenaria"]]
        dia, lista, meus = sessao["data_inicio"], presentes[sessao["id"]], votos[r["id"]]
        votaram = {p for p, v in meus.items() if VOTO.get(simples(v))}
        lista_ok = bool(lista) and votaram <= lista
        mesa = mesa_da_sessao[sessao["id"]] or mesa_em(dia)
        pres = {p for p, c in mesa.items() if eh_presidente(c)}
        sem_pres = not pres & (lista if lista_ok else pres)  # presidente desconhecido ou ausente: alguém presidiu no lugar
        no_cargo = {x["parlamentar"] for x in mandatos if vale(x["data_inicio_mandato"], x["data_fim_mandato"], dia)}
        fora = {x["parlamentar"] for x in mandatos if x["tipo_afastamento"]}
        regs = []
        for pid in sorted((no_cargo & ativos - fora) | (set(meus) & ativos)):
            if pid not in gente:
                continue
            pode = sem_pres and (not pres or eh_vice(mesa.get(pid, "")))
            voto, detalhe = voto_de(meus.get(pid), pid in meus, pid in lista, lista_ok, pid in pres, pode)
            if voto == "falta" and pid in justificados[sessao["id"]]:
                detalhe = "ausencia_justificada"
            regs.append({"politico_id": f"{casa}-{pid}", "nome": nome_de(gente[pid]), "partido": partido(pid, dia), "uf": dados["uf"],
                         "municipio": dados["municipio"], "voto": voto, "falta_detalhe": detalhe, "voto_oficial": meus.get(pid)})
        soma = Counter(x["voto"] for x in regs)
        res = resultados.get(r["tipo_resultado_votacao"], {})
        saida.append({
            "casa": casa, "id": f"{casa}-{r['id']}", "data": dia, "sessao": sessao["__str__"],
            "materia": " ".join(m["__str__"].split()), "ementa": " ".join((m["ementa"] or "").split()),
            "descricao_oficial": " ".join((m["ementa"] or "").split()),
            "resultado_oficial": res.get("nome"), "aprovada": {"A": True, "R": False}.get(res.get("natureza")),
            "nominal": True, "votos": regs,
            "conferencia_ok": (soma["sim"], soma["nao"], soma["abst"]) == (r["numero_votos_sim"], r["numero_votos_nao"], r["numero_abstencoes"]),
            "placar_oficial": [r["numero_votos_sim"], r["numero_votos_nao"], r["numero_abstencoes"]],
            "lista_de_presenca_ok": lista_ok, "fonte": f"{base}/sessao/{sessao['id']}/resumo", "fonte_pagina": f"{base}/sessao/{sessao['id']}/resumo",
            "fonte_materia": f"{base}/materia/{m['id']}", "frase_simples": None, "pauta": None,
        })
    usados = {x["politico_id"] for v in saida for x in v["votos"]}
    politicos = [{"id": f"{casa}-{i}", "nome": nome_de(p), "partido": partido(i, max((v["data"] for v in saida), default="")),
                  "email": email_oficial(p), "pagina": f"{base}/parlamentar/{i}"} for i, p in gente.items() if f"{casa}-{i}" in usados]
    return {**dados, "politicos": politicos, "votacoes": sorted(saida, key=lambda v: (v["data"], v["id"])), "sessoes": len(sessoes)}


def main():
    ap = argparse.ArgumentParser(description="Coletor das casas que usam o SAPL")
    ap.add_argument("acao", choices=["baixa", "monta"])
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    ap.add_argument("--casas", nargs="*", help="só estas (campo casa de casas_sapl.json)")
    a = ap.parse_args()
    casas = [c for c in CASAS if not a.casas or c["casa"] in a.casas]
    pasta = AQUI / "saida" / "sapl" / f"{a.inicio}_{a.fim}"

    if a.acao == "monta":
        feitas = []
        for c in casas:
            d = monta(c, pasta)
            if not d:
                print(f"{c['casa']}: coleta incompleta")
                continue
            feitas.append(d)
            vs = d["votacoes"]
            n = Counter(x["voto"] for v in vs for x in v["votos"])
            print(f"{c['casa']}: {len(vs)} nominais, {sum(v['conferencia_ok'] for v in vs)} conferem, "
                  f"{sum(v['lista_de_presenca_ok'] for v in vs)} com presença, {len(d['politicos'])} nomes, {dict(n)}")
        destino = AQUI / "saida" / f"sapl-{a.inicio}.json"
        destino.write_text(json.dumps({"periodo": {"inicio": a.inicio, "fim": a.fim}, "casas": feitas}, ensure_ascii=False), encoding="utf-8")
        print(destino)
        return

    def uma(c):
        try:
            return f"{c['casa']}: {baixa(c, pasta, a.inicio, a.fim)}"
        except Exception as e:  # uma casa fora do ar não derruba as outras
            return f"{c['casa']}: ERRO {e}"

    with ThreadPoolExecutor(len(casas)) as ex:
        for linha in ex.map(uma, casas):
            print(linha, flush=True)


if __name__ == "__main__":
    main()
