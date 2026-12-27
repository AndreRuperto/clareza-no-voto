"""Mede a comparação de fidelidade e alinhamento (indicadores-mandato) num Postgres local descartável.

Monta 513 deputados × 1.000 votações × 6 orientações (513 mil votos) e compara a versão antiga
(todos os votos trazidos para o Python) com a atual (contagem no SQL + cache).

    docker run -d --name bench -e POSTGRES_PASSWORD=postgres -p 55433:5432 postgres:16-alpine
    docker exec bench psql -U postgres -c "CREATE DATABASE bench"
    git show 5259748:backend/app/services/indicadores_mandato_service.py > /tmp/antigo/indicadores_antigo.py
    python scripts/medir_alinhamento.py /tmp/antigo

APAGA E RECRIA as tabelas do banco "bench": só roda em localhost.
"""
import asyncio
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, sys.argv[1])
import indicadores_antigo as antigo
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.models  # noqa
import app.services.indicadores_mandato_service as novo
from app.core.database import Base
from app.models.politico import Politico

URL = "postgresql+asyncpg://postgres:postgres@localhost:55433/bench"
assert "@localhost:" in URL, "só em banco local descartável"

async def main():
    eng = create_async_engine(URL)
    async with eng.begin() as c:
        await c.run_sync(Base.metadata.drop_all)
        await c.run_sync(Base.metadata.create_all)
        await c.execute(text("""INSERT INTO politicos (nome, cargo_atual, partido, estado)
            SELECT 'Dep '||g, 'deputado', (ARRAY['PT','PL','MDB','PSD'])[1+g%4], 'SP' FROM generate_series(1,513) g"""))
        await c.execute(text("""INSERT INTO votacoes (id_externo, data, casa)
            SELECT 'v'||g, date '2023-02-01' + (g % 900), 'camara' FROM generate_series(1,1000) g"""))
        await c.execute(text("""INSERT INTO orientacoes_votacao (votacao_id, sigla_bancada, orientacao)
            SELECT v.id, b.s, (ARRAY['sim','não','liberado'])[1+(v.id+length(b.s))%3]
            FROM votacoes v CROSS JOIN (VALUES ('PT'),('PL'),('MDB'),('PSD'),('GOVERNO'),('Fdr PT-PCdoB-PV')) b(s)"""))
        await c.execute(text("""INSERT INTO votos_politicos (politico_id, votacao_id, voto)
            SELECT p.id, v.id, (ARRAY['Sim','Não','Obstrução','Abstenção'])[1+(p.id*7+v.id)%4]
            FROM politicos p CROSS JOIN votacoes v"""))
        await c.execute(text("ANALYZE"))
    S = async_sessionmaker(eng)
    async with S() as db:
        pol = (await db.execute(text("select id from politicos limit 1"))).scalar()
        politico = await db.get(Politico, pol)
        periodo = novo.Periodo("mandato", date(2023, 2, 1), date(2026, 12, 31)) if hasattr(novo, "Periodo") else None
        for nome, mod, casa in (("antigo", antigo, "deputado"), ("novo", novo, "camara")):
            tempos = []
            for _ in range(3):
                t = time.perf_counter()
                r1 = await mod._alinhamento(db, politico, periodo, casa, governo=False)
                r2 = await mod._alinhamento(db, politico, periodo, casa, governo=True)
                tempos.append(time.perf_counter() - t)
            print(nome, " ".join(f"{t:.2f}s" for t in tempos), r1["detalhe"], r1.get("percentil"), r2["detalhe"])
    await eng.dispose()

asyncio.run(main())
