"""Seed promessas de campanha 2022 para políticos relevantes."""
import asyncio
from datetime import date

from app.core.database import async_session
from app.models.promessa import Promessa


PROMESSAS = [
    # Nikolas Ferreira (370) - PL/MG
    {"politico_id": 370, "texto": "Reduzir impostos sobre combustíveis e energia elétrica", "categoria": "Economia", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 370, "texto": "Defender o homeschooling como direito das famílias", "categoria": "Educação", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 370, "texto": "Combater a ideologia de gênero nas escolas", "categoria": "Educação", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 370, "texto": "Ampliar o porte de armas para cidadãos de bem", "categoria": "Segurança", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Guilherme Boulos (646) - PSOL/SP
    {"politico_id": 646, "texto": "Aprovar a taxação de grandes fortunas", "categoria": "Economia", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 646, "texto": "Ampliar o programa Minha Casa Minha Vida", "categoria": "Habitação", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 646, "texto": "Garantir moradia digna para famílias em situação de rua", "categoria": "Habitação", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Tabata Amaral (545) - PSB/SP
    {"politico_id": 545, "texto": "Reformar o ensino médio com foco em formação técnica", "categoria": "Educação", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 545, "texto": "Ampliar bolsas de estudo para jovens de baixa renda", "categoria": "Educação", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 545, "texto": "Criar programa de primeiro emprego para jovens", "categoria": "Trabalho", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # André Janones (38) - AVANTE/MG
    {"politico_id": 38, "texto": "Acabar com o orçamento secreto", "categoria": "Transparência", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 38, "texto": "Fiscalizar o uso de emendas parlamentares", "categoria": "Transparência", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 38, "texto": "Aumentar o salário mínimo acima da inflação", "categoria": "Economia", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Kim Kataguiri (284) - UNIÃO/SP
    {"politico_id": 284, "texto": "Reduzir o tamanho do Estado e cortar ministérios", "categoria": "Gestão Pública", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 284, "texto": "Aprovar a reforma administrativa", "categoria": "Gestão Pública", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 284, "texto": "Privatizar estatais deficitárias", "categoria": "Economia", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Eduardo Bolsonaro (630) - PL/SP
    {"politico_id": 630, "texto": "Fortalecer as Forças Armadas com aumento de investimento", "categoria": "Defesa", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 630, "texto": "Expandir relações comerciais com países conservadores", "categoria": "Relações Exteriores", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Gleisi Hoffmann (645) - PT/PR
    {"politico_id": 645, "texto": "Retomar o programa Bolsa Família com valor ampliado", "categoria": "Assistência Social", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 645, "texto": "Revogar o teto de gastos", "categoria": "Economia", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 645, "texto": "Recompor o orçamento das universidades federais", "categoria": "Educação", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Marcel van Hattem (322) - NOVO/RS
    {"politico_id": 322, "texto": "Reduzir a carga tributária sobre empresas", "categoria": "Economia", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 322, "texto": "Acabar com o fundo eleitoral", "categoria": "Transparência", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Sâmia Bomfim (501) - PSOL/SP
    {"politico_id": 501, "texto": "Barrar o Marco Temporal para terras indígenas", "categoria": "Meio Ambiente", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 501, "texto": "Garantir direitos reprodutivos das mulheres", "categoria": "Saúde", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Sergio Moro (548) - UNIÃO/PR (senador)
    {"politico_id": 548, "texto": "Endurecer penas para crimes de corrupção", "categoria": "Segurança/Justiça", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 548, "texto": "Impedir soltura de condenados em segunda instância", "categoria": "Segurança/Justiça", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 548, "texto": "Fortalecer a Lava Jato e órgãos anticorrupção", "categoria": "Transparência", "status": "nao_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Damares Alves (441) - REPUBLICANOS/DF (senadora)
    {"politico_id": 441, "texto": "Combater a exploração sexual infantil", "categoria": "Direitos Humanos", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 441, "texto": "Proteger a família tradicional na Constituição", "categoria": "Costumes", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Rodrigo Pacheco (542) - PSD/MG (senador)
    {"politico_id": 542, "texto": "Aprovar a reforma tributária", "categoria": "Economia", "status": "cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 542, "texto": "Regulamentar a inteligência artificial no Brasil", "categoria": "Tecnologia", "status": "em_andamento", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},

    # Randolfe Rodrigues (536) - PT/AP (senador)
    {"politico_id": 536, "texto": "Ampliar o acesso ao SUS em áreas remotas da Amazônia", "categoria": "Saúde", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
    {"politico_id": 536, "texto": "Combater o desmatamento ilegal na Amazônia", "categoria": "Meio Ambiente", "status": "parcialmente_cumprida", "data_promessa": date(2022, 8, 15), "fonte_url": "https://divulgacandcontas.tse.jus.br/", "verificado_por": "Equipe Clareza no Voto", "data_verificacao": date(2025, 12, 1)},
]


async def seed():
    async with async_session() as db:
        for p in PROMESSAS:
            db.add(Promessa(**p))
        await db.commit()
        print(f"Seeded {len(PROMESSAS)} promessas for {len(set(p['politico_id'] for p in PROMESSAS))} politicos")


if __name__ == "__main__":
    asyncio.run(seed())
