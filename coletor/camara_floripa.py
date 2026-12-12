"""Coletor da Câmara Municipal de Florianópolis (vereadores).

Fonte: os relatórios oficiais que a própria Câmara publica em cada pauta de
sessão (www.cmf.sc.gov.br/pautas), nos botões "Votações" e "Presenças":
  softcam/votacao_print_pdf.php?data=AAAA-MM-DD HH:MM:SS
      "Relatório de votações": uma página por votação nominal, com matéria,
      ementa, autoria, resultado e o voto de cada um dos 23 vereadores.
  softcam/pautas_presenca_print_pdf.php?item=<id da pauta>
      "Relatório de presenças" da sessão (presente, ausente, justificada).
São PDFs gerados pelo sistema da Câmara (texto, não imagem): a leitura é
feita por código, sem IA. A lista de sessões vem das páginas de pautas
(sessão ordinária e extraordinária). Nome e partido vêm de /camara/membros.

A API de dados abertos (/jsonweb/web-aplicativo.php) pede um token de
cadastro e não tem votos nem presença, por isso não é usada aqui.

Validado em 12/12/2026 com os relatórios da 237ª Sessão Ordinária (9/12/2026):
52 votações nominais, 23 vereadores em cada, e as contagens batem com o
"Resultado" oficial de todas. A busca da lista de sessões e do cadastro
ainda não rodou de ponta a ponta (bloqueio anti-robô, ver abaixo).

Saída no mesmo formato de coletor.py (casa "cmf"). Votos: sim, nao, abst,
presidente (quem preside não vota) e falta (decisão de 23/11/2026: tudo que
não é voto aparece como "faltou"; o motivo fica em falta_detalhe):
  ausente na lista de presença, com justificativa -> ausencia_justificada
  ausente na lista de presença (ou AUSENTE)        -> nao_compareceu
  NÃO REGISTRADO e presente na sessão              -> nao_votou
Atenção: no relatório de votações, quem faltou à sessão inteira costuma
aparecer como "NÃO REGISTRADO", por isso o cruzamento com a presença.

Verificação anti-robô: o site às vezes troca a página pela verificação
(reCAPTCHA invisível). O coletor não tenta passar por ela: para e avisa
(BloqueioAntiRobo). O robots.txt da Câmara também marca /softcam/ (onde
ficam os relatórios) como fora do alcance de robôs. Por isso este coletor
ainda NÃO está agendado: falta a Câmara autorizar o acesso automático ou
liberar votos e presença na API (pedido em lei-de-acesso/pedidos-lai.md).

Precisa do pdftotext (pacote poppler-utils).
"""

import html
import re
import subprocess
import time
import unicodedata
from datetime import date, datetime

import requests

SITE = "https://www.cmf.sc.gov.br"
TIPOS_SESSAO = ("sessao_ordinaria", "sessao_extraordinaria")
HEADERS = {"User-Agent": "eaieleito-coletor/0.1"}
PAUSA = 1.5  # segundos entre pedidos: poucos acessos por dia, sem pressa

VOTO = {
    "FAVORÁVEL": ("sim", None),
    "FAVORAVEL": ("sim", None),
    "CONTRÁRIO": ("nao", None),
    "CONTRÁRIA": ("nao", None),
    "CONTRARIO": ("nao", None),
    "ABSTENÇÃO": ("abst", None),
    "ABSTENCAO": ("abst", None),
    "PRESIDENTE": ("presidente", None),
    "NÃO REGISTRADO": ("falta", "nao_votou"),
    "NAO REGISTRADO": ("falta", "nao_votou"),
}

_sessao = requests.Session()
_sessao.headers.update(HEADERS)


class BloqueioAntiRobo(RuntimeError):
    """O site respondeu com a página de verificação anti-robô em vez do conteúdo."""


def _get(url, params=None):
    for tentativa in range(3):
        try:
            resp = _sessao.get(url, params=params, timeout=90)
        except requests.ConnectionError:
            if tentativa == 2:
                raise
            time.sleep(5 * (tentativa + 1))
            continue
        time.sleep(PAUSA)
        if resp.status_code == 200:
            if b"<title>Bot Verification</title>" in resp.content[:2000]:
                # Não tentamos passar pela verificação: paramos e avisamos.
                raise BloqueioAntiRobo(f"verificação anti-robô em {resp.url}")
            return resp
        time.sleep(5 * (tentativa + 1))
    resp.raise_for_status()


def _texto_html(trecho):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", trecho))).strip()


def _chave(nome):
    """Nome sem acento, minúsculo e sem espaços extras, para casar o PDF com o cadastro."""
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", nome).strip().lower()


def _pdf_texto(conteudo):
    r = subprocess.run(["pdftotext", "-layout", "-", "-"], input=conteudo, capture_output=True, check=True)
    return r.stdout.decode("utf-8")


# ---------------------------------------------------------------- vereadores

def vereadores():
    """{nome-chave: (id, nome, partido)} de quem está em exercício, suplente ou licenciado."""
    cadastro = {}
    for situacao in (0, 1, 2):  # em exercício, suplentes, licenciados
        pagina = _get(f"{SITE}/camara/membros/exercicio/{situacao}").text
        for m in re.finditer(
            r'href="[^"]*/camara/membros/show/(\d+)"[^>]*>.*?nome-vereador">(.*?)</div>\s*'
            r'<div class="vereador-description">(.*?)</div>',
            pagina, re.S,
        ):
            nome = _texto_html(m.group(2))
            cadastro.setdefault(_chave(nome), (m.group(1), nome, _texto_html(m.group(3)) or None))
    return cadastro


# ------------------------------------------------------------------- sessões

def sessoes(inicio, fim):
    """Sessões de plenário entre as datas: [(id da pauta, datetime, título, tipo)]."""
    ini, fi = date.fromisoformat(inicio), date.fromisoformat(fim)
    achadas = []
    for tipo in TIPOS_SESSAO:
        for ano in range(fi.year, ini.year - 1, -1):
            pagina_n = 1
            while True:
                url = f"{SITE}/pautas/{tipo}/{ano}/{pagina_n}/0"
                pagina = _get(url).text
                itens = re.findall(
                    rf'href="[^"]*/pautas/{tipo}/{ano}/\d+/0/(\d+)"[^>]*>(.*?)</a>', pagina, re.S)
                mais_antiga = None
                for id_pauta, corpo in itens:
                    texto = _texto_html(corpo)
                    m = re.search(r"(\d{2}/\d{2}/\d{4}) (\d{2}:\d{2})", texto)
                    if not m:
                        continue
                    quando = datetime.strptime(f"{m.group(1)} {m.group(2)}", "%d/%m/%Y %H:%M")
                    mais_antiga = min(mais_antiga or quando, quando)
                    if ini <= quando.date() <= fi:
                        titulo = re.split(r"\s+Data e Hora", texto)[0].strip()
                        achadas.append((id_pauta, quando, titulo, tipo))
                proxima = f"/pautas/{tipo}/{ano}/{pagina_n + 1}/0\""
                if not itens or mais_antiga is None or mais_antiga.date() < ini or proxima not in pagina:
                    break
                pagina_n += 1
    # A mesma pauta pode aparecer mais de uma vez na página (destaque e lista).
    unicas = {s[0]: s for s in achadas}
    return sorted(unicas.values(), key=lambda s: s[1])


# ------------------------------------------------------------------ presença

def _presencas(id_pauta):
    """{nome-chave: situação} com situação "presente", "ausente" ou "justificada"."""
    url = f"{SITE}/softcam/pautas_presenca_print_pdf.php"
    resp = _get(url, params={"item": id_pauta, "assinatura": 0})
    if not resp.content.startswith(b"%PDF"):
        return {}, resp.url
    situacoes = {}
    for nome, valor in re.findall(r"^\s*\d+\.\s+(.+?)\s{2,}([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+?)\s*$",
                                  _pdf_texto(resp.content), re.M):
        valor = valor.upper()
        situacoes[_chave(nome)] = ("justificada" if "JUSTIF" in valor
                                   else "presente" if valor.startswith("PRESENTE") else "ausente")
    return situacoes, resp.url


# ------------------------------------------------------------------ votações

def _blocos_votacao(texto):
    """Separa o relatório em um bloco por votação (cada uma começa com o título)."""
    texto = re.sub(r"\f", "\n", texto)
    # Tira rodapé e cabeçalho de cada página.
    texto = re.sub(r"^.*(Rua Anita Garibaldi|Florianópolis/SC, Tel\.|www\.cmf\.sc\.gov\.br|"
                   r"Página \d+/\d+|ESTADO DE SANTA CATARINA|CÂMARA MUNICIPAL DE FLORIANÓPOLIS).*$",
                   "", texto, flags=re.M)
    partes = re.split(r"^\s*RELATÓRIO DE VOTAÇÕES\s*$", texto, flags=re.M)
    return [p for p in partes[1:] if p.strip()]


def _le_votacao(bloco):
    linhas = [l.strip() for l in bloco.splitlines()]
    materia = next((l for l in linhas if l), "")
    resto = linhas[linhas.index(materia) + 1:]

    def campo(rotulo):
        m = re.search(rf"{rotulo}:\s*(.+?)(?:\s{{2,}}|$)", bloco, re.M)
        return m.group(1).strip() if m else None

    # Ementa: linhas entre a matéria e "Autoria:".
    ementa = []
    for l in resto:
        if l.startswith("Autoria:") or l.startswith("Data e Hora"):
            break
        if l:
            ementa.append(l)
    votos = re.findall(r"^\s*\d+\.\s+(.+?)\s{2,}([A-ZÁÉÍÓÚÂÊÔÃÕÇ ]+?)\s*$", bloco, re.M)
    nominal_m = re.search(r"Votação (Nominal|Simbólica)", bloco)
    return {
        "materia": re.sub(r"\s+", " ", materia),
        "ementa": " ".join(ementa),
        "autoria": campo("Autoria"),
        "data_votacao": campo("Data e Hora da Votação"),
        "destino": campo("Destino"),
        "quorum": campo("Quórum"),
        "resultado": campo("Resultado"),
        "tipo": nominal_m.group(1) if nominal_m else None,
        "votos": votos,
    }


def _registro(cadastro, nome, voto, falta_detalhe=None, voto_oficial=None):
    id_ver, nome_oficial, partido = cadastro.get(_chave(nome), (None, nome, None))
    return {
        # Sem cadastro (ex.: suplente que já saiu): id pelo nome, para não perder o voto.
        "politico_id": f"ver-floripa-{id_ver}" if id_ver else f"ver-floripa-{re.sub(r'[^a-z0-9]+', '-', _chave(nome)).strip('-')}",
        "nome": nome_oficial,
        "partido": partido,
        "uf": "SC",
        "municipio": "Florianópolis",
        "voto": voto,
        "falta_detalhe": falta_detalhe,
        "voto_oficial": voto_oficial,
    }


def _votacoes_da_sessao(id_pauta, quando, titulo, cadastro):
    data_param = quando.strftime("%Y-%m-%d %H:%M:00")
    resp = _get(f"{SITE}/softcam/votacao_print_pdf.php", params={"data": data_param})
    pagina_pauta = f"{SITE}/pautas/{'sessao_ordinaria'}/{quando.year}/1/0/{id_pauta}"
    if not resp.content.startswith(b"%PDF"):
        return []
    blocos = _blocos_votacao(_pdf_texto(resp.content))
    if not blocos:
        return []
    presencas, url_presenca = _presencas(id_pauta)

    saida = []
    for n, bloco in enumerate(blocos, start=1):
        v = _le_votacao(bloco)
        votos = []
        for nome, oficial in v["votos"]:
            oficial = oficial.strip()
            situacao = presencas.get(_chave(nome))
            if oficial in ("AUSENTE", "NÃO REGISTRADO", "NAO REGISTRADO") and situacao in ("ausente", "justificada"):
                # A presença da sessão diz se faltou à sessão inteira e se justificou.
                detalhe = "ausencia_justificada" if situacao == "justificada" else "nao_compareceu"
                votos.append(_registro(cadastro, nome, "falta", detalhe, oficial))
            elif oficial == "AUSENTE":
                votos.append(_registro(cadastro, nome, "falta", "nao_compareceu", oficial))
            elif oficial in VOTO:
                categoria, detalhe = VOTO[oficial]
                votos.append(_registro(cadastro, nome, categoria, detalhe, oficial))
            else:  # valor desconhecido: não inventa voto, registra como não votou
                votos.append(_registro(cadastro, nome, "falta", "nao_votou", oficial))
        resultado = (v["resultado"] or "").lower()
        hora = (v["data_votacao"] or "").replace("/", "").replace(":", "").replace(" ", "")
        saida.append({
            "casa": "cmf",
            "id": f"cmf-{id_pauta}-{n:03d}" + (f"-{hora}" if hora else ""),
            "data": quando.date().isoformat(),
            "sessao": titulo,
            "descricao_oficial": f"{v['materia']}: {v['ementa']}",
            "materia": v["materia"],
            "ementa": v["ementa"],
            "autoria": v["autoria"],
            "etapa": v["destino"],
            "quorum": v["quorum"],
            "resultado_oficial": v["resultado"],
            "aprovada": True if resultado.startswith("aprovad") else False if resultado.startswith("rejeitad") else None,
            "nominal": v["tipo"] == "Nominal" and bool(votos),
            "votos": votos,
            "fonte": resp.url,
            "fonte_presenca": url_presenca,
            "fonte_pagina": pagina_pauta,
            "frase_simples": None,
            "pauta": None,
        })
    return saida


def coleta_camara_floripa(inicio, fim):
    """Votações do plenário da Câmara de Florianópolis entre as datas (AAAA-MM-DD, inclusivas)."""
    cadastro = vereadores()
    saida = []
    for id_pauta, quando, titulo, tipo in sessoes(inicio, fim):
        if quando > datetime.now():
            continue  # pauta publicada de sessão que ainda não aconteceu
        for v in _votacoes_da_sessao(id_pauta, quando, titulo, cadastro):
            v["fonte_pagina"] = v["fonte_pagina"].replace("/sessao_ordinaria/", f"/{tipo}/")
            saida.append(v)
    return saida


if __name__ == "__main__":
    import argparse
    from collections import Counter

    ap = argparse.ArgumentParser(description="Testa o coletor da Câmara de Florianópolis")
    ap.add_argument("--inicio", required=True)
    ap.add_argument("--fim", required=True)
    a = ap.parse_args()
    vs = coleta_camara_floripa(a.inicio, a.fim)
    print(f"{len(vs)} votações, {sum(v['nominal'] for v in vs)} nominais")
    for v in vs:
        print(v["id"], v["data"], v["materia"][:50], v["resultado_oficial"],
              dict(Counter(x["voto"] for x in v["votos"])),
              dict(Counter(x["falta_detalhe"] for x in v["votos"] if x["falta_detalhe"])))
