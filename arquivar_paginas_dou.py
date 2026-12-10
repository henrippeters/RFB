"""Preserva páginas da Imprensa Nacional vinculadas às fichas sem inteiro teor."""
import datetime
import hashlib
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

DESTINO = Path("auditoria/dou")
FICHAS = Path("auditoria/recuperacao-25-fichas-2026-12-10.json")
paginas = {}
for ficha in json.loads(FICHAS.read_bytes())["fichas"]:
    data, pagina = re.search(r"(\d{2}/\d{2}/\d{4}).*página (\d+)", ficha["publicacao"]).groups()
    if int(data[-4:]) >= 2016:
        paginas.setdefault((data, int(pagina)), []).append(ficha["idAto"])
for extra in [("02/05/2016", 33), ("31/10/2024", 130), ("25/11/2024", 65), ("25/11/2024", 66), ("08/09/2017", 686)]:
    paginas.setdefault(extra, [])
historicas = {
    "16/01/1991:22": [
        1166,
        "1ac58066b9b6998130eb90b8f3de0725e436de04020db9854ea9907138099115"
    ],
    "16/01/1991:23": [
        1167,
        "45d2287b64a7e7c86d841f23c5089d7ac40858d8a4fe0af1d9fff4c96b4c2a4e"
    ],
    "27/03/1995:9": [
        4153,
        "5e8deaf3fbe6de865f5030dbedbe2a0b02134a91e87bbf46fa87e0a3157ffaf2"
    ],
    "27/03/1995:10": [
        4154,
        "0d55368af89850d5638504d13ac0f4477b0e88ce55eac8f695e3638840b6658b"
    ]
}
for chave in historicas:
    data, numero = chave.split(":")
    paginas[data, int(numero)] = [12812 if data.endswith("1991") else 23258]
DESTINO.mkdir(parents=True, exist_ok=True)
registros = []
for (data, pagina), ids in sorted(paginas.items()):
    dia = datetime.datetime.strptime(data, "%d/%m/%Y").date()
    jornal = "515" if dia.year >= 2018 else "1"
    url = "https://pesquisa.in.gov.br/imprensa/servlet/INPDFViewer?" + urlencode(
        dict(jornal=jornal, pagina=pagina, data=data, captchafield="firstAccess"))
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=45) as resp:
        raw = resp.read()
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-2048:]:
        raise ValueError("Resposta sem PDF para " + url)
    historica = historicas.get(f"{data}:{pagina}")
    impressa = historica[0] if historica else pagina
    arquivo = DESTINO / f"{dia}-s1-p{impressa}.pdf"
    with tempfile.TemporaryDirectory() as temp:
        tmp = Path(temp) / "pagina.pdf"
        tmp.write_bytes(raw)
        texto = subprocess.check_output(["pdftotext", "-raw", str(tmp), "-"]).decode()
    codigo = dia.strftime("%Y%m%d") + str(pagina).zfill(5)
    if historica and hashlib.sha256(raw).hexdigest() != historica[1]:
        raise ValueError("Fac-símile histórico mudou: " + url)
    if not historica and codigo not in re.sub(r"\s+", "", texto):
        raise ValueError("Código de autenticação não corresponde à data e página: " + url)
    arquivo.write_bytes(raw)
    arquivo.with_suffix('.txt').write_text(texto, encoding='utf8')
    registros.append(dict(data=data, pagina=impressa, pagina_no_leitor=pagina, secao=1, ids_referenciados=ids, fonte=url,
                          arquivo=arquivo.as_posix(), sha256=hashlib.sha256(raw).hexdigest()))
(DESTINO / "paginas.json").write_text(json.dumps(registros, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
