"""Inventaria evidência temporal por ID no índice público do SIJUT."""
import datetime as dt
import gzip
import hashlib
import json
import urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from zoneinfo import ZoneInfo

from atualizar_textos import AttachmentOnly, fetch_document

OUT = Path("auditoria/temporal")
DAY = dt.datetime.now(ZoneInfo("America/Sao_Paulo")).date().isoformat()


def preferred(ident):
    try:
        url, raw, doc = fetch_document(int(ident), "vigente")
    except AttachmentOnly as exc:
        url, raw, doc, _ = exc.payload
        status = "ficha_com_anexos"
    except (OSError, ValueError) as exc:
        return ident, dict(resultado="sem_resposta_util", detalhe=str(exc),
                           http=getattr(exc, "code", None))
    else:
        status = "resposta_com_segmentos"
    sha = hashlib.sha256(raw).hexdigest()
    arquivo = OUT / "respostas" / (sha + ".json.gz")
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_bytes(gzip.compress(raw, mtime=0))
    return ident, dict(resultado=status, visao_retornada=doc.get("visao"), fonte=url,
                       arquivo=str(arquivo), sha256=sha)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    state = json.loads(Path("coleta-textos.json").read_bytes())
    cobertura = json.loads(Path("cobertura.json").read_bytes())
    if cobertura["diferenca"] or cobertura["consulta"] != DAY:
        raise ValueError("O índice reconciliado precisa estar atualizado para a data de corte.")
    seen = set()
    counts = Counter()
    flags = Counter()
    exceptions = {}
    by_year = {}
    for path in sorted(Path("indice").glob("*.jsonl")):
        lines = []
        for line in path.read_text(encoding="utf8").splitlines():
            row = json.loads(line)
            ident = str(row["idAto"])
            if ident in seen:
                raise ValueError("ID duplicado: " + ident)
            seen.add(ident)
            meta = state.get(ident, {})
            rec = dict(id=int(ident), indice_vigente=row.get("vigente"), publicacao_indice=row.get("dataPublicacao"),
                       consulta_indice=cobertura["consulta"], fonte_indice=row.get("urlVisualizacao"),
                       consulta_texto=meta.get("consulta") or meta.get("consulta_anexos"))
            folder = Path("textos") / str(int(row["anoAto"]))
            raw_path = folder / (ident + ".json.gz")
            digest = meta.get("sha256")
            if not digest and meta.get("sha256_ficha_anexos"):
                digest = meta["sha256_ficha_anexos"]
                raw_path = folder / (ident + "-anexos") / (meta["visao_anexos"] + "-" + digest + ".json.gz")
            status = "sem_ficha_json_arquivada"
            if digest:
                raw = gzip.decompress(raw_path.read_bytes())
                doc = json.loads(raw)
                if str(doc["idAto"]) != ident or hashlib.sha256(raw).hexdigest() != digest:
                    raise ValueError("Resposta divergente: " + ident)
                start = doc.get("dataVigenciaInicio")
                hist = doc.get("historico") or []
                flag = doc.get("vigente")
                status = "marcador_e_inicio_disponiveis" if isinstance(flag, bool) and start else "dados_cadastrais_incompletos"
                if start:
                    dt.date.fromisoformat(start)
                idx = str(row.get("vigente"))
                if idx in {"0", "1"} and isinstance(flag, bool) and flag != (idx == "1"):
                    status = "marcador_divergente_entre_coletas"
                rec.update(sha256=digest, arquivo=str(raw_path), visao_solicitada=meta.get("visao") or meta.get("visao_anexos"),
                           visao_retornada=doc.get("visao"), inicio=start, vigente_na_ficha=flag,
                           publicacao_ficha=doc.get("dataPublicacao"), historico=hist)
            rec["cobertura_cadastral"] = status
            counts[status] += 1
            flags[str(rec["indice_vigente"])] += 1
            if meta.get("visao") == "original" and meta.get("visao_preferida") == "vigente":
                exceptions[ident] = dict(id=int(ident), data_consulta=DAY, sha256_original=digest,
                                         inicio=rec.get("inicio"), marcador=rec.get("vigente_na_ficha"),
                                         fonte_preferida=f"https://normasinternet2.receita.fazenda.gov.br/api/consulta-externa/ato/{ident}/visao/vigente")
            lines.append(json.dumps(rec, ensure_ascii=False, separators=(",", ":")))
        by_year[path.stem] = len(lines)
        (OUT / (path.stem + ".jsonl.gz")).write_bytes(gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0))
    if len(seen) != cobertura["registros_unicos"] or len(seen) != cobertura["total_consulta"]:
        raise ValueError("Cobertura incompleta")
    with ThreadPoolExecutor(max_workers=3) as pool:
        for ident, res in pool.map(preferred, sorted(exceptions, key=int)):
            exceptions[ident].update(res)
    (OUT / "excecoes.jsonl").write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in exceptions.values()), encoding="utf8")
    resumo = dict(data_corte=DAY, total=len(seen), por_arquivo=by_year, cobertura_cadastral=counts,
                  marcador_do_indice=flags, excecoes=len(exceptions),
                  resultados_reconsulta=Counter(i["resultado"] for i in exceptions.values()),
                  respostas_http=Counter(str(i["http"]) for i in exceptions.values() if i.get("http")),
                  alcance="Metadados das respostas arquivadas e do índice consultado no corte. Efeitos por dispositivo e redações históricas exigem conferência própria.")
    (OUT / "cobertura.json").write_text(json.dumps(resumo, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main()
