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


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(_sync_all_redes())
