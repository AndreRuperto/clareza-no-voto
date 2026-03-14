from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.etica import ApontamentoEtico
from app.models.gasto import Gasto
from app.models.indicador import IndicadorImpacto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.promessa import Promessa
from app.models.votacao import VotoPolitico, Votacao


async def get_votacoes(db: AsyncSession, politico_id: int) -> list:
    stmt = (
        select(
            Votacao.id,
            Votacao.proposicao_id,
            Votacao.data,
            Votacao.descricao,
            Votacao.resumo_simples,
            Votacao.resultado,
            Votacao.casa,
            VotoPolitico.voto,
        )
        .join(VotoPolitico, VotoPolitico.votacao_id == Votacao.id)
        .where(VotoPolitico.politico_id == politico_id)
        .order_by(Votacao.data.desc())
    )
    result = await db.execute(stmt)
    return [dict(row._mapping) for row in result.all()]


async def get_gastos(
    db: AsyncSession,
    politico_id: int,
    categoria: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
) -> list[Gasto]:
    stmt = select(Gasto).where(Gasto.politico_id == politico_id)
    if categoria:
        stmt = stmt.where(Gasto.categoria == categoria)
    if data_inicio:
        stmt = stmt.where(Gasto.data >= data_inicio)
    if data_fim:
        stmt = stmt.where(Gasto.data <= data_fim)
    stmt = stmt.order_by(Gasto.data.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_presenca(db: AsyncSession, politico_id: int) -> list[Presenca]:
    stmt = (
        select(Presenca)
        .where(Presenca.politico_id == politico_id)
        .order_by(Presenca.data.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_promessas(db: AsyncSession, politico_id: int) -> list[Promessa]:
    stmt = select(Promessa).where(Promessa.politico_id == politico_id)
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_etica(db: AsyncSession, politico_id: int) -> list[ApontamentoEtico]:
    stmt = (
        select(ApontamentoEtico)
        .where(ApontamentoEtico.politico_id == politico_id)
        .order_by(ApontamentoEtico.data.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_indicadores(db: AsyncSession, uf: str | None = None) -> list[IndicadorImpacto]:
    stmt = select(IndicadorImpacto)
    if uf:
        stmt = stmt.where(IndicadorImpacto.uf == uf)
    stmt = stmt.order_by(IndicadorImpacto.ano.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())
