import asyncio
import logging
import xml.etree.ElementTree as ET
from datetime import date, datetime
from email.utils import parsedate_to_datetime

import re

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

GOOGLE_NEWS_RSS = "https://news.google.com/rss/search"

_HTML_TAG_RE = re.compile(r"<[^>]+>")


def _strip_html(text: str) -> str:
    return _HTML_TAG_RE.sub("", text).strip()


def _parse_rss_items(xml_text: str) -> list[dict]:
    """Parse RSS XML and return list of news items."""
    items = []
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        logger.warning("Failed to parse RSS XML: %s", e)
        return items

    for item in root.iter("item"):
        title_el = item.find("title")
        link_el = item.find("link")
        desc_el = item.find("description")
        source_el = item.find("source")
        pub_date_el = item.find("pubDate")

        if title_el is None or link_el is None:
            continue

        pub_date = None
        if pub_date_el is not None and pub_date_el.text:
            try:
                pub_date = parsedate_to_datetime(pub_date_el.text).date()
            except (ValueError, TypeError):
                pass

        items.append({
            "titulo": (title_el.text or "").strip(),
            "url": (link_el.text or "").strip(),
            "descricao": _strip_html(ET.tostring(desc_el, encoding="unicode", method="html")) if desc_el is not None else None,
            "fonte": source_el.text.strip() if source_el is not None and source_el.text else None,
            "data_publicacao": pub_date,
        })

    return items


async def _fetch_news_for_politician(
    client: httpx.AsyncClient, nome: str, cargo: str
) -> list[dict]:
    """Fetch Google News RSS for a single politician."""
    query = f"{nome} {cargo}"
    params = {
        "q": query,
        "hl": "pt-BR",
        "gl": "BR",
        "ceid": "BR:pt-419",
    }

    try:
        response = await client.get(GOOGLE_NEWS_RSS, params=params)
        response.raise_for_status()
        return _parse_rss_items(response.text)
    except httpx.HTTPError as e:
        logger.warning("Failed to fetch news for '%s': %s", nome, e)
        return []


async def _sync_noticias(
    offset: int = 0, limit: int = 50, cargos: tuple[str, ...] | None = None
) -> int:
    """Sync news from Google News RSS for all politicians.

    `cargos` restringe a paginação a esses cargos (ex.: deputados e senadores em exercício);
    sem ele, a página percorre todos os políticos por id.
    """
    from app.core.database import async_session
    from app.models.noticia import Noticia
    from app.models.politico import Politico

    logger.info("Starting noticias sync (offset=%d, limit=%d)", offset, limit)

    async with async_session() as db:
        # Fetch batch of politicians
        consulta = select(Politico.id, Politico.nome, Politico.cargo_atual)
        if cargos:
            consulta = consulta.where(Politico.cargo_atual.in_(cargos))
        result = await db.execute(
            consulta
            .order_by(Politico.id)
            .offset(offset)
            .limit(limit)
        )
        politicos = result.all()

        if not politicos:
            logger.info("No politicians found for offset=%d", offset)
            return 0

        # Load existing URLs to skip duplicates
        existing_result = await db.execute(select(Noticia.url))
        existing_urls = {row[0] for row in existing_result.all()}

        count = 0
        async with httpx.AsyncClient(timeout=30.0) as client:
            for politico_id, nome, cargo in politicos:
                items = await _fetch_news_for_politician(client, nome, cargo or "politico")

                for item in items:
                    url = item["url"]
                    if not url or url in existing_urls:
                        continue

                    noticia = Noticia(
                        politico_id=politico_id,
                        titulo=item["titulo"],
                        descricao=item["descricao"],
                        fonte=item["fonte"],
                        url=url,
                        data_publicacao=item["data_publicacao"],
                    )
                    db.add(noticia)
                    existing_urls.add(url)
                    count += 1

                # Small delay to avoid hammering Google
                await asyncio.sleep(0.5)

        await db.commit()

    logger.info("Noticias sync complete: %d new items (offset=%d)", count, offset)
    return count


try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(bind=True, max_retries=3)
        def sync_noticias(self):
            """Sync news from Google News RSS."""
            try:
                asyncio.run(_sync_noticias())
            except Exception as exc:
                logger.error("Failed to sync noticias: %s", exc)
                self.retry(countdown=60 * (self.request.retries + 1), exc=exc)

except ImportError:
    pass
