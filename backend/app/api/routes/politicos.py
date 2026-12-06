from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.emenda import EmendaParlamentarResponse
from app.schemas.etica import ApontamentoEticoResponse
from app.schemas.noticia import NoticiaResponse
from app.schemas.financiamento import FinanciamentoCampanhaResponse
from app.schemas.gasto import PaginaGastos
from app.schemas.indicador import IndicadorImpactoResponse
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
    count_politicos,
    count_vereadores_by_state,
    get_politico,
    list_municipios,
    list_politicos,
    opcoes_filtro,
    search_politicos,
)

router = APIRouter(tags=["politicos"])


@router.get("/politicos", response_model=list[PoliticoResponse])
async def get_politicos(
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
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
    cargo: str | None = None,
    partido: str | None = None,
    estado: str | None = None,
    municipio: str | None = None,
    nome: str | None = None,
    db: AsyncSession = Depends(get_db),
):
    return {"total": await count_politicos(db, cargo, partido, estado, nome, municipio)}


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


async def _exigir_politico(db: AsyncSession, politico_id: int) -> None:
    if not await politico_existe(db, politico_id):
        raise HTTPException(status_code=404, detail="Político não encontrado")


@router.get("/politicos/{politico_id}/votacoes", response_model=PaginaVotacoes)
async def get_politico_votacoes(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    await _exigir_politico(db, politico_id)
    return await get_votacoes(db, politico_id, page, per_page)


@router.get(
    "/politicos/{politico_id}/noticias", response_model=list[NoticiaResponse]
)
async def get_politico_noticias(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    return await get_noticias(db, politico_id, page, per_page)


@router.get("/politicos/{politico_id}/gastos", response_model=PaginaGastos)
async def get_politico_gastos(
    politico_id: int,
    categoria: str | None = None,
    data_inicio: date | None = None,
    data_fim: date | None = None,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
):
    await _exigir_politico(db, politico_id)
    return await get_gastos(
        db, politico_id, categoria, data_inicio, data_fim, page, per_page
    )


@router.get("/politicos/{politico_id}/presenca", response_model=PaginaPresenca)
async def get_politico_presenca(
    politico_id: int,
    page: int = Query(1, ge=1),
    per_page: int = Query(500, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
):
    await _exigir_politico(db, politico_id)
    return await get_presenca(db, politico_id, page, per_page)


@router.get(
    "/politicos/{politico_id}/promessas", response_model=list[PromessaResponse]
)
async def get_politico_promessas(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_promessas(db, politico_id)


@router.get(
    "/politicos/{politico_id}/etica",
    response_model=list[ApontamentoEticoResponse],
)
async def get_politico_etica(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_etica(db, politico_id)


@router.get(
    "/politicos/{politico_id}/indicadores",
    response_model=list[IndicadorImpactoResponse],
)
async def get_politico_indicadores(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    return await get_indicadores(db, politico_id=politico_id, uf=politico.estado)


@router.get("/politicos/{politico_id}/indicadores-mandato")
async def get_politico_indicadores_mandato(
    politico_id: int,
    periodo: str = Query("mandato", description="'mandato' ou 'ano:AAAA'"),
    db: AsyncSession = Depends(get_db),
):
    """Indicadores do mandato comparados com os colegas da mesma Casa. Sem nota composta."""
    from app.services.indicadores_mandato_service import (
        PeriodoInvalido,
        calcular_indicadores,
        parse_periodo,
    )

    politico = await get_politico(db, politico_id)
    if not politico:
        raise HTTPException(status_code=404, detail="Político não encontrado")
    try:
        p = parse_periodo(periodo, politico)
    except PeriodoInvalido:
        raise HTTPException(status_code=422, detail="Periodo invalido. Use 'mandato' ou 'ano:AAAA'.")
    return {
        "politico_id": politico.id,
        "casa": "senado" if politico.cargo_atual == "senador" else "camara",
        "periodo": {"chave": p.chave, "inicio": p.inicio.isoformat(), "fim": p.fim.isoformat()},
        "indicadores": await calcular_indicadores(db, politico, p),
    }


@router.get(
    "/politicos/{politico_id}/financiamento",
    response_model=list[FinanciamentoCampanhaResponse],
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
)
async def get_politico_processos(
    politico_id: int, db: AsyncSession = Depends(get_db)
):
    return await get_processos(db, politico_id)


@router.get("/politicos/{politico_id}/redes-sociais")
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
