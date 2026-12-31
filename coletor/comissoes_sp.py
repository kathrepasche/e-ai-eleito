"""Presença dos vereadores de São Paulo em audiências públicas e reuniões de comissão.

Fonte: página "Presença dos Vereadores" de cada comissão no SPLegis (HTML; não
há versão em XML). O tema das audiências vem do serviço de dados abertos
(AudienciasPublicasV2).

A lista só traz os integrantes de cada comissão: é deles que se espera
presença. Quem não é da comissão não aparece, nem como ausente. Célula vazia
quer dizer que a pessoa não era integrante naquela data e fica de fora.

Validado em 31/12/2026 com o ano de 2026.
"""

import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from html.parser import HTMLParser

import requests

CONSULTA = "https://splegisconsulta.saopaulo.sp.leg.br/ReuniaoComissaoVotacao/ReuniaoPresenca"
WS = "https://splegisws.saopaulo.sp.leg.br/ws/ws2.asmx"
HEADERS = {"User-Agent": "eaieleito-coletor/0.1"}


def _get(url, params=None, tentativas=3):
    for i in range(tentativas):
        try:
            resp = requests.get(url, params=params, headers=HEADERS, timeout=60)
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
    s = unicodedata.normalize("NFKD", nome.upper())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


class _Tabelas(HTMLParser):
    """Lê [(tipo de reunião, [linhas])], cada linha uma lista de textos de célula."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.blocos, self._alvo, self._texto = [], None, ""

    def handle_starttag(self, tag, attrs):
        if tag == "div" and dict(attrs).get("class") == "tipoReuniao":
            self._alvo, self._texto = "tipo", ""
        elif self.blocos and tag == "tr":
            self.blocos[-1][1].append([])
        elif self.blocos and tag in ("th", "td"):
            self._alvo, self._texto = "celula", ""

    def handle_data(self, data):
        if self._alvo:
            self._texto += data

    def handle_endtag(self, tag):
        texto = " ".join(self._texto.split())
        if self._alvo == "tipo" and tag == "div":
            self.blocos.append((texto, []))
            self._alvo = None
        elif self._alvo == "celula" and tag in ("th", "td"):
            if self.blocos[-1][1]:
                self.blocos[-1][1][-1].append(texto)
            self._alvo = None


def _situacao(texto):
    t = texto.lower()
    if t == "presente":
        return "presente"
    if t == "ausente":
        return "ausente"
    if t.startswith("licen"):
        return "ausencia_justificada"
    print(f"AVISO CMSP: situação de presença desconhecida: {texto!r}")
    return "desconhecida"


def _temas(inicio, fim):
    """{(comissão, número, data): tema} das audiências públicas."""
    temas = {}
    for a in _get(f"{WS}/AudienciasPublicasV2JSON", {"dataInicial": inicio, "dataFinal": fim}).json() or []:
        dia = "-".join(reversed(a["Data"].split("/")))
        tema = (a.get("Tema") or "").strip(" .\r\n")
        projetos = "; ".join(f"{p['Sigla']} {p['Numero']}/{p['Ano']}: {(p.get('Ementa') or '').strip()}" for p in a.get("Projetos") or [])
        for c in a.get("Comissoes") or []:
            temas.setdefault((c["Chave"], a["Numero"], dia), tema or projetos or None)
    return temas


def coleta_comissoes_sp(inicio, fim):
    """Presenças em audiências e reuniões entre as datas (AAAA-MM-DD, inclusivas)."""
    ids = {}
    for v in sorted(_get(f"{WS}/VereadoresCMSPJSON").json(), key=lambda v: v["chave"]):
        ids[_chave(v["nome"])] = v["chave"]  # nome repetido: fica o cadastro mais recente
    temas = _temas(inicio, fim)
    comissoes = [c for c in _get(f"{WS}/ComissoesCMSPJSON").json() if not c.get("fim") or c["fim"][:10] >= inicio]
    eventos = {}
    for ano in range(date.fromisoformat(inicio).year, date.fromisoformat(fim).year + 1):
        # O servidor leva alguns segundos por página: poucas conexões ao mesmo tempo.
        with ThreadPoolExecutor(4) as ex:
            paginas = list(ex.map(lambda c: _get(CONSULTA, {"ano": ano, "COD_PRVM_CMI": c["chave"]}), comissoes))
        for c, resp in zip(comissoes, paginas):
            leitor = _Tabelas()
            leitor.feed(resp.text)
            for tipo, linhas in leitor.blocos:
                if "NÃO REALIZADA" in tipo.upper() or not linhas:
                    continue
                for ev in _eventos(c, tipo, linhas, ids, temas, resp.url):
                    if inicio <= ev["data"] <= fim:
                        eventos[ev["id"]] = ev
    return sorted(eventos.values(), key=lambda e: (e["data"], e["id"]))


def _eventos(c, tipo, linhas, ids, temas, url):
    nomes = linhas[0][1:]
    for linha in linhas[1:]:
        if len(linha) == 1:
            continue  # reunião listada sem nenhuma presença registrada
        m = re.match(r"(\S+) (\d+)/(\d{4}) \((\d{2})/(\d{2})/(\d{4})\)", linha[0]) if linha else None
        if not m or len(linha) != len(nomes) + 1:
            print(f"AVISO CMSP: linha de presença fora do formato em {url}: {linha[:1]}")
            continue
        sigla, numero, ano_num, d, mes, a = m.groups()
        dia = f"{a}-{mes}-{d}"
        registros = []
        for nome, texto in zip(nomes, linha[1:]):
            if not texto:
                continue
            chave = ids.get(_chave(nome))
            if chave is None:
                print(f"AVISO CMSP: vereador sem cadastro: {nome!r}")
            registros.append({
                "politico_id": f"ver-sp-{chave}" if chave else None, "nome": nome.title(), "uf": "SP",
                "municipio": "São Paulo", "situacao": _situacao(texto), "situacao_oficial": texto,
            })
        if not registros:
            continue
        audiencia = tipo.lower().startswith("audiência")
        yield {
            "casa": "cmsp", "id": f"cmsp-com{c['chave']}-{sigla}-{numero}-{ano_num}-{dia}",
            "tipo": "audiencia_publica" if audiencia else "comissao",
            "comissao": c["nome"], "titulo": f"{tipo} {numero}/{ano_num}",
            "tema": temas.get((c["chave"], int(numero), dia)) if audiencia else None,
            "data": dia, "registros": registros, "fonte": url, "fonte_pagina": url,
        }


if __name__ == "__main__":
    import argparse
    from collections import Counter

    ap = argparse.ArgumentParser(description="Testa a presença em comissões e audiências da Câmara de São Paulo")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    a = ap.parse_args()
    es = coleta_comissoes_sp(a.inicio, a.fim)
    for tipo in ("audiencia_publica", "comissao"):
        t = [e for e in es if e["tipo"] == tipo]
        print(tipo, len(t), "com tema:", sum(bool(e["tema"]) for e in t), dict(Counter(r["situacao"] for e in t for r in e["registros"])),
              "sem registro:", sum(not e["registros"] for e in t))
    for e in es[-12:]:
        print(e["data"], e["id"], (e["tema"] or "")[:60], dict(Counter(r["situacao"] for r in e["registros"])))
