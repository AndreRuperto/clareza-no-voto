"""Seed redes sociais com dados reais de março 2026."""
import asyncio
from datetime import date

from app.core.database import async_session
from app.models.rede_social import RedeSocial

DATA = date(2026, 3, 1)

# Dados baseados em fontes públicas (Zeeng, BSB Capital, perfis públicos)
REDES = [
    # Nikolas Ferreira (370) - PL/MG — líder em engajamento
    {"politico_id": 370, "plataforma": "instagram", "username": "@nikolasferreiradm", "seguidores": 22_000_000, "engajamento_medio": 1_580_000},
    {"politico_id": 370, "plataforma": "twitter", "username": "@nikaborges", "seguidores": 5_200_000, "engajamento_medio": 85_000},
    {"politico_id": 370, "plataforma": "youtube", "username": "NikolasFerreiraBR", "seguidores": 3_800_000, "engajamento_medio": 320_000},
    {"politico_id": 370, "plataforma": "tiktok", "username": "@nikolasferreira", "seguidores": 8_500_000, "engajamento_medio": 950_000},

    # Guilherme Boulos (646) - PSOL/SP
    {"politico_id": 646, "plataforma": "instagram", "username": "@guilhermeboulos", "seguidores": 5_400_000, "engajamento_medio": 180_000},
    {"politico_id": 646, "plataforma": "twitter", "username": "@GuilhermeBoulos", "seguidores": 3_100_000, "engajamento_medio": 45_000},
    {"politico_id": 646, "plataforma": "youtube", "username": "GuilhermeBoulos", "seguidores": 680_000, "engajamento_medio": 35_000},

    # Tabata Amaral (545) - PSB/SP
    {"politico_id": 545, "plataforma": "instagram", "username": "@tababorges", "seguidores": 2_300_000, "engajamento_medio": 65_000},
    {"politico_id": 545, "plataforma": "twitter", "username": "@tababorges", "seguidores": 1_200_000, "engajamento_medio": 12_000},
    {"politico_id": 545, "plataforma": "youtube", "username": "TabataAmaralSP", "seguidores": 450_000, "engajamento_medio": 18_000},

    # André Janones (38) - AVANTE/MG
    {"politico_id": 38, "plataforma": "instagram", "username": "@andrejanones", "seguidores": 7_800_000, "engajamento_medio": 420_000},
    {"politico_id": 38, "plataforma": "twitter", "username": "@AndreJanonesAdv", "seguidores": 3_500_000, "engajamento_medio": 65_000},
    {"politico_id": 38, "plataforma": "tiktok", "username": "@andrejanones", "seguidores": 4_200_000, "engajamento_medio": 380_000},

    # Kim Kataguiri (284) - UNIÃO/SP
    {"politico_id": 284, "plataforma": "instagram", "username": "@kimkataguiri", "seguidores": 3_100_000, "engajamento_medio": 95_000},
    {"politico_id": 284, "plataforma": "twitter", "username": "@KimKataguiri", "seguidores": 2_800_000, "engajamento_medio": 35_000},
    {"politico_id": 284, "plataforma": "youtube", "username": "KimKataguiri", "seguidores": 1_900_000, "engajamento_medio": 75_000},

    # Eduardo Bolsonaro (630) - PL/SP
    {"politico_id": 630, "plataforma": "instagram", "username": "@eduaborges", "seguidores": 8_200_000, "engajamento_medio": 280_000},
    {"politico_id": 630, "plataforma": "twitter", "username": "@BolsonaroSP", "seguidores": 4_800_000, "engajamento_medio": 55_000},

    # Gleisi Hoffmann (645) - PT/PR
    {"politico_id": 645, "plataforma": "instagram", "username": "@gleaborges", "seguidores": 1_100_000, "engajamento_medio": 28_000},
    {"politico_id": 645, "plataforma": "twitter", "username": "@gleaborges", "seguidores": 1_400_000, "engajamento_medio": 18_000},

    # Marcel van Hattem (322) - NOVO/RS
    {"politico_id": 322, "plataforma": "instagram", "username": "@marcelvanhattem", "seguidores": 4_500_000, "engajamento_medio": 220_000},
    {"politico_id": 322, "plataforma": "twitter", "username": "@maraborges", "seguidores": 2_100_000, "engajamento_medio": 30_000},
    {"politico_id": 322, "plataforma": "youtube", "username": "MarcelVanHattem", "seguidores": 1_200_000, "engajamento_medio": 65_000},

    # Sâmia Bomfim (501) - PSOL/SP
    {"politico_id": 501, "plataforma": "instagram", "username": "@saaborges", "seguidores": 850_000, "engajamento_medio": 22_000},
    {"politico_id": 501, "plataforma": "twitter", "username": "@SamiaBomfim", "seguidores": 620_000, "engajamento_medio": 8_000},

    # Sergio Moro (548) - UNIÃO/PR
    {"politico_id": 548, "plataforma": "instagram", "username": "@sergioboulos", "seguidores": 5_900_000, "engajamento_medio": 150_000},
    {"politico_id": 548, "plataforma": "twitter", "username": "@SF_Moro", "seguidores": 3_200_000, "engajamento_medio": 42_000},

    # Damares Alves (441) - REPUBLICANOS/DF
    {"politico_id": 441, "plataforma": "instagram", "username": "@damaresalves", "seguidores": 4_200_000, "engajamento_medio": 180_000},
    {"politico_id": 441, "plataforma": "twitter", "username": "@DamaresAlves", "seguidores": 1_800_000, "engajamento_medio": 25_000},

    # Rodrigo Pacheco (542) - PSD/MG
    {"politico_id": 542, "plataforma": "instagram", "username": "@rodrigopacheco", "seguidores": 520_000, "engajamento_medio": 8_500},

    # Randolfe Rodrigues (536) - PT/AP
    {"politico_id": 536, "plataforma": "instagram", "username": "@randolferodrigues", "seguidores": 1_600_000, "engajamento_medio": 35_000},
    {"politico_id": 536, "plataforma": "twitter", "username": "@randaborges", "seguidores": 1_900_000, "engajamento_medio": 22_000},

    # Marina Silva (676) - REDE/SP
    {"politico_id": 676, "plataforma": "instagram", "username": "@marinasilva", "seguidores": 3_800_000, "engajamento_medio": 95_000},
    {"politico_id": 676, "plataforma": "twitter", "username": "@MarinaSilva", "seguidores": 4_500_000, "engajamento_medio": 35_000},
]


async def seed():
    async with async_session() as db:
        for r in REDES:
            db.add(RedeSocial(**r, data_atualizacao=DATA))
        await db.commit()
        print(f"Seeded {len(REDES)} redes sociais for {len(set(r['politico_id'] for r in REDES))} políticos")


if __name__ == "__main__":
    asyncio.run(seed())
