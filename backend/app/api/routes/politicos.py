from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.emenda import EmendaParlamentarResponse
from app.schemas.etica import ApontamentoEticoResponse
from app.schemas.financiamento import FinanciamentoCampanhaResponse
from app.schemas.gasto import PaginaGastos
from app.schemas.indicador import IndicadorImpactoResponse
from app.schemas.noticia import NoticiaResponse
from app.schemas.politico import PoliticoDetail, PoliticoResponse
from app.schemas.presenca import PaginaPresenca
from app.schemas.processo import ProcessoJudicialResponse
from app.schemas.promessa import PromessaResponse
from app.schemas.votacao import PaginaVotacoes
from app.services.politico_detail_service import (
    get_emendas,
    get_etica,
    get_financiamento,
    get_gastos,
    get_indicadores,
    get_noticias,
    get_presenca,
    get_processos,
    get_promessas,
    get_votacoes,
    politico_existe,
)
from app.services.politico_service import (
    count_por_cargo,
    count_vereadores_by_state,
    get_politico,
    list_municipios,
    list_politicos,
    opcoes_filtro,
    search_politicos,
)


def _parametros_de_query(dependant) -> set[str]:
    """Nomes de query aceitos pela rota, incluindo os das dependências (sem depender de API interna do FastAPI)."""
    nomes = {p.alias for p in dependant.query_params}
    for sub in dependant.dependencies:
        nomes |= _parametros_de_query(sub)
    return nomes


def _so_parametros_conhecidos(request: Request) -> None:
    """422 para parâmetro que a rota não conhece (ex.: ?ano= numa rota sem ano), em vez de ignorar."""
    rota = request.scope.get("route")
    if rota is None:
        return
    conhecidos = _parametros_de_query(rota.dependant)
    sobrando = sorted(set(request.query_params) - conhecidos)
    if sobrando:
        raise HTTPException(
            status_code=422,
            detail=f"Parâmetro desconhecido: {', '.join(sobrando)}. Aceitos: {', '.join(sorted(conhecidos)) or 'nenhum'}.",
        )


# Toda rota deste router recusa parâmetro desconhecido (banca 08/12/2026, r135): antes só /politicos e a ficha.
router = APIRouter(tags=["politicos"], dependencies=[Depends(_so_parametros_conhecidos)])

# Valores que existem em cargo_atual (workers de Câmara, Senado e TSE) e as 27 UFs: outro valor dá 422.
Cargo = Literal[
    "deputado", "senador", "ex-deputado", "ex-senador", "vereador", "prefeito",
    "governador", "deputado_estadual", "deputado_distrital",
    "ex-governador", "ex-deputado-estadual", "ex-deputado-distrital",
]
UF = Literal[
    "AC", "AL", "AP", "AM", "BA", "CE", "DF", "ES", "GO", "MA", "MT", "MS", "MG", "PA",
    "PB", "PR", "PE", "PI", "RJ", "RN", "RS", "RO", "RR", "SC", "SP", "SE", "TO",
]


@router.get("/politicos", response_model=list[PoliticoResponse])
async def get_politicos(
    cargo: Cargo | None = None,
    partido: str | None = None,
    estado: UF | None = None,
    municipio: str | None = None,
    nome: str | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await list_politicos(db, cargo, partido, estado, nome, municipio, page, per_page)


# Antes de /politicos/{politico_id}, para "total" e "opcoes" não virarem um id
@router.get("/politicos/total")
async def get_politicos_total(
    cargo: Cargo | None = None,
    partido: str | None = None,
    estado: UF | None = None,
    municipio: str | None = None,
    nome: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    por_cargo = await count_por_cargo(db, cargo, partido, estado, nome, municipio)
    return {"total": sum(por_cargo.values()), "por_cargo": por_cargo}


@router.get("/politicos/opcoes")
async def get_politicos_opcoes(db: AsyncSession = Depends(get_db)):
    return await opcoes_filtro(db)


@router.get("/vereadores/count-by-state")
async def get_vereadores_count_by_state(
    db: AsyncSession = Depends(get_db),
):
    return await count_vereadores_by_state(db)


@router.get("/municipios")
async def get_municipios(
    uf: str = Query(..., min_length=2, max_length=2),
    db: AsyncSession = Depends(get_db),
):
    return await list_municipios(db, uf.upper())


@router.get("/politicos/{politico_id}", response_model=PoliticoDetail)
async def get_politico_detail(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    return politico


@router.get("/busca", response_model=list[PoliticoResponse])
async def busca_publica(
    q: str = Query(..., min_length=2), db: AsyncSession = Depends(get_db)
):
    return await search_politicos(db, q)


async def _politico_ou_404(politico_id: int, db: AsyncSession = Depends(get_db)) -> None:
    if not await politico_existe(db, politico_id):
        raise HTTPException(status_code=404, detail="Político não encontrado")


# Toda rota da ficha (/politicos/{id}/...) devolve 404 se o político não existe
# (o 422 de parâmetro desconhecido vem do próprio router).
FICHA = [Depends(_politico_ou_404)]


@router.get("/politicos/{politico_id}/votacoes", response_model=PaginaVotacoes, dependencies=FICHA)
async def get_politico_votacoes(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await get_votacoes(db, politico_id, page, per_page)


@router.get(
    "/politicos/{politico_id}/noticias", response_model=list[NoticiaResponse],
    dependencies=FICHA,
)
async def get_politico_noticias(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await get_noticias(db, politico_id, page, per_page)


@router.get("/politicos/{politico_id}/gastos", response_model=PaginaGastos, dependencies=FICHA)
async def get_politico_gastos(
    politico_id: int,
    categoria: str | None = None,
    ano: int | None = Query(None, ge=2000, le=2100, description="Ano de competência do gasto"),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    return await get_gastos(
        db, politico_id, categoria, data_inicio, data_fim, page, per_page, ano=ano
    )


@router.get("/politicos/{politico_id}/presenca", response_model=PaginaPresenca, dependencies=FICHA)
async def get_politico_presenca(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(500, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    return await get_presenca(db, politico_id, page, per_page)


@router.get(
    "/politicos/{politico_id}/promessas", response_model=list[PromessaResponse],
    dependencies=FICHA,
)
async def get_politico_promessas(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_promessas(db, politico_id)


@router.get(
    "/politicos/{politico_id}/etica",
    response_model=list[ApontamentoEticoResponse],
    dependencies=FICHA,
)
async def get_politico_etica(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_etica(db, politico_id)


@router.get(
    "/politicos/{politico_id}/indicadores",
    response_model=list[IndicadorImpactoResponse],
    dependencies=FICHA,
)
async def get_politico_indicadores(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    return await get_indicadores(db, politico_id=politico_id, uf=politico.estado)


@router.get("/politicos/{politico_id}/indicadores-mandato", dependencies=FICHA)
async def get_politico_indicadores_mandato(
    politico_id: int,
    periodo: str = Query("mandato", description="'mandato', 'legislatura:NN' ou 'ano:AAAA'"),
    db: AsyncSession = Depends(get_db),
):
    """Indicadores do mandato comparados com os colegas da mesma Casa. Sem nota composta."""
    from app.services.indicadores_mandato_service import (
        PeriodoInvalido,
        calcular_indicadores,
        casa_do_politico,
        resolver_periodo,
    )

    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    try:
        p = await resolver_periodo(db, periodo, politico)
    except PeriodoInvalido:
        raise HTTPException(
            status_code=422, detail="Periodo invalido. Use 'mandato', 'legislatura:NN' ou 'ano:AAAA'."
        ) from None
    return {
        "politico_id": politico.id,
        "casa": casa_do_politico(politico) or "camara",
        "periodo": {"chave": p.chave, "inicio": p.inicio.isoformat(), "fim": p.fim.isoformat(),
                    "legislatura": p.legislatura},
        "indicadores": await calcular_indicadores(db, politico, p),
    }


@router.get(
    "/politicos/{politico_id}/financiamento",
    response_model=list[FinanciamentoCampanhaResponse],
    dependencies=FICHA,
)
async def get_politico_financiamento(
    politico_id: int,
    ano: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await get_financiamento(db, politico_id, ano)


@router.get(
    "/politicos/{politico_id}/emendas",
    response_model=list[EmendaParlamentarResponse],
    dependencies=FICHA,
)
async def get_politico_emendas(
    politico_id: int,
    ano: int | None = None,
    db: AsyncSession = Depends(get_db),
):
    return await get_emendas(db, politico_id, ano)


@router.get(
    "/politicos/{politico_id}/processos",
    response_model=list[ProcessoJudicialResponse],
    dependencies=FICHA,
)
async def get_politico_processos(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_processos(db, politico_id)


@router.get("/politicos/{politico_id}/redes-sociais", dependencies=FICHA)
async def get_politico_redes_sociais(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    from sqlalchemy import select

    from app.models.rede_social import RedeSocial

    result = await db.execute(
        select(RedeSocial).where(RedeSocial.politico_id == politico_id)
    )
    rows = result.scalars().all()
    return [
        {
            "id": r.id,
            "plataforma": r.plataforma,
            "username": r.username,
            "seguidores": r.seguidores,
            "engajamento_medio": r.engajamento_medio,
            "data_atualizacao": str(r.data_atualizacao) if r.data_atualizacao else None,
        }
        for r in rows
    ]
