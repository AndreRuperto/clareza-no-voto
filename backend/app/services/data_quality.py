"""Auditoria factual de cobertura, sem qualquer pontuação de políticos.

Os dados aqui são extraídos do banco no momento da consulta, sem contadores fixos.
'Completo' significa apenas que os campos de identificação listados estão preenchidos.
"""
from datetime import date

from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.emenda import EmendaParlamentar
from app.models.etica import ApontamentoEtico
from app.models.financiamento import FinanciamentoCampanha
from app.models.gasto import Gasto
from app.models.noticia import Noticia
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.processo import ProcessoJudicial
from app.models.promessa import Promessa
from app.models.rede_social import RedeSocial
from app.models.sync_execution import SyncExecution
from app.models.votacao import VotoPolitico

MUNICIPAIS = ("prefeito", "vereador")
ATIVOS = (
    "deputado", "senador", "vereador", "prefeito",
    "governador", "deputado_estadual", "deputado_distrital",
)
CONTEUDOS = {
    "votos": VotoPolitico,
    "gastos": Gasto,
    "presencas": Presenca,
    "financiamentos": FinanciamentoCampanha,
    "emendas": EmendaParlamentar,
    "processos": ProcessoJudicial,
    "etica": ApontamentoEtico,
    "noticias": Noticia,
    "promessas": Promessa,
    "redes_sociais": RedeSocial,
}


def _preenchido(column):
    return and_(column.is_not(None), func.length(func.trim(column)) > 0)


def _identificado():
    return or_(
        _preenchido(Politico.id_externo_tse),
        _preenchido(Politico.id_externo_camara),
        _preenchido(Politico.id_externo_senado),
    )


def _completo():
    """Campos mínimos de exibição, não avaliação de desempenho."""
    return and_(
        _preenchido(Politico.nome),
        _preenchido(Politico.partido),
        _preenchido(Politico.estado),
        _preenchido(Politico.foto_url),
        _identificado(),
        or_(~Politico.cargo_atual.in_(MUNICIPAIS), _preenchido(Politico.municipio)),
    )


def _uf_filter(query, uf: str | None):
    return query.where(Politico.estado == uf) if uf else query


async def calcular_cobertura(db: AsyncSession, uf: str | None = None) -> dict:
    filtro = [Politico.estado == uf] if uf else []
    total = int((await db.scalar(select(func.count(Politico.id)).where(*filtro))) or 0)
    completos = int((await db.scalar(
        select(func.count(Politico.id)).where(*filtro, _completo())
    )) or 0)

    por_cargo = await db.execute(
        select(
            Politico.cargo_atual,
            func.count(Politico.id).label("total"),
            func.count(Politico.id).filter(_completo()).label("completos"),
            func.count(Politico.id).filter(_preenchido(Politico.foto_url)).label("com_foto"),
            func.count(Politico.id).filter(_identificado()).label("com_id_oficial"),
        ).where(*filtro).group_by(Politico.cargo_atual).order_by(func.count(Politico.id).desc())
    )
    cargos = [
        {
            "cargo": cargo, "total": n, "completos": c,
            "pct_completos": round(100 * c / n, 1) if n else 0,
            "com_foto": f, "com_id_oficial": ids,
        }
        for cargo, n, c, f, ids in por_cargo.all()
    ]

    por_estado = await db.execute(
        select(Politico.estado, func.count(Politico.id))
        .where(*filtro)
        .group_by(Politico.estado)
        .order_by(func.count(Politico.id).desc())
    )
    estados = [{"uf": estado or "?", "total": n} for estado, n in por_estado.all()]

    # Os 5.570+ municípios não precisam trafegar em todas as requisições.
    municipios = []
    if uf:
        por_municipio = await db.execute(
            select(Politico.municipio, func.count(Politico.id))
            .where(*filtro, Politico.municipio.is_not(None))
            .group_by(Politico.municipio)
            .order_by(func.count(Politico.id).desc())
        )
        municipios = [{"municipio": nome, "total": n} for nome, n in por_municipio.all()]

    campos = {}
    for nome, condicao in {
        "nome": _preenchido(Politico.nome),
        "partido": _preenchido(Politico.partido),
        "estado": _preenchido(Politico.estado),
        "foto": _preenchido(Politico.foto_url),
        "municipio": _preenchido(Politico.municipio),
        "id_oficial": _identificado(),
        "inicio_mandato": Politico.data_inicio_mandato.is_not(None),
        "fim_mandato": Politico.data_fim_mandato.is_not(None),
    }.items():
        campos[nome] = int((await db.scalar(
            select(func.count(Politico.id)).where(*filtro, condicao)
        )) or 0)

    conteudos = {}
    for nome, model in CONTEUDOS.items():
        query = select(
            func.count(model.id),
            func.count(func.distinct(model.politico_id)),
        )
        if uf:
            query = query.join(Politico, Politico.id == model.politico_id).where(Politico.estado == uf)
        n, politicos = (await db.execute(query)).one()
        conteudos[nome] = {"registros": n, "politicos": politicos}

    # Homônimos podem compartilhar nome, cargo e município; nunca excluir automaticamente.
    nome_normalizado = func.lower(func.trim(Politico.nome))
    municipio_normalizado = func.coalesce(Politico.municipio, "")
    duplicados = await db.execute(
        select(
            nome_normalizado.label("nome"),
            Politico.cargo_atual,
            Politico.estado,
            municipio_normalizado.label("municipio"),
            func.count(Politico.id).label("ocorrencias"),
        )
        .where(*filtro)
        .group_by(nome_normalizado, Politico.cargo_atual, Politico.estado, municipio_normalizado)
        .having(func.count(Politico.id) > 1)
        .order_by(func.count(Politico.id).desc())
        .limit(50)
    )

    mandato_vencido = int((await db.scalar(
        select(func.count(Politico.id)).where(
            *filtro, Politico.cargo_atual.in_(ATIVOS),
            Politico.data_fim_mandato.is_not(None),
            Politico.data_fim_mandato < date.today(),
        )
    )) or 0)
    financeiro_suspeito = select(func.count(FinanciamentoCampanha.id)).where(
        FinanciamentoCampanha.total_receitas == 0,
        FinanciamentoCampanha.total_despesas == 0,
        FinanciamentoCampanha.bens_declarados > 0,
    )
    if uf:
        financeiro_suspeito = financeiro_suspeito.join(
            Politico, Politico.id == FinanciamentoCampanha.politico_id
        ).where(Politico.estado == uf)
    suspeitos = int((await db.scalar(financeiro_suspeito)) or 0)

    log_query = select(SyncExecution).order_by(SyncExecution.started_at.desc()).limit(150)
    log_rows = (await db.execute(log_query)).scalars().all()
    ultimas = {}
    for row in log_rows:
        if row.source not in ultimas:
            ultimas[row.source] = {
                "fonte": row.source, "origem": row.origin, "status": row.status,
                "registros": row.records, "inicio": row.started_at.isoformat(),
                "fim": row.finished_at.isoformat() if row.finished_at else None,
                "erro": row.error_message,
            }

    return {
        "total": total, "completos": completos,
        "pct_completos": round(100 * completos / total, 1) if total else 0,
        "criterio_completo": "nome, partido, UF, foto, ID oficial e município nos cargos municipais",
        "por_cargo": cargos, "por_estado": estados, "por_municipio": municipios,
        "campos_preenchidos": campos, "conteudos": conteudos,
        "problemas": {
            "sem_foto": total - campos["foto"],
            "sem_id_oficial": total - campos["id_oficial"],
            "mandato_vencido": mandato_vencido,
            "financeiro_zero_suspeito": suspeitos,
            "possiveis_duplicatas": [
                {
                    "nome": nome, "cargo": cargo, "uf": estado,
                    "municipio": municipio, "ocorrencias": n,
                }
                for nome, cargo, estado, municipio, n in duplicados.all()
            ],
        },
        "sincronizacoes": list(ultimas.values()),
    }


# Quanto tempo sem dado novo é aceitável. A Câmara lança despesas com semanas de atraso, e no
# recesso (fim de dezembro a 1º de fevereiro) não há votação.
FRESCOR_DIAS = {"gastos da Câmara": 45, "votações": 60, "presenças": 60}
# A coleta de emendas roda toda semana no PC (ADR 012): três semanas sem ela é a tarefa parada, não atraso
EMENDAS_SEM_COLETA_DIAS = 21


async def conferir_frescor(db: AsyncSession, hoje: date | None = None) -> list[str]:
    """Problemas de frescor: fontes cujo dado mais novo no banco ficou velho demais."""
    from app.models.sync_execution import SyncExecution
    from app.models.votacao import Votacao

    hoje = hoje or date.today()
    ultimos = {
        "gastos da Câmara": await db.scalar(select(func.max(Gasto.data)).where(Gasto.id_lancamento.isnot(None))),
        "votações": await db.scalar(select(func.max(Votacao.data))),
        "presenças": await db.scalar(select(func.max(Presenca.data))),
    }
    problemas = []
    for fonte, ultimo in ultimos.items():
        if ultimo is None:
            problemas.append(f"{fonte}: nenhum registro no banco")
        elif (hoje - ultimo).days > FRESCOR_DIAS[fonte]:
            problemas.append(f"{fonte}: o mais novo é de {ultimo.strftime('%d/%m/%Y')} "
                             f"({(hoje - ultimo).days} dias; o limite é {FRESCOR_DIAS[fonte]})")
    # Mandato vencido de cargo ativo: na virada de 2026 para 2027, governadores e deputados
    # estaduais (importados do TSE de 2022, mandato até 31/12/2026) vencem antes da posse de
    # 06/01/2027, e nenhum job diário os atualiza. A rotina precisa acusar, não vencer em silêncio.
    vencidos = (await db.execute(
        select(Politico.cargo_atual, func.count(Politico.id)).where(
            Politico.cargo_atual.in_(ATIVOS),
            Politico.data_fim_mandato.is_not(None),
            Politico.data_fim_mandato < hoje,
        ).group_by(Politico.cargo_atual).order_by(func.count(Politico.id).desc())
    )).all()
    for cargo, n in vencidos:
        problemas.append(f"mandato vencido: {n} ficha(s) de {cargo} com fim de mandato antes de "
                         f"{hoje.strftime('%d/%m/%Y')} (posse/importação pendente?)")
    # Só cobra depois da primeira coleta: antes dela, não há tarefa instalada para ter parado
    coleta = await db.scalar(select(func.max(SyncExecution.finished_at)).where(
        SyncExecution.source == "emendas", SyncExecution.origin == "pc", SyncExecution.status == "sucesso"))
    if coleta and (hoje - coleta.date()).days > EMENDAS_SEM_COLETA_DIAS:
        problemas.append(f"emendas: a última coleta do PC foi em {coleta.strftime('%d/%m/%Y')} "
                         f"({(hoje - coleta.date()).days} dias; o limite é {EMENDAS_SEM_COLETA_DIAS})")
    return problemas
