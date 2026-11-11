import asyncio
import logging
from datetime import date

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def parse_deputado(raw: dict) -> dict:
    return {
        "nome": raw["nome"],
        "partido": raw.get("siglaPartido"),
        "estado": raw.get("siglaUf"),
        "foto_url": raw.get("urlFoto"),
        "cargo_atual": "deputado",
        "id_externo_camara": str(raw["id"]),
        "legislatura": raw.get("idLegislatura"),
    }


async def fetch_deputados(legislatura: int | None = None, *, em_exercicio: date | None = None) -> list[dict]:
    all_deputados = []
    params: dict = {"itens": 100, "pagina": 1, "ordem": "ASC", "ordenarPor": "nome"}
    # A API prioriza idLegislatura e devolve todo o histórico quando este
    # filtro é combinado com datas. Exercício diário deve usar só as datas.
    if legislatura and em_exercicio is None:
        params["idLegislatura"] = legislatura
    if em_exercicio:
        params["dataInicio"] = params["dataFim"] = em_exercicio.isoformat()

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(
                f"{settings.CAMARA_API_BASE_URL}/deputados", params=params
            )
            response.raise_for_status()
            data = response.json()
            all_deputados.extend(parse_deputado(d) for d in data["dados"])

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_deputados


async def _sync_deputados():
    """Sincroniza exercício na data e preserva quem já passou pela legislatura.

    O rol da legislatura inclui licenciados e suplentes fora do exercício.
    Ausência no rol diário não permite inferir a data exata de afastamento.
    """
    from sqlalchemy import select, update

    from app.core.database import async_session
    from app.models.politico import Politico

    # A legislatura federal muda em 1º de fevereiro, a cada 4 anos.
    # 57ª: fev/2023 - jan/2027; 58ª: fev/2027 - jan/2031.
    ano_referencia = date.today().year - (date.today().month == 1)
    CURRENT_LEG = 57 + (ano_referencia - 2023) // 4
    HISTORICAL_LEGS = [CURRENT_LEG, CURRENT_LEG - 1, CURRENT_LEG - 2]
    inicio = date(2023 + (CURRENT_LEG - 57) * 4, 2, 1)
    fim = date(inicio.year + 4, 1, 31)

    current_deps = await fetch_deputados(CURRENT_LEG, em_exercicio=date.today())
    ids = [dep["id_externo_camara"] for dep in current_deps]
    # A Câmara tem 513 cadeiras. Falha fechada se a fonte estiver incompleta,
    # duplicada ou ignorar o filtro diário; nunca reclassificar o banco assim.
    if len(ids) != 513 or len(set(ids)) != 513:
        raise ValueError("Rol de deputados em exercício incompleto ou duplicado; nada foi alterado")
    logger.info("Fetched %d deputados from legislature %d", len(current_deps), CURRENT_LEG)
    for dep in current_deps:
        dep["data_inicio_mandato"] = inicio
        dep["data_fim_mandato"] = fim

    async with async_session() as db:
        # Upsert current deputies
        current_ids = set()
        for dep in current_deps:
            current_ids.add(dep["id_externo_camara"])
            result = await db.execute(
                select(Politico).where(
                    Politico.id_externo_camara == dep["id_externo_camara"]
                )
            )
            existing = result.scalar_one_or_none()
            if existing:
                for key, value in dep.items():
                    setattr(existing, key, value)
            else:
                db.add(Politico(**dep))
        # Retira o status de exercício de quem não consta mais no rol atual.
        # A data exata de afastamento não é dedutível dessa lista.
        if current_ids:
            await db.execute(
                update(Politico)
                .where(Politico.cargo_atual == "deputado")
                .where(Politico.id_externo_camara.is_not(None))
                .where(Politico.id_externo_camara.not_in(current_ids))
                .values(cargo_atual="ex-deputado")
            )
        await db.commit()

    logger.info("Synced %d current deputados", len(current_deps))

    # Sync historical legislatures (insert-only, don't overwrite current deputies)
    for leg in HISTORICAL_LEGS:
        try:
            hist_deps = await fetch_deputados(leg)
        except httpx.HTTPError as e:
            logger.warning("Failed to fetch legislature %d: %s", leg, e)
            continue

        # Deduplicate: API returns multiple entries per deputy (party changes)
        seen: dict[str, dict] = {}
        for dep in hist_deps:
            ext_id = dep["id_externo_camara"]
            if ext_id not in seen:
                seen[ext_id] = dep

        new_count = 0
        async with async_session() as db:
            for ext_id, dep in seen.items():
                if ext_id in current_ids:
                    continue  # Already synced as current deputy
                result = await db.execute(
                    select(Politico).where(
                        Politico.id_externo_camara == ext_id
                    )
                )
                if result.scalar_one_or_none():
                    continue  # Already in DB from a previous sync
                dep["cargo_atual"] = "ex-deputado"
                db.add(Politico(**dep))
                new_count += 1
            await db.commit()

        logger.info("Legislature %d: added %d historical deputados", leg, new_count)


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_deputados(self):
            """Sync all deputados from Camara API into database."""
            try:
                asyncio.run(_sync_deputados())
            except Exception as exc:
                logger.error("Failed to sync deputados: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
