import asyncio
import logging
from collections import Counter
from datetime import date, datetime

import httpx
from sqlalchemy import case, select, update

logger = logging.getLogger(__name__)

CEAPS_API_URL = "https://adm.senado.gov.br/adm-dadosabertos/api/v1/senadores/despesas_ceaps/{year}"
# Quem saiu continua recebendo as notas lançadas com atraso. As duas consultas da carga (quem casar e o
# que já está gravado) usam a mesma lista: se só a primeira incluísse os ex-senadores, tudo duplicaria.
CARGOS_SENADO = ("senador", "ex-senador")


def _normalize(name: str) -> str:
    import unicodedata
    nfkd = unicodedata.normalize("NFKD", name)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).upper().strip()


def _ano_competencia(rec: dict, ano: int) -> int:
    """Ano informado pelo Senado para a despesa; sem ele, o ano pedido na carga."""
    try:
        return int(rec.get("ano") or ano)
    except (TypeError, ValueError):
        return ano


def _parse_date(date_str: str) -> date | None:
    if not date_str:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(date_str.strip(), fmt).date()
        except ValueError:
            continue
    return None


async def _sync_gastos_senado(ano: int = 2024) -> int:
    """Sync CEAPS senator expenses from the Senado open data API."""
    from app.core.database import async_session
    from app.models.gasto import Gasto
    from app.models.politico import Politico

    logger.info("Starting CEAPS sync for year %d", ano)

    # Fetch all senators
    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.nome, Politico.id_externo_senado)
            .where(Politico.cargo_atual.in_(CARGOS_SENADO))
            # Quem está no cargo por último: num nome repetido, é dele que o mapa de nomes fica
            .order_by(case((Politico.cargo_atual == "senador", 1), else_=0))
        )
        senadores = result.all()

    # Build name lookup: normalized name -> politico_id
    name_map: dict[str, int] = {}
    code_map: dict[int, int] = {}
    for pid, nome, id_senado in senadores:
        name_map[_normalize(nome)] = pid
        if id_senado:
            code_map[int(id_senado)] = pid

    logger.info("Loaded %d senators for matching", len(senadores))

    # Fetch CEAPS data from API
    url = CEAPS_API_URL.format(year=ano)
    async with httpx.AsyncClient(follow_redirects=True, timeout=60) as client:
        response = await client.get(url)
        if response.status_code != 200:
            # Erro, não 0: devolver 0 fazia o passo contar como ok e o buraco nos dados passar despercebido
            raise RuntimeError(f"CEAPS {ano}: a API do Senado respondeu HTTP {response.status_code}")
        records = response.json()

    logger.info("Fetched %d CEAPS records for %d", len(records), ano)

    # Load existing gastos to avoid duplicates
    async with async_session() as db:
        existing_result = await db.execute(
            select(Gasto.politico_id, Gasto.data, Gasto.valor, Gasto.fornecedor,
                   Gasto.id, Gasto.ano_competencia)
            .join(Politico, Politico.id == Gasto.politico_id)
            .where(Politico.cargo_atual.in_(CARGOS_SENADO))
        )
        # chave -> linhas gravadas com ela: (id, ano de competência gravado). Despesas idênticas são reais
        # (dois táxis iguais no mesmo dia): a n-ésima da carga corresponde à n-ésima gravada, como na ADR 005.
        existing: dict[tuple, list[tuple[int, int | None]]] = {}
        for r in existing_result.all():
            existing.setdefault((r[0], str(r[1]), round(float(r[2]), 2), (r[3] or "")[:50]), []).append((r[4], r[5]))
    vistos: Counter[tuple] = Counter()

    count = 0
    batch = []
    # Linhas antigas sem ano de competência, que recebem o da fonte: id -> ano
    competencias: dict[int, int] = {}

    async with async_session() as db:
        for rec in records:
            cod_senador = rec.get("codSenador")
            nome_senador = rec.get("nomeSenador", "")
            valor = rec.get("valorReembolsado", 0)
            if not valor or valor <= 0:
                continue

            # Match to politico_id
            politico_id = code_map.get(cod_senador)
            if not politico_id:
                politico_id = name_map.get(_normalize(nome_senador))
            if not politico_id:
                continue

            data = _parse_date(rec.get("data", ""))
            if not data:
                continue

            # A data do documento vem digitada à mão e às vezes errada (0202-02-24, 1965-10-19);
            # o ano informado pelo Senado é o que vale para totais e comparações.
            ano_comp = _ano_competencia(rec, ano)

            fornecedor = (rec.get("fornecedor") or "")[:255]
            dedup_key = (politico_id, str(data), round(float(valor), 2), fornecedor[:50])
            ocorrencia = vistos[dedup_key]
            vistos[dedup_key] += 1
            gravadas = existing.get(dedup_key, [])
            if ocorrencia < len(gravadas):
                gasto_id, gravado = gravadas[ocorrencia]
                if gravado is None:
                    competencias[gasto_id] = ano_comp
                continue

            batch.append(Gasto(
                politico_id=politico_id,
                data=data,
                valor=float(valor),
                categoria=(rec.get("tipoDespesa") or "Outros")[:100],
                fornecedor=fornecedor,
                documento_url=None,
                ano_competencia=ano_comp,
            ))
            count += 1

            if len(batch) >= 500:
                db.add_all(batch)
                await db.flush()
                batch = []

        if batch:
            db.add_all(batch)

        if competencias:
            await db.execute(
                update(Gasto),
                [{"id": gid, "ano_competencia": a} for gid, a in competencias.items()],
            )

        await db.commit()

    logger.info("CEAPS sync complete for %d: %d new records, %d com ano de competência preenchido",
                ano, count, len(competencias))
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_gastos_senado(self, ano: int = 2024):
            """Sync CEAPS senator expenses."""
            try:
                asyncio.run(_sync_gastos_senado(ano))
            except Exception as exc:
                logger.error("Failed to sync CEAPS: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
