from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emenda import EmendaParlamentar
from app.models.etica import ApontamentoEtico
from app.models.financiamento import FinanciamentoCampanha
from app.models.gasto import Gasto
from app.models.indicador import IndicadorImpacto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.noticia import Noticia
from app.models.processo import ProcessoJudicial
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


async def get_indicadores(
    db: AsyncSession, politico_id: int | None = None, uf: str | None = None
) -> list[IndicadorImpacto]:
    from sqlalchemy import or_

    stmt = select(IndicadorImpacto)
    if politico_id:
        # Show indicators specific to this politician OR regional (no politico_id) for their UF
        conditions = [IndicadorImpacto.politico_id == politico_id]
        if uf:
            conditions.append(
                (IndicadorImpacto.politico_id.is_(None)) & (IndicadorImpacto.uf == uf)
            )
        stmt = stmt.where(or_(*conditions))
    elif uf:
        stmt = stmt.where(IndicadorImpacto.uf == uf)
    stmt = stmt.order_by(IndicadorImpacto.ano.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_financiamento(
    db: AsyncSession, politico_id: int, ano: int | None = None
) -> list[FinanciamentoCampanha]:
    stmt = select(FinanciamentoCampanha).where(
        FinanciamentoCampanha.politico_id == politico_id
    )
    if ano:
        stmt = stmt.where(FinanciamentoCampanha.ano_eleicao == ano)
    stmt = stmt.order_by(FinanciamentoCampanha.ano_eleicao.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_emendas(
    db: AsyncSession, politico_id: int, ano: int | None = None
) -> list[EmendaParlamentar]:
    stmt = select(EmendaParlamentar).where(
        EmendaParlamentar.politico_id == politico_id
    )
    if ano:
        stmt = stmt.where(EmendaParlamentar.ano == ano)
    stmt = stmt.order_by(EmendaParlamentar.ano.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_processos(
    db: AsyncSession, politico_id: int
) -> list[ProcessoJudicial]:
    stmt = (
        select(ProcessoJudicial)
        .where(ProcessoJudicial.politico_id == politico_id)
        .order_by(ProcessoJudicial.data_ultima_atualizacao.desc())
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())


async def get_noticias(
    db: AsyncSession, politico_id: int, page: int = 1, per_page: int = 20
) -> list[Noticia]:
    stmt = (
        select(Noticia)
        .where(Noticia.politico_id == politico_id)
        .order_by(Noticia.data_publicacao.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    result = await db.execute(stmt)
    return list(result.scalars().all())
