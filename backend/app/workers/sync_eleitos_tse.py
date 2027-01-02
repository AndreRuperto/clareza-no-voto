"""Importação incremental dos ELEITOS (não candidatos em geral) pelo TSE.

Fontes: consulta_cand_2022.zip e consulta_cand_2024.zip. Esses arquivos
registram o resultado eleitoral, não confirmam permanência no cargo
(afastamentos, renúncias, cassações etc. exigem fontes legislativas).
Não importamos 2026 como exercício atual antes da posse de 2027.
"""
import asyncio
import csv
import io
import logging
import tempfile
import zipfile
from datetime import date, datetime

import httpx
from sqlalchemy import select

from app.core.database import async_session
from app.models.politico import Politico

logger = logging.getLogger(__name__)

CARGOS = {
    2022: {"3": "governador", "7": "deputado_estadual", "8": "deputado_distrital"},
    2024: {"11": "prefeito", "13": "vereador"},
}
ELEICOES_ORDINARIAS = {2022: {"546", "547"}, 2024: {"619", "620"}}
UFS = set("AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split())
MANDATOS = {
    2022: (date(2023, 1, 1), date(2026, 12, 31)),
    2024: (date(2025, 1, 1), date(2028, 12, 31)),
}
TSE_CANDIDATOS = (
    "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/consulta_cand_{ano}.zip"
)


def _data(value: str | None):
    if not value or value in ("#NULO", "#NE", "-1"):
        return None
    try:
        return datetime.strptime(value.strip(), "%d/%m/%Y").date()
    except ValueError:
        return None


def _csvs(z: zipfile.ZipFile):
    all_files = [p for p in z.namelist() if p.lower().endswith(".csv")]
    brasil = [p for p in all_files if "BRASIL" in p.upper()]
    return brasil or all_files


def _eleito(row: dict, ano: int, cargo_filter: set[str] | None):
    # Os ZIPs também recebem eleições suplementares posteriores ao ano nominal.
    # Elas precisam de outro fluxo para definir posse/substituição, não destes mandatos.
    if (row.get("CD_ELEICAO") or "").strip() not in ELEICOES_ORDINARIAS[ano]:
        return None
    cargo = CARGOS[ano].get((row.get("CD_CARGO") or "").strip())
    if not cargo or (cargo_filter and cargo not in cargo_filter):
        return None
    resultado = (row.get("DS_SIT_TOT_TURNO") or "").strip().upper()
    if not resultado.startswith("ELEITO"):
        return None
    sq = (row.get("SQ_CANDIDATO") or "").strip()
    nome = (row.get("NM_URNA_CANDIDATO") or "").strip()
    uf = (row.get("SG_UF") or "").strip()
    if not sq or not nome or len(uf) != 2:
        return None
    municipio = (row.get("NM_UE") or "").strip().title() if ano == 2024 else None
    # O link de foto só usa o formato conhecido de 2024; falha no link não é
    # preenchimento válido e deve ser verificada separadamente no painel.
    sg_ue = (row.get("SG_UE") or "").strip()
    foto = (
        f"https://divulgacandcontas.tse.jus.br/divulga/rest/arquivo/img/2045202024/{sq}/{sg_ue}"
        if ano == 2024 and sg_ue else None
    )
    return {
        "id_externo_tse": sq,
        "nome": nome.title(),
        "nome_social": (row.get("NM_CANDIDATO") or "").strip().title() or None,
        "cargo_atual": cargo,
        "partido": (row.get("SG_PARTIDO") or "").strip() or None,
        "estado": uf,
        "municipio": municipio or None,
        "foto_url": foto,
        "data_nascimento": _data(row.get("DT_NASCIMENTO")),
        "data_inicio_mandato": MANDATOS[ano][0],
        "data_fim_mandato": MANDATOS[ano][1],
    }


async def _sync_eleitos_tse(
    ano: int = 2024, cargos: set[str] | None = None, *,
    uf: str | None = None, limit: int | None = None, dry_run: bool = False,
) -> int:
    if ano not in CARGOS:
        raise ValueError("Ano não suportado. Use 2022 ou 2024.")
    if cargos and not cargos.issubset(set(CARGOS[ano].values())):
        raise ValueError("Cargo incompatível com a eleição")
    if uf is not None and uf not in UFS:
        raise ValueError("UF inválida")
    if limit is not None and (isinstance(limit, bool) or limit < 1):
        raise ValueError("O limite deve ser positivo")

    # Candidatos podem aparecer em mais de um arquivo ou turno: upsert por SQ_CANDIDATO.
    async with async_session() as db:
        result = await db.execute(
            select(Politico).where(Politico.id_externo_tse.is_not(None))
        )
        existentes = {p.id_externo_tse: p for p in result.scalars().all()}
    vistos = set()
    novos = 0
    atualizados = 0

    async with httpx.AsyncClient(follow_redirects=True, timeout=180) as client:
        # Arquivo grande: processa do disco e as linhas CSV em streaming,
        # sem response.content nem f.read() de dezenas de milhões de linhas.
        with tempfile.TemporaryFile() as temp:
            async with client.stream("GET", TSE_CANDIDATOS.format(ano=ano)) as resp:
                resp.raise_for_status()
                async for chunk in resp.aiter_bytes(chunk_size=1024 * 1024):
                    temp.write(chunk)
            temp.seek(0)
            with zipfile.ZipFile(temp) as zipf:
                arquivos = _csvs(zipf)
                if not arquivos:
                    raise ValueError("Nenhum CSV encontrado no arquivo do TSE")
                async with async_session() as db:
                    for arquivo in arquivos:
                        if limit is not None and novos + atualizados >= limit:
                            break
                        logger.info("Processando %s", arquivo)
                        with zipf.open(arquivo) as raw:
                            reader = csv.DictReader(
                                io.TextIOWrapper(raw, encoding="latin-1", newline=""),
                                delimiter=";", quotechar='"',
                            )
                            for row in reader:
                                if limit is not None and novos + atualizados >= limit:
                                    break
                                parsed = _eleito(row, ano, cargos)
                                if not parsed or (uf and parsed["estado"] != uf):
                                    continue
                                sq = parsed["id_externo_tse"]
                                if sq in vistos:
                                    continue
                                vistos.add(sq)
                                politico = existentes.get(sq)
                                if politico and politico.cargo_atual in ("ex-deputado", "deputado", "senador"):
                                    continue
                                if dry_run:
                                    if politico:
                                        atualizados += 1
                                    else:
                                        novos += 1
                                    continue
                                if politico:
                                    # Não sobrescrever atualizações posteriores de fontes
                                    # legislativas para campos de mandato/cargo.
                                    if politico.cargo_atual in ("ex-deputado", "deputado", "senador"):
                                        continue
                                    for campo in ("nome", "nome_social", "partido", "estado", "municipio"):
                                        if parsed[campo]:
                                            setattr(politico, campo, parsed[campo])
                                    for campo in ("foto_url", "data_nascimento", "data_inicio_mandato", "data_fim_mandato"):
                                        if getattr(politico, campo) is None and parsed[campo] is not None:
                                            setattr(politico, campo, parsed[campo])
                                    db.add(politico)
                                    atualizados += 1
                                else:
                                    politico = Politico(**parsed)
                                    db.add(politico)
                                    existentes[sq] = politico
                                    novos += 1
                                if (novos + atualizados) % 500 == 0:
                                    await db.commit()
                    await db.commit()

    logger.info("TSE %s (uf=%s, simulação=%s): %d novos, %d atualizados", ano, uf, dry_run, novos, atualizados)
    return novos + atualizados


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:
        @celery_app.task(name="app.workers.sync_eleitos_tse.sync_eleitos_tse", bind=True, max_retries=2)
        def sync_eleitos_tse(self, ano: int = 2024, uf: str | None = None,
                             limit: int | None = None, dry_run: bool = False,
                             cargos: list[str] | None = None):
            try:
                return asyncio.run(_sync_eleitos_tse(
                    ano, set(cargos) if cargos else None, uf=uf, limit=limit, dry_run=dry_run,
                ))
            except Exception as exc:
                logger.exception("Falha importação TSE %s", ano)
                raise self.retry(exc=exc, countdown=120) from exc
except ImportError:
    pass


if __name__ == "__main__":
    import sys

    logging.basicConfig(level=logging.INFO)
    simular = "--simular" in sys.argv
    print(asyncio.run(_sync_eleitos_tse(int(sys.argv[1]), dry_run=simular)), "registros", "(simulação)" if simular else "")
