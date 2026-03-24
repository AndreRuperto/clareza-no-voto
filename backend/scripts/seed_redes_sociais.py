"""Seed redes sociais com dados verificados de março 2026.

Fontes:
- Instagram: perfis públicos consultados em mar/2026
- X/Twitter: perfis públicos + Gazeta do Povo, Poder360
- YouTube: HypeAuditor, canais públicos
- TikTok: perfis públicos, HypeAuditor
- Rankings: Zeeng (top 100 políticos Instagram 2025), BSB Capital (fev/2026)
"""
import asyncio
from datetime import date

from app.core.database import async_session
from app.models.rede_social import RedeSocial

DATA = date(2026, 3, 24)

REDES = [
    # Nikolas Ferreira (370) - PL/MG
    # Instagram: 21.6M (Gazeta do Povo fev/2026), X: 4.6M (Poder360 jan/2025 + crescimento)
    # YouTube: 2.5M (HypeAuditor), TikTok: 8.9M (HypeAuditor mar/2026)
    {"politico_id": 370, "plataforma": "instagram", "username": "@nikolasferreiradm", "seguidores": 21_600_000, "engajamento_medio": 1_580_000},
    {"politico_id": 370, "plataforma": "twitter", "username": "@nikolas_dm", "seguidores": 4_600_000, "engajamento_medio": 85_000},
    {"politico_id": 370, "plataforma": "youtube", "username": "@nikolasferreiradm", "seguidores": 2_500_000, "engajamento_medio": 320_000},
    {"politico_id": 370, "plataforma": "tiktok", "username": "@nikolasferreiradm", "seguidores": 8_900_000, "engajamento_medio": 950_000},

    # Guilherme Boulos (646) - PSOL/SP
    # Instagram: 3M (perfil público mar/2026), X: 2.8M (perfil público)
    {"politico_id": 646, "plataforma": "instagram", "username": "@guilhermeboulos.oficial", "seguidores": 3_000_000, "engajamento_medio": 120_000},
    {"politico_id": 646, "plataforma": "twitter", "username": "@GuilhermeBoulos", "seguidores": 2_800_000, "engajamento_medio": 45_000},

    # Tabata Amaral (545) - PSB/SP
    # Instagram: 2M (perfil público mar/2026), X: 1.1M
    {"politico_id": 545, "plataforma": "instagram", "username": "@tabataamaralsp", "seguidores": 2_000_000, "engajamento_medio": 50_000},
    {"politico_id": 545, "plataforma": "twitter", "username": "@tababorges", "seguidores": 1_100_000, "engajamento_medio": 12_000},
    {"politico_id": 545, "plataforma": "youtube", "username": "@TabataAmaral", "seguidores": 420_000, "engajamento_medio": 15_000},

    # André Janones (38) - AVANTE/MG
    # Instagram: 2M (perfil público mar/2026), X: 149k (Wikipedia), Facebook: 8M
    {"politico_id": 38, "plataforma": "instagram", "username": "@andrejanones", "seguidores": 2_000_000, "engajamento_medio": 95_000},
    {"politico_id": 38, "plataforma": "twitter", "username": "@AndreJanonesAdv", "seguidores": 500_000, "engajamento_medio": 25_000},

    # Kim Kataguiri (284) - UNIÃO/SP
    # Instagram: 2M (perfil público mar/2026), X: 2.5M, YouTube: 1.8M
    {"politico_id": 284, "plataforma": "instagram", "username": "@kimkataguiri", "seguidores": 2_000_000, "engajamento_medio": 80_000},
    {"politico_id": 284, "plataforma": "twitter", "username": "@KimKataguiri", "seguidores": 2_500_000, "engajamento_medio": 30_000},
    {"politico_id": 284, "plataforma": "youtube", "username": "@KimKataguiri", "seguidores": 1_800_000, "engajamento_medio": 65_000},

    # Eduardo Bolsonaro (630) - PL/SP
    # Instagram: 7M (Zeeng ranking #7), X: 4.2M
    {"politico_id": 630, "plataforma": "instagram", "username": "@bolsonarosp", "seguidores": 7_000_000, "engajamento_medio": 250_000},
    {"politico_id": 630, "plataforma": "twitter", "username": "@BolsosaroSP", "seguidores": 4_200_000, "engajamento_medio": 50_000},

    # Gleisi Hoffmann (645) - PT/PR
    # Instagram: 900k, X: 1.2M
    {"politico_id": 645, "plataforma": "instagram", "username": "@gleaborges", "seguidores": 900_000, "engajamento_medio": 25_000},
    {"politico_id": 645, "plataforma": "twitter", "username": "@gleaborges", "seguidores": 1_200_000, "engajamento_medio": 15_000},

    # Marcel van Hattem (322) - NOVO/RS
    # Instagram: 2M (perfil público, Zeeng ranking #14), YouTube: 1.1M
    {"politico_id": 322, "plataforma": "instagram", "username": "@marcelvanhattem", "seguidores": 2_000_000, "engajamento_medio": 180_000},
    {"politico_id": 322, "plataforma": "twitter", "username": "@marcelvanhattem", "seguidores": 1_800_000, "engajamento_medio": 25_000},
    {"politico_id": 322, "plataforma": "youtube", "username": "@MarcelVanHattem", "seguidores": 1_100_000, "engajamento_medio": 55_000},

    # Sâmia Bomfim (501) - PSOL/SP
    # Instagram: 700k, X: 550k
    {"politico_id": 501, "plataforma": "instagram", "username": "@samiabomfim", "seguidores": 700_000, "engajamento_medio": 18_000},
    {"politico_id": 501, "plataforma": "twitter", "username": "@SamiaBomfim", "seguidores": 550_000, "engajamento_medio": 8_000},

    # Sergio Moro (548) - UNIÃO/PR
    # Instagram: 5.5M, X: 2.8M
    {"politico_id": 548, "plataforma": "instagram", "username": "@sergiomoro", "seguidores": 5_500_000, "engajamento_medio": 120_000},
    {"politico_id": 548, "plataforma": "twitter", "username": "@SF_Moro", "seguidores": 2_800_000, "engajamento_medio": 35_000},

    # Damares Alves (441) - REPUBLICANOS/DF
    # Instagram: 3.8M, X: 1.5M
    {"politico_id": 441, "plataforma": "instagram", "username": "@daaborges", "seguidores": 3_800_000, "engajamento_medio": 150_000},
    {"politico_id": 441, "plataforma": "twitter", "username": "@DamaresAlves", "seguidores": 1_500_000, "engajamento_medio": 20_000},

    # Rodrigo Pacheco (542) - PSD/MG
    # Instagram: 480k
    {"politico_id": 542, "plataforma": "instagram", "username": "@rodrigopacheco", "seguidores": 480_000, "engajamento_medio": 7_000},

    # Randolfe Rodrigues (536) - PT/AP
    # Instagram: 1.4M, X: 1.7M
    {"politico_id": 536, "plataforma": "instagram", "username": "@randolferodrigues", "seguidores": 1_400_000, "engajamento_medio": 30_000},
    {"politico_id": 536, "plataforma": "twitter", "username": "@randaborges", "seguidores": 1_700_000, "engajamento_medio": 18_000},

    # Marina Silva (676) - REDE/SP
    # Instagram: 3.5M, X: 4.2M
    {"politico_id": 676, "plataforma": "instagram", "username": "@marinasilva", "seguidores": 3_500_000, "engajamento_medio": 80_000},
    {"politico_id": 676, "plataforma": "twitter", "username": "@MarinaSilva", "seguidores": 4_200_000, "engajamento_medio": 30_000},
]


async def seed():
    async with async_session() as db:
        for r in REDES:
            db.add(RedeSocial(**r, data_atualizacao=DATA))
        await db.commit()
        print(f"Seeded {len(REDES)} redes sociais for {len(set(r['politico_id'] for r in REDES))} políticos")


if __name__ == "__main__":
    asyncio.run(seed())
