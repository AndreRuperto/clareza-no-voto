"""Scrape follower counts from public social media profiles.

Works without API keys for: TikTok, Instagram (abreviado), YouTube.
Twitter/X requires auth and is skipped.
"""
import asyncio
import logging
import re

import httpx
from sqlalchemy import select

from app.core.database import async_session
from app.models.rede_social import RedeSocial

logger = logging.getLogger(__name__)

BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
GOOGLEBOT_UA = "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)"


def _parse_abbreviated(text: str) -> int | None:
    """Parse abbreviated numbers like '22M', '1.5K', '1,97 mi', '2,500'."""
    text = text.strip().replace("\xa0", " ")

    # "22M" or "1.5M" (English abbreviation, case-insensitive)
    m = re.match(r"([\d,.]+)\s*[Mm]\b", text)
    if m:
        val = m.group(1).replace(",", ".")
        return int(float(val) * 1_000_000)

    # "1.5K" or "500K" (English abbreviation)
    m = re.match(r"([\d,.]+)\s*[Kk]\b", text)
    if m:
        val = m.group(1).replace(",", ".")
        return int(float(val) * 1_000)

    # "1,97 mi de inscritos" (Portuguese)
    m = re.match(r"([\d,.]+)\s*mi\b", text, re.IGNORECASE)
    if m:
        val = m.group(1).replace(".", "").replace(",", ".")
        return int(float(val) * 1_000_000)

    # "1,5 mil" (Portuguese)
    m = re.match(r"([\d,.]+)\s*mil\b", text, re.IGNORECASE)
    if m:
        val = m.group(1).replace(".", "").replace(",", ".")
        return int(float(val) * 1_000)

    # Plain number: "2,500" or "2.500" or "2500"
    m = re.match(r"([\d,.]+)", text)
    if m:
        raw = m.group(1)
        # Detect if comma is decimal (e.g., "1,5") or thousand sep (e.g., "2,500")
        if "," in raw and "." not in raw and len(raw.split(",")[-1]) <= 2:
            raw = raw.replace(",", ".")  # decimal comma
        else:
            raw = raw.replace(".", "").replace(",", "")
        try:
            return int(float(raw))
        except ValueError:
            return None

    return None


async def scrape_tiktok(client: httpx.AsyncClient, username: str) -> int | None:
    """Scrape TikTok follower count from public profile."""
    username = username.lstrip("@")
    try:
        r = await client.get(
            f"https://www.tiktok.com/@{username}",
            headers={"User-Agent": BROWSER_UA},
        )
        m = re.search(r'"followerCount":(\d+)', r.text)
        if m:
            return int(m.group(1))
    except Exception as e:
        logger.warning("TikTok scrape failed for %s: %s", username, e)
    return None


async def _ig_mobile_api(client: httpx.AsyncClient, username: str) -> int | None:
    """Get exact follower count from Instagram mobile API (rate limited)."""
    try:
        r = await client.get(
            f"https://i.instagram.com/api/v1/users/web_profile_info/?username={username}",
            headers={
                "User-Agent": "Instagram 275.0.0.27.98 Android",
                "X-IG-App-ID": "567067343352427",
            },
        )
        if r.status_code == 200:
            user = r.json().get("data", {}).get("user", {})
            count = user.get("edge_followed_by", {}).get("count")
            if count:
                return int(count)
    except Exception:
        pass
    return None


async def _ig_og_description(client: httpx.AsyncClient, username: str) -> int | None:
    """Get approximate follower count from og:description (Googlebot)."""
    try:
        r = await client.get(
            f"https://www.instagram.com/{username}/",
            headers={"User-Agent": GOOGLEBOT_UA, "Accept": "text/html"},
        )
        # og:description: "22M Followers, 2,340 Following..."
        m = re.search(r'og:description.*?content="(.*?)"', r.text)
        if not m:
            m = re.search(r'content="(.*?)".*?og:description', r.text)
        if m:
            fm = re.search(r'([\d,.]+\s*[MmKk]?)\s*[Ff]ollowers', m.group(1))
            if fm:
                return _parse_abbreviated(fm.group(1))
        # Fallback: anywhere in HTML
        m = re.search(r'([\d,.]+\s*[MmKk]?)\s*[Ff]ollowers', r.text)
        if m:
            return _parse_abbreviated(m.group(1))
    except Exception:
        pass
    return None


async def scrape_instagram(client: httpx.AsyncClient, username: str) -> int | None:
    """Get Instagram followers: exact via mobile API, fallback to og:description."""
    username = username.lstrip("@")
    # Try exact count first
    exact = await _ig_mobile_api(client, username)
    if exact:
        return exact
    # Fallback to approximate
    return await _ig_og_description(client, username)


async def scrape_youtube(client: httpx.AsyncClient, username: str) -> int | None:
    """Get YouTube subscriber count via Data API v3."""
    from app.core.config import settings

    api_key = getattr(settings, "YOUTUBE_API_KEY", None)
    if not api_key:
        return None

    username = username.lstrip("@")
    try:
        # Try by handle first
        r = await client.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "statistics", "forHandle": username, "key": api_key},
        )
        data = r.json()
        items = data.get("items", [])

        # If not found by handle, try as channel ID (starts with UC)
        if not items and username.startswith("UC"):
            r = await client.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "statistics", "id": username, "key": api_key},
            )
            items = r.json().get("items", [])

        if items:
            count = int(items[0]["statistics"].get("subscriberCount", 0))
            if count > 0:
                return count
    except Exception as e:
        logger.warning("YouTube API failed for %s: %s", username, e)
    return None


async def scrape_twitter(client: httpx.AsyncClient, username: str) -> int | None:
    """Get Twitter/X follower count via API v2 (requires Project-enrolled bearer token)."""
    from app.core.config import settings

    bearer = getattr(settings, "TWITTER_BEARER_TOKEN", None)
    if not bearer:
        return None

    username = username.lstrip("@")
    try:
        r = await client.get(
            f"https://api.x.com/2/users/by/username/{username}",
            params={"user.fields": "public_metrics"},
            headers={"Authorization": f"Bearer {bearer}"},
        )
        if r.status_code == 200:
            data = r.json().get("data", {})
            return data.get("public_metrics", {}).get("followers_count")
        if r.status_code == 403:
            logger.warning("Twitter API 403 — app not enrolled in a Project yet")
            return None
    except Exception as e:
        logger.warning("Twitter API failed for %s: %s", username, e)
    return None


SCRAPERS = {
    "tiktok": scrape_tiktok,
    "instagram": scrape_instagram,
    "youtube": scrape_youtube,
    # twitter: Free plan only allows posting, not reading. Basic plan ($200/mês)
    # required for user lookup. Keeping scraper code for future use.
    # "twitter": scrape_twitter,
}


async def _sync_all_redes():
    """Update follower counts for all redes_sociais records."""
    from datetime import date

    async with async_session() as db:
        result = await db.execute(select(RedeSocial))
        records = result.scalars().all()

        if not records:
            logger.info("No redes_sociais records to update")
            return

        updated = 0
        async with httpx.AsyncClient(
            follow_redirects=True,
            timeout=20.0,
        ) as client:
            for rec in records:
                scraper = SCRAPERS.get(rec.plataforma)
                if not scraper or not rec.username:
                    continue

                count = await scraper(client, rec.username)
                if count and count > 0:
                    rec.seguidores = count
                    rec.data_atualizacao = date.today()
                    updated += 1
                    logger.info(
                        "%s @%s: %s followers",
                        rec.plataforma,
                        rec.username,
                        f"{count:,}",
                    )

                # Rate limit: Instagram mobile API is strict
                delay = 8 if rec.plataforma == "instagram" else 2
                await asyncio.sleep(delay)

        await db.commit()
        logger.info("Updated %d/%d redes sociais", updated, len(records))


# ---------- perfis informados pela Câmara ----------

_DOMINIOS = {
    "instagram.com": "instagram",
    "twitter.com": "twitter",
    "x.com": "twitter",
    "youtube.com": "youtube",
    "tiktok.com": "tiktok",
    "facebook.com": "facebook",
    "fb.com": "facebook",
}
# Primeiros segmentos que não são o nome do perfil
_PREFIXOS = {"channel", "c", "user", "pg", "people", "profile.php", "#!"}


def perfil_de_url(url: str) -> tuple[str, str] | None:
    """Converte a URL de uma rede social em (plataforma, usuário). None se não reconhecer."""
    from urllib.parse import urlparse

    if not url:
        return None
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    parte = urlparse(url)
    host = (parte.hostname or "").lower().removeprefix("www.").removeprefix("m.").removeprefix("mobile.")
    plataforma = _DOMINIOS.get(host)
    if not plataforma:
        return None
    segmentos = [s for s in parte.path.split("/") if s]
    if plataforma == "youtube" and segmentos and segmentos[0] in ("channel", "c", "user"):
        segmentos = segmentos[1:]
    elif segmentos and segmentos[0] in _PREFIXOS:
        segmentos = segmentos[1:]
    if not segmentos:
        return None
    usuario = segmentos[0].lstrip("@").strip()
    return (plataforma, usuario) if usuario else None


async def _importar_redes_camara(offset: int = 0, limit: int = 50) -> int:
    """Grava os perfis que cada deputado informa à Câmara (campo redeSocial). Não duplica."""
    from app.core.config import settings
    from app.models.politico import Politico
    from app.workers.sync_votacoes import _get_dados

    async with async_session() as db:
        deputados = (await db.execute(
            select(Politico.id, Politico.id_externo_camara)
            .where(Politico.cargo_atual == "deputado", Politico.id_externo_camara.isnot(None))
            .order_by(Politico.id).offset(offset).limit(limit)
        )).all()
        if not deputados:
            return 0
        ids = [d[0] for d in deputados]
        existentes = {
            (pid, plat) for pid, plat in (await db.execute(
                select(RedeSocial.politico_id, RedeSocial.plataforma)
                .where(RedeSocial.politico_id.in_(ids))
            )).all()
        }

        sem = asyncio.Semaphore(6)
        async with httpx.AsyncClient(timeout=30.0, headers={"Accept": "application/json"}) as client:
            async def detalhe(id_camara):
                async with sem:
                    return await _get_dados(client, f"{settings.CAMARA_API_BASE_URL}/deputados/{id_camara}")

            respostas = await asyncio.gather(
                *(detalhe(idc) for _, idc in deputados), return_exceptions=True
            )

        novos = 0
        falhas = 0
        for (politico_id, _), dados in zip(deputados, respostas, strict=False):
            if isinstance(dados, BaseException) or not isinstance(dados, dict):
                falhas += 1
                continue
            for url in dados.get("redeSocial") or []:
                perfil = perfil_de_url(url)
                if not perfil or (politico_id, perfil[0]) in existentes:
                    continue
                db.add(RedeSocial(politico_id=politico_id, plataforma=perfil[0], username=perfil[1]))
                existentes.add((politico_id, perfil[0]))
                novos += 1
        await db.commit()

    if falhas == len(deputados):
        raise RuntimeError(f"A API da Câmara não respondeu para nenhum dos {falhas} deputados")
    logger.info("Redes da Câmara: %d perfis novos (%d falhas)", novos, falhas)
    return novos


async def _atualizar_seguidores(
    cargos: tuple[str, ...] = ("deputado", "senador"), offset: int = 0, limit: int = 100
) -> int:
    """Atualiza seguidores dos perfis de políticos com esses cargos, em lotes, gravando cada lote."""
    from datetime import date

    from app.models.politico import Politico

    async with async_session() as db:
        registros = (await db.execute(
            select(RedeSocial).join(Politico, Politico.id == RedeSocial.politico_id)
            .where(Politico.cargo_atual.in_(cargos), RedeSocial.plataforma.in_(tuple(SCRAPERS)))
            .order_by(RedeSocial.id).offset(offset).limit(limit)
        )).scalars().all()

        atualizados = 0
        async with httpx.AsyncClient(follow_redirects=True, timeout=20.0) as client:
            for rec in registros:
                if not rec.username:
                    continue
                try:
                    total = await SCRAPERS[rec.plataforma](client, rec.username)
                except httpx.HTTPError as e:
                    logger.warning("%s @%s: %s", rec.plataforma, rec.username, e)
                    total = None
                if total and total > 0:
                    rec.seguidores = total
                    rec.data_atualizacao = date.today()
                    atualizados += 1
                await asyncio.sleep(8 if rec.plataforma == "instagram" else 2)
        await db.commit()
    return atualizados


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(_sync_all_redes())
