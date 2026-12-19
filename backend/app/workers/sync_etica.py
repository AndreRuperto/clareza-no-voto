import asyncio
import logging
import re
from datetime import date

import httpx
from sqlalchemy import select

from app.core.config import settings

logger = logging.getLogger(__name__)

# Regex to extract deputy name from ementa
# Patterns: "em desfavor do(a) (Senhor(a)) Deputado(a) NOME"
# O nome pode começar com título abreviado ("Dr. Frederico"): o ponto do título não encerra o nome.
_DESFAVOR_RE = re.compile(
    r"em desfavor\s+d[oa]\s+(?:Senhor[a]?\s+)?Deputad[oa]\s+"
    r"((?:(?:Dra?|Profa?|Pr|Gen|Cel|Cap|Sgt|Ten)\.\s*)?.+?)(?:,|\.|$)",
    re.IGNORECASE,
)


def _normalize_name(name: str) -> str:
    """Normalize name for comparison: uppercase, strip, collapse spaces."""
    return re.sub(r"\s+", " ", name.strip().upper())


def _extract_deputy_name(ementa: str) -> str | None:
    """Extract the deputy name mentioned in the REP ementa."""
    match = _DESFAVOR_RE.search(ementa)
    if match:
        return _normalize_name(match.group(1))
    return None


def _extract_tipo(ementa: str, keywords: list[str]) -> str:
    """Determine the type of ethical issue from ementa and keywords."""
    ementa_lower = ementa.lower()
    if "condenação criminal" in ementa_lower or "condenação" in ementa_lower:
        return "condenação criminal"
    if "quebra de decoro" in ementa_lower or "decoro parlamentar" in ementa_lower:
        return "quebra de decoro"
    if "incompatib" in ementa_lower:
        return "conduta incompatível"
    for kw in keywords:
        kw_lower = kw.lower()
        if "decoro" in kw_lower:
            return "quebra de decoro"
        if "disciplin" in kw_lower:
            return "processo disciplinar"
    return "representação"


def _map_status(situacao: str | None) -> str:
    """Map proposicao status description to apontamento status."""
    if not situacao:
        return "em_andamento"
    s = situacao.lower()
    if "arquiv" in s:
        return "arquivado"
    if "devolvid" in s:
        return "arquivado"
    # "aprovad" não quer dizer condenação ("parecer aprovado" pode ser pelo arquivamento):
    # "condenado" só por decisão explícita, conferida à mão
    return "em_andamento"


async def fetch_reps(ano_inicio: int = 2020) -> list[dict]:
    """Fetch all REP (Representação) propositions from Camara API."""
    url = f"{settings.CAMARA_API_BASE_URL}/proposicoes"
    params = {
        "siglaTipo": "REP",
        "itens": 100,
        "pagina": 1,
        "ordem": "DESC",
        "ordenarPor": "ano",
    }
    all_reps: list[dict] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        while True:
            response = await client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            items = data.get("dados", [])

            # Filter by year (API doesn't support ano_inicio filter for REP)
            for item in items:
                if item.get("ano", 0) >= ano_inicio:
                    all_reps.append(item)

            links = {link["rel"]: link["href"] for link in data.get("links", [])}
            if "next" not in links:
                break
            params["pagina"] += 1

    return all_reps


async def fetch_rep_details(rep_id: int) -> dict:
    """Fetch details of a specific REP proposition (keywords, status, links)."""
    url = f"{settings.CAMARA_API_BASE_URL}/proposicoes/{rep_id}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(url)
        response.raise_for_status()
        data = response.json()
        return data.get("dados", {})


async def _sync_etica_camara() -> int:
    """Sync ethical issues from Camara REP propositions."""
    from app.core.database import async_session
    from app.models.etica import ApontamentoEtico
    from app.models.politico import Politico

    logger.info("Starting etica sync from Camara REP propositions")

    try:
        reps = await fetch_reps()
    except httpx.HTTPError as e:
        logger.error("Failed to fetch REPs: %s", e)
        return 0

    logger.info("Fetched %d REP propositions", len(reps))

    async with async_session() as db:
        # Build name -> politico_id map (include ex-deputados)
        result = await db.execute(
            select(Politico.id, Politico.nome).where(
                Politico.cargo_atual.in_(["deputado", "ex-deputado"])
            )
        )
        politico_map = {_normalize_name(row.nome): row.id for row in result.all()}

        # Load existing apontamentos to avoid duplicates (by fonte_url)
        existing_result = await db.execute(
            select(ApontamentoEtico.fonte_url).where(
                ApontamentoEtico.fonte_url.isnot(None)
            )
        )
        existing_urls = {row[0] for row in existing_result.all()}

        count = 0
        for rep in reps:
            ementa = rep.get("ementa", "")
            rep_id = rep.get("id")
            if not ementa or not rep_id:
                continue

            # Extract deputy name
            deputy_name = _extract_deputy_name(ementa)
            if not deputy_name:
                logger.debug("Could not extract deputy name from REP %d: %s", rep_id, ementa[:80])
                continue

            # Match to politico in database (try exact, then partial)
            politico_id = politico_map.get(deputy_name)
            if not politico_id:
                # Trecho do nome só vale com palavras inteiras e um único candidato: "SILVA" com vários
                # SILVA, ou "DR" dentro de "ANDRÉ", poria a representação na ficha de outra pessoa.
                candidatos = {
                    pid for db_name, pid in politico_map.items()
                    if f" {deputy_name} " in f" {db_name} " or f" {db_name} " in f" {deputy_name} "
                }
                if len(candidatos) > 1:
                    logger.warning("Deputy name '%s' matches %d politicos, skipping (REP %d)",
                                   deputy_name, len(candidatos), rep_id)
                    continue
                if candidatos:
                    politico_id = candidatos.pop()

            if not politico_id:
                logger.warning("Deputy not found in DB: '%s' (REP %d)", deputy_name, rep_id)
                continue

            # Fetch proposition details for keywords and status
            try:
                details = await fetch_rep_details(rep_id)
            except httpx.HTTPError:
                logger.warning("Failed to fetch details for REP %d", rep_id)
                details = {}

            keywords = [kw.strip() for kw in (details.get("keywords") or "").split(",") if kw.strip()]
            status_prop = details.get("statusProposicao", {})
            situacao = status_prop.get("descricaoSituacao", "")
            fonte_url = details.get("urlInteiroTeor") or f"https://www.camara.leg.br/propostas-legislativas/{rep_id}"

            # Skip if already synced
            if fonte_url in existing_urls:
                continue

            data_str = rep.get("dataApresentacao", "")
            data_apresentacao = None
            if data_str:
                try:
                    data_apresentacao = date.fromisoformat(data_str.split("T")[0])
                except ValueError:
                    pass

            apontamento = ApontamentoEtico(
                politico_id=politico_id,
                tipo=_extract_tipo(ementa, keywords),
                descricao=ementa,
                fonte_url=fonte_url,
                data=data_apresentacao,
                status=_map_status(situacao),
                verificado_por="sync_etica_camara",
                data_verificacao=date.today(),
            )
            db.add(apontamento)
            existing_urls.add(fonte_url)
            count += 1
            logger.info("Added etica for '%s': %s (REP %d)", deputy_name, apontamento.tipo, rep_id)

        await db.commit()

    logger.info("Etica sync complete: %d new apontamentos", count)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_etica_camara(self):
            """Sync ethical issues from Camara REP propositions."""
            try:
                asyncio.run(_sync_etica_camara())
            except Exception as exc:
                logger.error("Failed to sync etica: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
