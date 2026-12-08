import asyncio
import logging
import re
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# Tribunals most relevant for federal politicians
TRIBUNAIS_PRIORITARIOS = [
    "stj",
    "tse",
    "trf1",  # Brasilia region
    "trf3",  # SP/MS
]


def _clean_numero(numero: str) -> str:
    """Remove dots, dashes, slashes from process number for search."""
    return re.sub(r"[.\-/]", "", numero)


async def buscar_processos(
    tribunal: str, termo: str, size: int = 10
) -> list[dict]:
    """Search judicial processes in DataJud by free-text term."""
    if not settings.DATAJUD_API_KEY:
        logger.warning("DATAJUD_API_KEY not configured, skipping processos sync")
        return []

    url = f"https://api-publica.datajud.cnj.jus.br/api_publica_{tribunal}/_search"
    headers = {
        "Authorization": f"APIKey {settings.DATAJUD_API_KEY}",
        "Content-Type": "application/json",
    }
    body = {
        "query": {
            "multi_match": {
                "query": termo,
                "fields": [
                    "numeroProcesso",
                    "classe.nome",
                    "assuntos.nome",
                    "orgaoJulgador.nome",
                ],
            }
        },
        "size": size,
    }

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(url, json=body, headers=headers)
        if response.status_code == 404:
            return []
        response.raise_for_status()
        data = response.json()

    hits = data.get("hits", {}).get("hits", [])
    return [h["_source"] for h in hits]


def parse_processo(raw: dict, politico_id: int, tribunal: str, nome: str) -> dict:
    """Parse DataJud Elasticsearch response into our ProcessoJudicial model fields."""
    # Determine polo (ativo/passivo) by checking party names
    polo = None
    nome_upper = nome.strip().upper()

    for parte in raw.get("poloAtivo", []):
        if nome_upper in (parte.get("nome") or "").upper():
            polo = "ativo"
            break
    if not polo:
        for parte in raw.get("poloPassivo", []):
            if nome_upper in (parte.get("nome") or "").upper():
                polo = "passivo"
                break

    assuntos = raw.get("assuntos", [])
    assunto_str = None
    if assuntos:
        first = assuntos[0]
        if isinstance(first, dict):
            assunto_str = first.get("nome")
        elif isinstance(first, list) and first and isinstance(first[0], dict):
            assunto_str = first[0].get("nome")
        elif isinstance(first, str):
            assunto_str = first

    movimentos = raw.get("movimentos", [])
    ultima_mov = None
    if movimentos:
        # Sort by date descending and take the first
        sorted_movs = sorted(movimentos, key=lambda m: m.get("dataHora", ""), reverse=True)
        ultima_mov = sorted_movs[0].get("nome")

    data_ajuiz = None
    if raw.get("dataAjuizamento"):
        try:
            data_ajuiz = date.fromisoformat(raw["dataAjuizamento"].split("T")[0])
        except (ValueError, AttributeError):
            pass

    data_atualizacao = None
    if raw.get("dataHoraUltimaAtualizacao"):
        try:
            data_atualizacao = date.fromisoformat(
                raw["dataHoraUltimaAtualizacao"].split("T")[0]
            )
        except (ValueError, AttributeError):
            pass

    return {
        "politico_id": politico_id,
        "numero_processo": _clean_numero(raw.get("numeroProcesso", "")),
        "numero_formatado": raw.get("formato", {}).get("numero"),
        "tribunal": tribunal.upper(),
        "classe": (raw.get("classe") or {}).get("nome"),
        "assunto": assunto_str,
        "orgao_julgador": (raw.get("orgaoJulgador") or {}).get("nome"),
        "data_ajuizamento": data_ajuiz,
        "data_ultima_atualizacao": data_atualizacao,
        "grau": raw.get("grau"),
        "polo": polo,
        "descricao_movimentacao": ultima_mov,
    }


def _nome_presente_no_processo(nome: str, raw: dict) -> bool:
    """Check if the politician's name appears in any party of the process."""
    nome_upper = nome.strip().upper()

    for polo_key in ("poloAtivo", "poloPassivo"):
        for parte in raw.get(polo_key, []):
            parte_nome = (parte.get("nome") or "").upper()
            if nome_upper in parte_nome or parte_nome in nome_upper:
                return True

    return False


async def _sync_processos(offset: int = 0, limit: int | None = None) -> int:
    """Sync judicial processes from DataJud for all politicians.

    `offset`/`limit` recortam a lista de deputados e senadores (ordenada por id), para o
    painel rodar em lotes com progresso.
    """
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.processo import ProcessoJudicial

    if not settings.DATAJUD_API_KEY:
        logger.warning("DATAJUD_API_KEY not set. Skipping processos sync.")
        return 0

    logger.info("Starting processos sync from DataJud")

    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.nome, Politico.cargo_atual).where(
                Politico.cargo_atual.in_(["deputado", "senador"]),
            ).order_by(Politico.id).offset(offset).limit(limit)
        )
        politicos = result.all()

    logger.info("Found %d politicos to sync processos", len(politicos))

    BATCH_SIZE = 50

    async with async_session() as db:
        existing_result = await db.execute(
            select(ProcessoJudicial.politico_id, ProcessoJudicial.numero_processo)
        )
        existing = {(r[0], r[1]) for r in existing_result.all()}

    count = 0
    for i in range(0, len(politicos), BATCH_SIZE):
        batch = politicos[i : i + BATCH_SIZE]
        batch_count = 0

        async with async_session() as db:
            for politico_id, nome, _cargo_atual in batch:
                # Os 4 tribunais ao mesmo tempo: cada busca no DataJud leva vários segundos
                respostas = await asyncio.gather(
                    *(buscar_processos(t, nome, size=10) for t in TRIBUNAIS_PRIORITARIOS),
                    return_exceptions=True,
                )
                for tribunal, resultados in zip(TRIBUNAIS_PRIORITARIOS, respostas, strict=False):
                    if isinstance(resultados, Exception):
                        logger.warning(
                            "Failed to search processos for %s @ %s: %s",
                            nome, tribunal, resultados,
                        )
                        continue

                    for raw in resultados:
                        numero = _clean_numero(raw.get("numeroProcesso", ""))
                        if not numero:
                            continue

                        if (politico_id, numero) in existing:
                            continue

                        has_polo_data = any(
                            raw.get(k) for k in ("poloAtivo", "poloPassivo")
                        )
                        if has_polo_data and not _nome_presente_no_processo(nome, raw):
                            continue

                        try:
                            parsed = parse_processo(raw, politico_id, tribunal, nome)
                            db.add(ProcessoJudicial(**parsed))
                            existing.add((politico_id, numero))
                            batch_count += 1
                            logger.info(
                                "Added processo: %s @ %s (%s)",
                                nome, tribunal.upper(), numero,
                            )
                        except Exception as e:
                            logger.warning("Failed to parse processo for %s: %s", nome, e)
                            continue

                await asyncio.sleep(2.0)

            await db.commit()

        count += batch_count
        logger.info(
            "Batch %d-%d committed: %d processos (total: %d)",
            i, i + len(batch), batch_count, count,
        )

    logger.info("Processos sync complete: %d new records", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_processos(self):
            """Sync judicial processes from DataJud."""
            try:
                asyncio.run(_sync_processos())
            except Exception as exc:
                logger.error("Failed to sync processos: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
