import csv
import io
import logging
import re
import zipfile
from urllib.parse import urlparse

import httpx
from sqlalchemy import select

logger = logging.getLogger(__name__)

REDES_URL = "https://cdn.tse.jus.br/estatistica/sead/odsele/consulta_cand/rede_social_candidato_2024.zip"

PLATFORM_PATTERNS = {
    "instagram": re.compile(r"instagram\.com", re.IGNORECASE),
    "twitter": re.compile(r"(twitter\.com|x\.com)", re.IGNORECASE),
    "youtube": re.compile(r"youtube\.com", re.IGNORECASE),
    "tiktok": re.compile(r"tiktok\.com", re.IGNORECASE),
    "facebook": re.compile(r"facebook\.com", re.IGNORECASE),
}


def _detect_platform(url: str) -> str | None:
    for platform, pattern in PLATFORM_PATTERNS.items():
        if pattern.search(url):
            return platform
    return None


def _extract_username(url: str) -> str | None:
    """Extract username from social media URL."""
    parsed = urlparse(url if "://" in url else f"https://{url}")
    path = parsed.path.strip("/")
    if not path:
        return None
    # Take first path segment, remove @ prefix
    segments = [s for s in path.split("/") if s]
    if not segments:
        return None
    username = segments[0].lstrip("@")
    # Skip generic paths
    if username.lower() in ("watch", "channel", "c", "user", "profile.php", "pages", "p", "reel", "reels", "video"):
        if len(segments) > 1:
            username = segments[1].lstrip("@")
        else:
            return None
    return username if username else None


async def _sync_redes_vereadores_tse() -> int:
    from app.core.database import async_session
    from app.models.politico import Politico
    from app.models.rede_social import RedeSocial

    logger.info("Downloading TSE redes sociais 2024 ZIP...")
    async with httpx.AsyncClient(follow_redirects=True, timeout=120) as client:
        response = await client.get(REDES_URL)
        response.raise_for_status()

    logger.info("Downloaded %d bytes, extracting...", len(response.content))
    z = zipfile.ZipFile(io.BytesIO(response.content))

    csv_files = [n for n in z.namelist() if n.endswith(".csv")]
    if not csv_files:
        logger.warning("No CSV files found in ZIP")
        return 0

    # Load mapping: id_externo_tse -> politico_id
    async with async_session() as db:
        result = await db.execute(
            select(Politico.id, Politico.id_externo_tse).where(
                Politico.id_externo_tse.isnot(None)
            )
        )
        tse_to_politico = {row[1]: row[0] for row in result.all()}

    logger.info("Politicos with TSE ID: %d", len(tse_to_politico))

    # Load existing redes for dedup (politico_id, plataforma)
    async with async_session() as db:
        result = await db.execute(
            select(RedeSocial.politico_id, RedeSocial.plataforma)
        )
        existing_redes = {(row[0], row[1]) for row in result.all()}

    logger.info("Existing redes_sociais: %d", len(existing_redes))
    count = 0

    for csv_name in csv_files:
        logger.info("Processing %s...", csv_name)
        with z.open(csv_name) as f:
            content = f.read().decode("latin-1")

        reader = csv.DictReader(io.StringIO(content), delimiter=";", quotechar='"')

        batch = []
        for row in reader:
            sq_candidato = row.get("SQ_CANDIDATO", "").strip()
            url = row.get("DS_URL", "").strip()
            if not sq_candidato or not url:
                continue

            politico_id = tse_to_politico.get(sq_candidato)
            if politico_id is None:
                continue

            plataforma = _detect_platform(url)
            if plataforma is None:
                continue

            if (politico_id, plataforma) in existing_redes:
                continue

            username = _extract_username(url)

            batch.append(RedeSocial(
                politico_id=politico_id,
                plataforma=plataforma,
                username=username,
            ))
            existing_redes.add((politico_id, plataforma))
            count += 1

            if len(batch) >= 500:
                async with async_session() as db:
                    db.add_all(batch)
                    await db.commit()
                batch = []
                logger.info("Inserted %d redes so far...", count)

        if batch:
            async with async_session() as db:
                db.add_all(batch)
                await db.commit()

    logger.info("TSE redes sociais sync complete: %d new records", count)
    return count
