"""Bulk insert ethics records for politicians from curated research."""
import asyncio
from datetime import date

from sqlalchemy import select

from app.core.database import async_session
from app.models.etica import ApontamentoEtico
from app.models.politico import Politico

# (nome, tipo, descricao, fonte_url, data, status)
RECORDS = [
    # === Conselho de Ética 2025 ===
    (
        "André Janones",
        "quebra de decoro",
        "Seis representações no Conselho de Ética por quebra de decoro parlamentar. Usou camiseta com frase ofensiva no plenário. Uma representação arquivada por 13 a 4.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Eduardo Bolsonaro",
        "quebra de decoro",
        "Quatro representações no Conselho de Ética (3 do PT, 1 do PSOL) por suposta quebra de decoro relacionada a práticas em relações EUA-Brasil.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Gilvan da Federal",
        "quebra de decoro",
        "Três representações no Conselho de Ética. Suspenso por 3 meses em maio de 2025. Acusado de desrespeitar deputados e incitar violência contra o presidente Lula. Enfrenta petição de cassação de mandato.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 5, 6),
        "em_andamento",
    ),
    (
        "Célia Xakriabá",
        "quebra de decoro",
        "Processo no Conselho de Ética por suposta agressão física contra Kim Kataguiri com caneta durante sessão, ferindo o deputado Coronel Meira.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 7, 17),
        "em_andamento",
    ),
    (
        "Delegado Éder Mauro",
        "quebra de decoro",
        "Processo no Conselho de Ética por agressão física a cidadão durante reunião da Comissão de Direitos Humanos.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Guilherme Boulos",
        "quebra de decoro",
        "Processo no Conselho de Ética por ofensas a parlamentares do PL durante reunião do próprio Conselho.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "José Medeiros",
        "quebra de decoro",
        "Processo no Conselho de Ética por declarações ofensivas e discriminatórias contra o deputado Ivan Valente.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Sargento Fahur",
        "quebra de decoro",
        "Processo no Conselho de Ética por declarações ameaçadoras contra o deputado Pastor Henrique Vieira.",
        "https://www.camara.leg.br/noticias/1224787-conselho-de-etica-analisa-13-processos-contra-deputados/",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Marcel Van Hattem",
        "quebra de decoro",
        "Representação no Conselho de Ética por ocupação da Mesa da Câmara e sentar na cadeira do presidente. Pode receber suspensão de 30 dias.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2025, 1, 1),
        "em_andamento",
    ),
    (
        "Zé Trovão",
        "quebra de decoro",
        "Representação no Conselho de Ética por obstruir acesso à Câmara durante ocupação. Pode receber suspensão de 30 dias.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2025, 1, 1),
        "em_andamento",
    ),
    # === Réus no STF / investigações ===
    (
        "Arthur Lira",
        "processo criminal",
        "Réu por corrupção passiva no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Aécio Neves",
        "processo criminal",
        "Investigado por organização criminosa no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Gleisi Hoffmann",
        "processo criminal",
        "Ré por corrupção no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Carla Zambelli",
        "investigação",
        "Investigada no inquérito das fake news no STF. Processo no Conselho de Ética por quebra de decoro foi arquivado.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Bia Kicis",
        "investigação",
        "Investigada no inquérito das fake news no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Filipe Barros",
        "investigação",
        "Investigado no inquérito das fake news no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Carlos Jordy",
        "investigação",
        "Investigado no inquérito das fake news no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Caroline de Toni",
        "investigação",
        "Investigada no inquérito das fake news no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "General Girão",
        "investigação",
        "Investigado no inquérito das fake news no STF.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    (
        "Angela Amin",
        "processo criminal",
        "Ré por improbidade administrativa.",
        "https://www.congressoemfoco.com.br/noticia/11120/com-pl-e-pp-a-frente-um-em-cada-cinco-deputados-responde-na-justica-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    # === Senadores ===
    (
        "Renan Calheiros",
        "processo criminal",
        "Alvo de 9 inquéritos no STF. Investigado por crimes diversos.",
        "https://www.congressoemfoco.com.br/artigo/30429/pelo-menos-19-senadores-sao-alvos-de-investigacao-veja-a-lista",
        date(2023, 1, 1),
        "em_andamento",
    ),
    # === Cassados / condenados ===
    (
        "Glauber Braga",
        "quebra de decoro",
        "Duas ações desfavoráveis no Conselho de Ética por expulsar ativista da Câmara com chutes em abril de 2024. Perdeu mandato.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2024, 4, 1),
        "condenado",
    ),
    (
        "Chiquinho Brazão",
        "condenação criminal",
        "Perdeu mandato. Acusado de ser um dos mandantes do assassinato da vereadora Marielle Franco e do motorista Anderson Gomes em março de 2018.",
        "https://www.metropoles.com/brasil/conselho-de-etica-da-camara-tem-explosao-de-processos-em-2025",
        date(2024, 1, 1),
        "condenado",
    ),
]


async def main():
    async with async_session() as db:
        # Build name map
        result = await db.execute(select(Politico.id, Politico.nome))
        name_map = {}
        for row in result.all():
            name_map[row.nome.upper()] = row.id

        # Existing to skip duplicates
        existing = await db.execute(
            select(ApontamentoEtico.fonte_url, ApontamentoEtico.politico_id)
        )
        existing_set = {(r[0], r[1]) for r in existing.all()}

        count = 0
        skipped = 0
        not_found = []

        for nome, tipo, descricao, fonte_url, data_evt, status in RECORDS:
            pid = name_map.get(nome.upper())
            if not pid:
                for db_name, db_id in name_map.items():
                    if nome.upper() in db_name or db_name in nome.upper():
                        pid = db_id
                        break
            if not pid:
                not_found.append(nome)
                continue

            if (fonte_url, pid) in existing_set:
                skipped += 1
                continue

            db.add(
                ApontamentoEtico(
                    politico_id=pid,
                    tipo=tipo,
                    descricao=descricao,
                    fonte_url=fonte_url,
                    data=data_evt,
                    status=status,
                    verificado_por="curadoria_em_massa",
                    data_verificacao=date.today(),
                )
            )
            existing_set.add((fonte_url, pid))
            count += 1

        await db.commit()
        print(f"Inseridos: {count}")
        print(f"Duplicados ignorados: {skipped}")
        if not_found:
            print(f"Não encontrados no banco ({len(not_found)}): {not_found}")


asyncio.run(main())
