"""Coletor da Câmara Municipal de São Paulo (vereadores).

Fonte: arquivos XML de dados abertos que a Câmara publica por dia, os mesmos
das páginas "Votação em plenário" e "Presença em plenário":
  VOTACOES_DD_MM_AAAA.xml   votações do dia, com o voto de cada vereador nas nominais
  PRESENCAS_DD_MM_AAAA.xml  presença de cada vereador em cada sessão do dia
Dia sem sessão: o arquivo não existe (404).

Validado em 10/12/2026 com as sessões de 1 a 9/12/2026.

Saída no mesmo formato de coletor.py (casa "cmsp"). Votos: sim, nao, abst e
falta (decisão de 23/11/2026: tudo que não é voto aparece como "faltou"; o
motivo fica em falta_detalhe). Voto em branco, raro, entra como abstenção
com o texto original em voto_oficial.
"""

import time
import xml.etree.ElementTree as ET
from datetime import date, timedelta

import requests

BASE = "https://splegispdarmazenamento.blob.core.windows.net/containersip"
PAGINA_VOTACOES = "https://www.saopaulo.sp.leg.br/atividade-legislativa/sessao-plenaria/votacao-em-plenario/"
HEADERS = {"User-Agent": "eaieleito-coletor/0.1"}

VOTO = {"sim": "sim", "não": "nao", "nao": "nao", "abstenção": "abst", "abstencao": "abst", "branco": "abst"}


def _xml_do_dia(tipo, dia):
    """Baixa VOTACOES_/PRESENCAS_ do dia. None se não houve sessão."""
    url = f"{BASE}/{tipo}_{dia.strftime('%d_%m_%Y')}.xml"
    for tentativa in range(3):
        try:
            resp = requests.get(url, headers=HEADERS, timeout=60)
        except (requests.ConnectionError, requests.Timeout):
            if tentativa == 2:
                raise
            time.sleep(3 * (tentativa + 1))  # queda passageira de conexão: tenta de novo
            continue
        if resp.status_code == 404:
            return None, url
        if resp.status_code == 200:
            return ET.fromstring(resp.content.decode("utf-8-sig")), url
        time.sleep(2 * (tentativa + 1))
    resp.raise_for_status()


def _presencas(raiz):
    """{nome da sessão: {id do vereador: (nome, partido, situação)}}.

    Situação: "presente", "licenca" (ausência justificada) ou "ausente" (campo em branco).
    """
    por_sessao = {}
    if raiz is None:
        return por_sessao
    for ver in raiz.iter("Vereador"):
        info = (ver.get("Nome"), ver.get("Partido"))
        for s in ver.iter("Sessao"):
            texto = (s.get("Presenca") or "").strip().lower()
            situacao = "presente" if texto.startswith("presente") else "licenca" if texto.startswith("licen") else "ausente"
            por_sessao.setdefault(s.get("Nome"), {})[ver.get("IDParlamentar")] = (*info, situacao, (s.get("Presenca") or "").strip())
    return por_sessao


def _registro(id_ver, nome, partido, voto, falta_detalhe=None, voto_oficial=None):
    return {
        "politico_id": f"ver-sp-{id_ver}",
        "nome": (nome or "").title(),
        "partido": partido,
        "uf": "SP",
        "municipio": "São Paulo",
        "voto": voto,
        "falta_detalhe": falta_detalhe,
        "voto_oficial": voto_oficial,
    }


def coleta_camara_sp(inicio, fim):
    """Votações do plenário da Câmara de São Paulo entre as datas (AAAA-MM-DD, inclusivas)."""
    saida = []
    dia, ultimo = date.fromisoformat(inicio), date.fromisoformat(fim)
    while dia <= ultimo:
        votacoes, url_votos = _xml_do_dia("VOTACOES", dia)
        if votacoes is not None:
            presencas, _ = _xml_do_dia("PRESENCAS", dia)
            por_sessao = _presencas(presencas)
            for sessao in votacoes.iter("Sessao"):
                nome_sessao = sessao.get("Nome")
                presentes = por_sessao.get(nome_sessao, {})
                for v in sessao.iter("Votacao"):
                    saida.append(_votacao(v, dia, nome_sessao, presentes, url_votos))
            time.sleep(0.3)  # gentileza com o servidor
        dia += timedelta(days=1)
    return saida


def _votacao(v, dia, nome_sessao, presentes, url_votos):
    nominal = v.get("TipoVotacao") == "Nominal" and v.find("Vereador") is not None
    votos = []
    if nominal:
        votaram = set()
        for x in v.iter("Vereador"):
            oficial = (x.get("Voto") or "").strip()
            categoria = VOTO.get(oficial.lower())
            votaram.add(x.get("IDParlamentar"))
            if categoria:
                votos.append(_registro(x.get("IDParlamentar"), x.get("Nome"), x.get("Partido"), categoria, voto_oficial=oficial))
            else:  # valor desconhecido: não inventa voto, registra como não votou
                votos.append(_registro(x.get("IDParlamentar"), x.get("Nome"), x.get("Partido"), "falta", "nao_votou", oficial))
        # Quem estava na sessão (presente, ausente ou de licença) e não votou entra como "faltou".
        for id_ver, (nome, partido, situacao, oficial) in sorted(presentes.items(), key=lambda i: i[1][0] or ""):
            if id_ver in votaram:
                continue
            detalhe = {"presente": "nao_votou", "licenca": "ausencia_justificada"}.get(situacao, "nao_compareceu")
            votos.append(_registro(id_ver, nome, partido, "falta", detalhe, oficial or None))
    resultado = (v.get("Resultado") or "").strip().lower()
    return {
        "casa": "cmsp",
        "id": f"cmsp-{v.get('VotacaoID')}",
        "data": dia.isoformat(),
        "sessao": nome_sessao,
        "descricao_oficial": f"{(v.get('Materia') or '').strip()}: {(v.get('Ementa') or '').strip()}",
        "materia": (v.get("Materia") or "").strip(),
        "ementa": (v.get("Ementa") or "").strip(),
        "aprovada": True if resultado.startswith("aprovad") else False if resultado.startswith(("rejeitad", "reprovad")) else None,
        "nominal": nominal,
        # Em votação simbólica a Câmara às vezes registra quem pediu para constar voto contrário.
        "votos_contrarios_declarados": [c.get("Partido_Vereador") for c in v.iter("VotoContrario")],
        "votos": votos,
        "fonte": url_votos,
        "fonte_pagina": PAGINA_VOTACOES,
        "frase_simples": None,
        "pauta": None,
    }


if __name__ == "__main__":
    import argparse
    import json
    from collections import Counter

    ap = argparse.ArgumentParser(description="Testa o coletor da Câmara de São Paulo")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    a = ap.parse_args()
    vs = coleta_camara_sp(a.inicio, a.fim)
    print(f"{len(vs)} votações, {sum(v['nominal'] for v in vs)} nominais")
    for v in vs:
        if v["nominal"]:
            print(v["id"], v["data"], v["materia"], dict(Counter(x["voto"] for x in v["votos"])),
                  dict(Counter(x["falta_detalhe"] for x in v["votos"] if x["falta_detalhe"])))
