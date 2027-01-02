"""Coletor da Assembleia Legislativa de Santa Catarina (deputados estaduais).

Fonte oficial: e-Legis (portalelegis.alesc.sc.gov.br), páginas HTML, sem IA:
  /sessoes-plenarias?inicio=&fim=              sessões do período
  /sessoes-plenarias/{id}/ordem-do-dia         o que foi votado, e se foi nominal
  /extrato-votacao/{id}                        voto de cada deputado (só nas nominais)
  /sessoes-plenarias/{id}/presenca             situação de cada um dos 40 na sessão

Limites da fonte:
  - o extrato só traz quem votou. Quem falta sai da lista de presença da sessão;
  - várias sessões extraordinárias não têm lista de presença, ou têm uma só com os
    presentes. Nelas os nomes vêm da sessão mais próxima com lista completa, e quem
    não aparece sai como falta sem `falta_detalhe`, porque a fonte não diz o motivo;
  - o extrato não diz quem presidia a sessão. Quem preside pode não votar, por isso a falta do
    presidente da Assembleia sai com `pode_ter_presidido`: não publicar como "faltou" sem conferir;
  - em mensagem de veto (MSV), "sim" mantém o veto e "não" derruba. Derrubar pede 21 "não", por
    isso um veto pode ser mantido com mais "não" que "sim" (conferido nos despachos de 1º/12/2026).
    `veto_mantido` guarda o desfecho;
  - votação simbólica não tem voto individual (`nominal: false`).
"""

import html
import re
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

import requests

SITE = "https://portalelegis.alesc.sc.gov.br"
PAUSA = 0.5
VOTO = {"sim": "sim", "não": "nao", "abstenção": "abst", "em branco": "abst", "branco": "abst", "obstrução": "obstrucao"}
# Partido e e-mail, de www.alesc.sc.gov.br/deputados/, lidos em 01/01/2027. O e-Legis não traz partido.
# A legislatura acaba em 31/01/2027: refazer a lista em 1º de fevereiro.
DEPUTADOS = {
    "Alex Brasil": ("PL", "alexbrasil@alesc.sc.gov.br"),
    "Altair Silva": ("PP", "dep.altairsilva@alesc.sc.gov.br"),
    "Ana Campagnolo": ("PL", "ana@alesc.sc.gov.br"),
    "Antídio Lunelli": ("MDB", "depantidiolunelli@alesc.sc.gov.br"),
    "Berlanda": ("PSD", "deputadoberlanda@alesc.sc.gov.br"),
    "Camilo Martins": ("PL", "camilo@camilomartins.com.br"),
    "Carlos Humberto": ("PL", "deputadocarloshumberto@alesc.sc.gov.br"),
    "Dr. Vicente Caropreso": ("União Brasil", "dr.vicente@alesc.sc.gov.br"),
    "Fabiano da Luz": ("PT", "fabiano@fabianodaluz.com.br"),
    "Fernando Krelling": ("MDB", "fernandokrelling@alesc.sc.gov.br"),
    "Ivan Naatz": ("PL", "ivannaatz@alesc.sc.gov.br"),
    "Jair Miotto": ("PL", "jairmiotto@alesc.sc.gov.br"),
    "Jerry Comper": ("MDB", "deputadojerry@gmail.com"),
    "Jessé Lopes": ("PL", "dep.jesselopes@alesc.sc.gov.br"),
    "José Milton Scheffer": ("PP", "josemilton@alesc.sc.gov.br"),
    "Julio Garcia": ("PSD", "juliogarcia@alesc.sc.gov.br"),
    "Junior Cardoso": ("PL", "deputadojuniorcardoso@alesc.sc.gov.br"),
    "Lucas Neves": ("Republicanos", "lucasneves@alesc.sc.gov.br"),
    "Luciane Carminatti": ("PT", "lucianecarminatti13@gmail.com"),
    "Marcius Machado": ("PL", "marcius.machado@alesc.sc.gov.br"),
    "Marcos da Rosa": ("PL", "depmarcosdarosa@alesc.sc.gov.br"),
    "Marcos Vieira": ("PSDB", "marcosvieira@alesc.sc.gov.br"),
    "Mário Motta": ("PSD", "secretariado@deputadomariomotta.com.br"),
    "Marquito": ("PSOL", "marquitopsol@gmail.com"),
    "Matheus Cadorin": ("Novo", "contato@matheuscadorin.com.br"),
    "Maurício Eskudlark": ("PL", "eskudlark@alesc.sc.gov.br"),
    "Maurício Peixer": ("PL", "deputadopeixer@alesc.sc.gov.br"),
    "Mauro de Nadal": ("MDB", "maurodenadal@alesc.sc.gov.br"),
    "Napoleão Bernardes": ("PSD", "gabinete@napoleaobernardes.com.br"),
    "Neodi Saretta": ("PT", "gabinetesaretta@alesc.sc.gov.br"),
    "Oscar Gutz": ("PL", "gabineteoscargutz@alesc.sc.gov.br"),
    "Padre Pedro Baldissera": ("PT", "padrepedro@alesc.sc.gov.br"),
    "Paulinha": ("Podemos", "gabinetepaulinha@gmail.com"),
    "Pepê Collaço": ("PP", "pepe.collaco@alesc.sc.gov.br"),
    "Rodrigo Minotto": ("PDT", "rodrigominotto@alesc.sc.gov.br"),
    "Sargento Lima": ("PL", "dep.sargentolima@alesc.sc.gov.br"),
    "Sérgio Guimarães": ("União Brasil", "sergioguimaraes@alesc.sc.gov.br"),
    "Sérgio Motta": ("Republicanos", "depsergiomotta@alesc.sc.gov.br"),
    "Tiago Zilli": ("MDB", "deptiagozilli@alesc.sc.gov.br"),
    "Volnei Weber": ("MDB", "volneiweber@alesc.sc.gov.br"),
}
# Presidente da Assembleia. Quem preside a sessão pode não votar, e a fonte não diz quem presidia.
PRESIDENTE = "Julio Garcia"
_sessao = requests.Session()
_sessao.headers["User-Agent"] = "eaieleito-coletor/0.1"


def _get(caminho, ajax=False, **params):
    for i in range(3):
        try:
            # O botão "Extrato de votação" da página faz o pedido com este cabeçalho.
            r = _sessao.get(SITE + caminho, params=params, timeout=60,
                            headers={"X-Requested-With": "XMLHttpRequest"} if ajax else {})
        except (requests.ConnectionError, requests.Timeout):
            if i == 2:
                raise
        else:
            time.sleep(PAUSA)
            if r.ok:
                return r.text
            if i == 2:
                r.raise_for_status()
        time.sleep(3 * (i + 1))


def _t(trecho):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", trecho)).split())


def _linhas(pagina):
    """Pares (nome, valor) das tabelas de duas colunas."""
    linhas = [re.findall(r"<t([dh])[^>]*>(.*?)</t[dh]>", tr, re.S) for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", pagina, re.S)]
    return [(_t(l[0][1]), _t(l[1][1])) for l in linhas if len(l) == 2 and l[0][0] == l[1][0] == "d"]


def _extrato(pagina):
    """Pares (nome, voto) do extrato: um cartão por deputado."""
    return [(_t(a), _t(b)) for a, b in re.findall(r"<div>([^<]+)</div>\s*<div>\s*(<span class=\"badge.*?</span>)", pagina, re.S)]


def sessoes(inicio, fim):
    achadas, n = [], 1
    while True:
        p = _get("/sessoes-plenarias", inicio=inicio, fim=fim, page=n)
        for c in p.split('<div class="card card-alesc')[1:]:
            quando = re.search(r"(\d\d/\d\d/\d{4}) · (\d\d:\d\d)", c)
            sid = re.search(r"/sessoes-plenarias/(\w+)/ordem-do-dia", c)
            if quando and sid and "Realizada" in c:
                achadas.append({"id": sid[1], "titulo": _t(re.search(r"<h4.*?</h4>", c, re.S)[0]),
                                "quando": datetime.strptime(" ".join(quando.groups()), "%d/%m/%Y %H:%M")})
        if f"page={n + 1}" not in p:
            return sorted(achadas, key=lambda s: s["quando"])
        n += 1


def _presenca(sid):
    # A ficha da sessão usa <th>; só a lista de deputados tem duas colunas <td>.
    return dict(_linhas(_get(f"/sessoes-plenarias/{sid}/presenca")))


def _detalhe(situacao):
    if situacao is None:
        return None
    s = situacao.lower()
    return "nao_votou" if s.startswith("presente") else "ausencia_justificada" if "justificada" in s and "não" not in s else "nao_compareceu"


def _registro(nome, voto, detalhe=None, oficial=None):
    chave = re.sub(r"[^a-z0-9]+", "-", _sem_acento(nome)).strip("-")
    return {"politico_id": f"dep-sc-{chave}", "nome": nome, "partido": DEPUTADOS.get(nome, (None, None))[0], "uf": "SC",
            "voto": voto, "falta_detalhe": detalhe, "voto_oficial": oficial,
            "pode_ter_presidido": nome == PRESIDENTE and voto == "falta" and detalhe != "ausencia_justificada"}


def _sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.lower()) if not unicodedata.combining(c))


def coleta_alesc(inicio, fim):
    lista = sessoes(inicio, fim)
    with ThreadPoolExecutor(4) as ex:
        presencas = dict(zip([s["id"] for s in lista], ex.map(lambda s: _presenca(s["id"]), lista)))
        paginas = dict(zip([s["id"] for s in lista], ex.map(lambda s: _get(f"/sessoes-plenarias/{s['id']}/ordem-do-dia"), lista)))
        links = [x for p in paginas.values() for x in re.findall(r"/extrato-votacao/\w+", p)]
        extratos = dict(zip(links, ex.map(lambda x: _get(x, ajax=True), links)))
    # Lista completa traz presentes e ausentes; a de algumas extraordinárias só traz presentes.
    com_lista = [s for s in lista if any(not v.lower().startswith("presente") for v in presencas[s["id"]].values())]
    saida = []
    for s in lista:
        pres = presencas[s["id"]]
        vizinha = min(com_lista, key=lambda o: abs(o["quando"] - s["quando"]), default=None)
        nomes = list(pres if s in com_lista or not vizinha else {**presencas[vizinha["id"]], **pres})
        pagina = paginas[s["id"]]
        for n, b in enumerate(pagina.split('<div class="border-bottom mb-3">')[1:], 1):
            materia = re.search(r'<a href="(/proposicoes/\w+)">(.*?)</a>', b, re.S)
            if not materia:
                continue
            selos = [_t(x) for x in re.findall(r'<span class="badge[^>]*>(.*?)</span>', b, re.S)]
            ext = re.search(r"/extrato-votacao/\w+", b)
            votos, etapa = [], None
            if ext:
                e = extratos[ext[0]]
                pares = _extrato(e)
                if not pares:
                    print(f"  aviso: extrato sem votos em {ext[0]}")
                for nome, v in pares:
                    if v.lower() not in VOTO:
                        print(f"  aviso: voto desconhecido {v!r} em {ext[0]}")
                    votos.append(_registro(nome, VOTO.get(v.lower(), "falta"), None, v))
                ja = {_sem_acento(x["nome"]) for x in votos}
                fora = ja - {_sem_acento(x) for x in nomes}
                if fora:
                    print(f"  aviso: votou e não está na lista de presença: {fora}")
                votos += [_registro(x, "falta", _detalhe(pres.get(x))) for x in nomes if _sem_acento(x) not in ja]
            resultado = next((x for x in selos if not x.startswith("Votação")), None)
            ementa = re.search(r"<p class=\"fst-italic[^>]*>(.*?)</p>", b, re.S)
            r = (resultado or "").lower()
            saida.append({
                "casa": "alesc", "id": f"alesc-{s['id']}-{n:03d}", "data": s["quando"].date().isoformat(), "sessao": s["titulo"],
                "materia": _t(materia[2]), "ementa": _t(ementa[1]) if ementa else None,
                "descricao_oficial": f"{_t(materia[2])}: {_t(ementa[1]) if ementa else ''}",
                "autoria": ", ".join(_t(x) for x in re.findall(r"<li>(.*?)</li>", b, re.S)) or None,
                "resultado_oficial": resultado,
                "aprovada": True if r.startswith("aprovad") else False if r.startswith("rejeitad") else None,
                "nominal": bool(votos), "votos": votos, "presenca_publicada": s in com_lista,
                "veto_mantido": r.startswith("aprovad") if _t(materia[2]).startswith("MSV") and r.startswith(("aprovad", "rejeitad")) else None,
                "fonte": f"{SITE}/sessoes-plenarias/{s['id']}/ordem-do-dia", "fonte_presenca": f"{SITE}/sessoes-plenarias/{s['id']}/presenca",
                "fonte_materia": SITE + materia[1], "frase_simples": None, "pauta": None,
            })
    return saida
