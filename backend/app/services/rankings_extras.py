"""Rankings das abas extras do painel: fidelidade partidária, emendas, processos e financiamento."""
import time
from sqlalchemy import and_, case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emenda import EmendaParlamentar
from app.models.financiamento import FinanciamentoCampanha
from app.models.orientacao import OrientacaoVotacao
from app.models.politico import Politico
from app.models.processo import ProcessoJudicial
from app.models.votacao import Votacao, VotoPolitico
from app.services.indicadores_mandato_service import MIN_VOTOS_ORIENTADOS, orientacao_do_partido

COLUNAS = (
    Politico.id, Politico.nome, Politico.partido, Politico.estado,
    Politico.cargo_atual, Politico.foto_url,
)


def _filtrar(stmt, casa, uf, partido, nome, cargo):
    if casa:
        stmt = stmt.where(Politico.cargo_atual == ("deputado" if casa == "camara" else "senador"))
    if cargo:
        stmt = stmt.where(Politico.cargo_atual == cargo)
    else:
        # Só quem está em exercício: ex-deputados de legislaturas passadas não entram
        stmt = stmt.where(Politico.cargo_atual.in_(("deputado", "senador", "ex-senador")))
    if uf:
        stmt = stmt.where(Politico.estado == uf)
    if partido:
        stmt = stmt.where(Politico.partido == partido)
    if nome:
        stmt = stmt.where(Politico.nome.ilike(f"%{nome}%"))
    return stmt


def _base(row) -> dict:
    return {
        "id": row.id, "nome": row.nome, "partido": row.partido, "estado": row.estado,
        "cargo_atual": row.cargo_atual, "foto_url": row.foto_url,
    }


# A consulta cruza ~500 mil votos com as orientações; os dados mudam uma vez por dia
_CACHE_FIDELIDADE: dict[tuple, tuple[float, list[dict]]] = {}
CACHE_SEGUNDOS = 600


async def ranking_fidelidade(db: AsyncSession, limit=1000, casa=None, uf=None, partido=None, nome=None, cargo=None):
    chave = (limit, casa, uf, partido, nome, cargo)
    guardado = _CACHE_FIDELIDADE.get(chave)
    if guardado and time.monotonic() - guardado[0] < CACHE_SEGUNDOS:
        return guardado[1]
    resultado = await _ranking_fidelidade(db, limit, casa, uf, partido, nome, cargo)
    if len(_CACHE_FIDELIDADE) > 200:
        _CACHE_FIDELIDADE.clear()
    _CACHE_FIDELIDADE[chave] = (time.monotonic(), resultado)
    return resultado


async def _ranking_fidelidade(db, limit, casa, uf, partido, nome, cargo):
    """% de votos Sim/Não iguais à orientação do partido ou da federação (só Câmara; mínimo de votos)."""
    voto = func.lower(VotoPolitico.voto)
    orientacao = func.lower(OrientacaoVotacao.orientacao)
    # distinct: um voto pode casar com a orientação do partido e da federação ao mesmo tempo
    iguais = func.count(func.distinct(case((voto == orientacao, VotoPolitico.id)))).label("iguais")
    comparaveis = func.count(func.distinct(VotoPolitico.id)).label("comparaveis")
    stmt = (
        select(*COLUNAS, iguais, comparaveis)
        .join(VotoPolitico, VotoPolitico.politico_id == Politico.id)
        .join(Votacao, Votacao.id == VotoPolitico.votacao_id)
        .join(OrientacaoVotacao, and_(OrientacaoVotacao.votacao_id == Votacao.id, orientacao_do_partido()))
        .where(Votacao.casa == "camara", Politico.cargo_atual == "deputado",
               voto.in_(("sim", "não")), orientacao.in_(("sim", "não")))
        .group_by(*COLUNAS)
        .having(comparaveis >= MIN_VOTOS_ORIENTADOS)
        .order_by((iguais * 1.0 / comparaveis).desc(), comparaveis.desc())
        .limit(limit)
    )
    stmt = _filtrar(stmt, casa, uf, partido, nome, cargo)
    return [
        {**_base(r), "votos_iguais": int(r.iguais or 0), "votos_comparaveis": int(r.comparaveis),
         "fidelidade": round((r.iguais or 0) / r.comparaveis * 100, 1)}
        for r in (await db.execute(stmt)).all()
    ]


async def ranking_emendas(db: AsyncSession, limit=1000, casa=None, uf=None, partido=None, nome=None, cargo=None):
    total = func.sum(
        func.coalesce(EmendaParlamentar.valor_custeio, 0) + func.coalesce(EmendaParlamentar.valor_investimento, 0)
    ).label("total")
    qtd = func.count(EmendaParlamentar.id).label("qtd")
    stmt = (
        select(*COLUNAS, total, qtd)
        .join(EmendaParlamentar, EmendaParlamentar.politico_id == Politico.id)
        .group_by(*COLUNAS)
        .order_by(total.desc())
        .limit(limit)
    )
    stmt = _filtrar(stmt, casa, uf, partido, nome, cargo)
    return [
        {**_base(r), "total_emendas": round(float(r.total or 0), 2), "qtd_emendas": int(r.qtd)}
        for r in (await db.execute(stmt)).all()
    ]


async def ranking_processos(db: AsyncSession, limit=1000, casa=None, uf=None, partido=None, nome=None, cargo=None):
    qtd = func.count(ProcessoJudicial.id).label("qtd")
    tribunais = func.count(func.distinct(ProcessoJudicial.tribunal)).label("tribunais")
    stmt = (
        select(*COLUNAS, qtd, tribunais)
        .join(ProcessoJudicial, ProcessoJudicial.politico_id == Politico.id)
        .group_by(*COLUNAS)
        .order_by(qtd.desc())
        .limit(limit)
    )
    stmt = _filtrar(stmt, casa, uf, partido, nome, cargo)
    return [
        {**_base(r), "total_processos": int(r.qtd), "tribunais": int(r.tribunais)}
        for r in (await db.execute(stmt)).all()
    ]


async def ranking_financiamento(db: AsyncSession, limit=1000, casa=None, uf=None, partido=None, nome=None, cargo=None):
    """Receita declarada na campanha mais recente de cada político (TSE)."""
    # Só campanhas com receita declarada: uma eleição recente ainda sem contas não esconde a anterior
    ultima = (
        select(FinanciamentoCampanha.politico_id, func.max(FinanciamentoCampanha.ano_eleicao).label("ano"))
        .where(FinanciamentoCampanha.total_receitas > 0)
        .group_by(FinanciamentoCampanha.politico_id)
        .subquery()
    )
    stmt = (
        select(
            *COLUNAS,
            FinanciamentoCampanha.ano_eleicao,
            FinanciamentoCampanha.total_receitas,
            FinanciamentoCampanha.total_despesas,
        )
        .join(FinanciamentoCampanha, FinanciamentoCampanha.politico_id == Politico.id)
        .join(ultima, and_(ultima.c.politico_id == FinanciamentoCampanha.politico_id,
                           ultima.c.ano == FinanciamentoCampanha.ano_eleicao))
        .where(FinanciamentoCampanha.total_receitas.isnot(None), FinanciamentoCampanha.total_receitas > 0)
        .order_by(FinanciamentoCampanha.total_receitas.desc())
        .limit(limit)
    )
    stmt = _filtrar(stmt, casa, uf, partido, nome, cargo)
    # O TSE (DivulgaCand) não detalha fundo eleitoral/partidário; por isso só receita e despesa
    return [
        {**_base(r), "ano_eleicao": r.ano_eleicao, "total_receitas": round(float(r.total_receitas), 2),
         "total_despesas": round(float(r.total_despesas), 2) if r.total_despesas is not None else None}
        for r in (await db.execute(stmt)).all()
    ]
