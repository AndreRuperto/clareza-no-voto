from datetime import date

from sqlalchemy import func, select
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


def _mediana(valores: list[float]) -> float | None:
    if not valores:
        return None
    ordenados = sorted(valores)
    meio = len(ordenados) // 2
    if len(ordenados) % 2:
        return ordenados[meio]
    return (ordenados[meio - 1] + ordenados[meio]) / 2


def _pagina(itens: list, total: int, page: int, per_page: int, resumo: dict) -> dict:
    return {
        "itens": itens,
        "total": total,
        "page": page,
        "per_page": per_page,
        "resumo": resumo,
    }


async def politico_existe(db: AsyncSession, politico_id: int) -> bool:
    return (
        await db.scalar(select(Politico.id).where(Politico.id == politico_id))
    ) is not None


def _tipo_voto(voto: str | None) -> str:
    v = (voto or "").strip().lower()
    if v == "sim":
        return "sim"
    if v in ("nao", "não"):
        return "nao"
    if v in ("abstencao", "abstenção"):
        return "abstencao"
    return "outro"


async def get_votacoes(
    db: AsyncSession, politico_id: int, page: int = 1, per_page: int = 20
) -> dict:
    """Votos do parlamentar, uma página por vez; o resumo conta todos os votos."""
    contagem = await db.execute(
        select(VotoPolitico.voto, func.count())
        .where(VotoPolitico.politico_id == politico_id)
        .group_by(VotoPolitico.voto)
    )
    por_voto = {"sim": 0, "nao": 0, "abstencao": 0, "outro": 0}
    for voto, n in contagem.all():
        por_voto[_tipo_voto(voto)] += n
    total = sum(por_voto.values())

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
        .order_by(Votacao.data.desc(), Votacao.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    result = await db.execute(stmt)
    itens = [dict(row._mapping) for row in result.all()]
    return _pagina(itens, total, page, per_page, {"por_voto": por_voto})


async def get_gastos(
    db: AsyncSession,
    politico_id: int,
    categoria: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    page: int = 1,
    per_page: int = 50,
) -> dict:
    """Gastos paginados; o resumo (total, mediana, categorias) vale para todo o filtro."""
    filtros = [Gasto.politico_id == politico_id]
    if categoria:
        filtros.append(Gasto.categoria == categoria)
    if data_inicio:
        filtros.append(Gasto.data >= data_inicio)
    if data_fim:
        filtros.append(Gasto.data <= data_fim)

    linhas = (
        await db.execute(select(Gasto.valor, Gasto.data, Gasto.categoria).where(*filtros))
    ).all()
    valores = [float(v) for v, _, _ in linhas]
    meses = {d.strftime("%Y-%m") for _, d, _ in linhas if d}
    por_categoria: dict[str | None, float] = {}
    for v, _, cat in linhas:
        por_categoria[cat] = por_categoria.get(cat, 0.0) + float(v)
    resumo = {
        "quantidade": len(valores),
        "valor_total": round(sum(valores), 2),
        "mediana": round(m, 2) if (m := _mediana(valores)) is not None else None,
        "meses_com_gasto": len(meses),
        "por_categoria": [
            {"categoria": c, "valor": round(v, 2)}
            for c, v in sorted(por_categoria.items(), key=lambda kv: kv[1], reverse=True)
        ],
    }

    stmt = (
        select(Gasto)
        .where(*filtros)
        .order_by(Gasto.data.desc(), Gasto.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    itens = list((await db.execute(stmt)).scalars().all())
    return _pagina(itens, len(valores), page, per_page, resumo)


async def get_presenca(
    db: AsyncSession, politico_id: int, page: int = 1, per_page: int = 500
) -> dict:
    """Presenças paginadas; o resumo conta todas as sessões."""
    total = (
        await db.scalar(
            select(func.count()).where(Presenca.politico_id == politico_id)
        )
    ) or 0
    presentes = (
        await db.scalar(
            select(func.count()).where(
                Presenca.politico_id == politico_id, Presenca.presente.is_(True)
            )
        )
    ) or 0
    stmt = (
        select(Presenca)
        .where(Presenca.politico_id == politico_id)
        .order_by(Presenca.data.desc(), Presenca.id.desc())
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    itens = list((await db.execute(stmt)).scalars().all())
    return _pagina(
        itens, total, page, per_page, {"presentes": presentes, "faltas": total - presentes}
    )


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
