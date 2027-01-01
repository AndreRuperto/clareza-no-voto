import io
import zipfile

import pytest

from app.models.politico import Politico
from app.services.data_quality import calcular_cobertura
from app.workers.sync_eleitos_tse import _eleito
from app.workers.sync_financiamento import _match_nome, _parse_detail
from app.workers.sync_financiamento_vereadores_tse import _aggregate


@pytest.mark.asyncio
async def test_coverage_grouped_and_missing_fields(db_session):
    db_session.add_all([
        Politico(
            nome="Pessoa A", cargo_atual="deputado", partido="PT", estado="DF",
            foto_url="https://example.org/a.jpg", id_externo_camara="1001",
        ),
        Politico(
            nome="Pessoa B", cargo_atual="prefeito", partido="MDB", estado="DF",
            municipio="Brasilia", id_externo_tse="2024-12",
        ),
    ])
    await db_session.commit()
    result = await calcular_cobertura(db_session, uf="DF")
    assert result["total"] == 2
    assert result["completos"] == 1
    assert result["pct_completos"] == 50.0
    assert {x["cargo"]: x["total"] for x in result["por_cargo"]} == {
        "deputado": 1, "prefeito": 1,
    }
    assert result["por_municipio"] == [{"municipio": "Brasilia", "total": 1}]
    assert result["problemas"]["sem_foto"] == 1


@pytest.mark.asyncio
async def test_data_quality_requires_admin(async_client, make_user, auth_token):
    u = await make_user()
    response = await async_client.get(
        "/admin/dados/cobertura", headers=auth_token(u.id)
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_data_quality_admin(async_client, make_user, auth_token, make_politico):
    u = await make_user(email="admin2@example.org", is_admin=True)
    await make_politico(nome="Teste", id_externo_camara="123")
    response = await async_client.get(
        "/admin/dados/cobertura", headers=auth_token(u.id)
    )
    assert response.status_code == 200
    assert response.json()["total"] == 1


def _candidato(ano: int, cargo: str, status="ELEITO POR QP"):
    return {
        "CD_ELEICAO": "546" if ano == 2022 else "619",
        "CD_CARGO": cargo, "DS_SIT_TOT_TURNO": status,
        "SQ_CANDIDATO": f"{ano}123456", "NM_URNA_CANDIDATO": "PESSOA TESTE",
        "NM_CANDIDATO": "PESSOA COMPLETA", "SG_PARTIDO": "ABC",
        "SG_UF": "SP", "NM_UE": "CIDADE", "SG_UE": "12345",
    }


def test_import_elected_roles_and_mandates():
    prefeito = _eleito(_candidato(2024, "11"), 2024, None)
    assert prefeito["cargo_atual"] == "prefeito"
    assert prefeito["data_inicio_mandato"].year == 2025
    assert _eleito(_candidato(2024, "13", "NÃO ELEITO"), 2024, None) is None
    assert _eleito(_candidato(2022, "7"), 2022, None)["cargo_atual"] == "deputado_estadual"
    assert _eleito(_candidato(2022, "8"), 2022, None)["cargo_atual"] == "deputado_distrital"
    assert _eleito(_candidato(2022, "3"), 2022, None)["cargo_atual"] == "governador"


def test_import_does_not_assign_ordinary_mandates_to_supplementary_elections():
    row = _candidato(2024, "11")
    row["CD_ELEICAO"] = "6286"
    assert _eleito(row, 2024, None) is None
    row.pop("CD_ELEICAO")
    assert _eleito(row, 2024, None) is None


@pytest.mark.asyncio
async def test_elected_import_scope_preview_limit_and_rerun(db_session, monkeypatch, httpx_mock):
    import csv

    from sqlalchemy import func, select
    from sqlalchemy.ext.asyncio import async_sessionmaker

    from app.workers import sync_eleitos_tse as importer

    rows = [_candidato(2024, "11") for _ in range(3)]
    for i, row in enumerate(rows):
        row["SQ_CANDIDATO"] = str(i + 1)
    rows[0]["SG_UF"] = "RJ"
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as z:
        z.writestr("consulta_cand_2024_BRASIL.csv", stream.getvalue().encode("latin-1"))
    for _ in range(3):
        httpx_mock.add_response(content=payload.getvalue())
    monkeypatch.setattr(importer, "async_session", async_sessionmaker(db_session.bind, expire_on_commit=False))

    assert await importer._sync_eleitos_tse(2024, uf="SP", limit=1, dry_run=True) == 1
    assert await db_session.scalar(select(func.count(Politico.id))) == 0
    assert await importer._sync_eleitos_tse(2024, uf="SP", limit=1) == 1
    assert await db_session.scalar(select(func.count(Politico.id))) == 1
    p = (await db_session.execute(select(Politico))).scalar_one()
    assert (p.estado, p.id_externo_tse) == ("SP", "2")
    assert await importer._sync_eleitos_tse(2024, uf="SP", limit=1) == 1
    assert await db_session.scalar(select(func.count(Politico.id))) == 1


def test_finance_csv_does_not_double_count_brasil_and_uf():
    source = io.BytesIO()
    csv = "SQ_CANDIDATO;VR_RECEITA\n111;100,50\n111;12,50\n"
    with zipfile.ZipFile(source, "w") as z:
        z.writestr("receitas_candidatos_2024_BRASIL.csv", csv)
        z.writestr("receitas_candidatos_2024_SP.csv", csv)
    source.seek(0)
    with zipfile.ZipFile(source) as z:
        values = _aggregate(z, "receitas_candidatos_", ("VR_RECEITA",), {"111"})
    assert values == {"111": 113.0}


def test_finance_unknown_columns_are_not_zeros():
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as z:
        z.writestr("receitas_candidatos_2024_BRASIL.csv", "SQ_CANDIDATO;CAMPO\n123;15\n")
    data.seek(0)
    with zipfile.ZipFile(data) as z:
        assert _aggregate(z, "receitas_candidatos_", ("VR_RECEITA",), {"123"}) is None


def test_finance_match_is_unambiguous_and_limit_is_not_revenue():
    assert _match_nome("José", [{"nomeUrna": "José Silva"}]) is None
    assert _match_nome("José", [{"nomeUrna": "José"}, {"nomeUrna": "José"}]) is None
    parsed = _parse_detail({"gastoCampanha": 5000, "gastoCampanha1T": 1000}, 1, 2022, "senador")
    assert parsed["total_receitas"] is None
    assert parsed["total_despesas"] is None
    assert parsed["limite_gastos"] == 5000


async def test_frescor_acusa_fonte_parada_e_banco_vazio():
    from datetime import date

    from app.models.gasto import Gasto
    from app.models.politico import Politico
    from app.models.presenca import Presenca
    from app.models.votacao import Votacao
    from app.services.data_quality import conferir_frescor
    from tests.conftest import TestAsyncSession

    hoje = date(2026, 12, 6)
    async with TestAsyncSession() as db:
        assert len(await conferir_frescor(db, hoje)) == 3
        p = Politico(nome="X", cargo_atual="deputado")
        db.add(p)
        await db.flush()
        db.add_all([
            Gasto(politico_id=p.id, data=date(2026, 9, 1), valor=1.0, id_lancamento="a:0"),  # 96 dias
            Votacao(id_externo="v1", data=date(2026, 11, 20), casa="camara"),
            Presenca(politico_id=p.id, sessao_id="s1", data=date(2026, 11, 20), presente=True),
        ])
        await db.commit()
        problemas = await conferir_frescor(db, hoje)
    assert len(problemas) == 1 and problemas[0].startswith("gastos da Câmara: o mais novo é de 01/09/2026")


async def test_rotina_diaria_termina_conferindo_o_frescor():
    import inspect

    from app.services import sync_jobs

    fonte = inspect.getsource(sync_jobs.job_rotina_diaria)
    assert fonte.rstrip().splitlines()[-2].strip().startswith('await p("Conferir se os dados de hoje chegaram"')


async def test_frescor_acusa_mandato_vencido_de_cargo_ativo():
    """Governador importado do TSE de 2022 vence em 31/12/2026; a rotina diária tem de acusar."""
    from datetime import date

    from app.services.data_quality import conferir_frescor
    from tests.conftest import TestAsyncSession

    async with TestAsyncSession() as db:
        db.add(Politico(nome="Gov Teste", cargo_atual="governador", estado="SP",
                        data_inicio_mandato=date(2023, 1, 1), data_fim_mandato=date(2026, 12, 31)))
        await db.commit()
        problemas = await conferir_frescor(db, date(2027, 1, 6))
    assert any(p.startswith("mandato vencido: 1 ficha(s) de governador") for p in problemas)


def test_eleitos_tse_2026_com_codigos_reais_e_sem_presidente():
    """Virada estadual (decisões de 01/01/2027): 2026 entra com os códigos
    CD_ELEICAO lidos do consulta_cand_2026.zip real (6259/6260 estaduais) e
    presidente continua fora do sistema — cargo 1 não importa ficha."""
    from app.workers.sync_eleitos_tse import CARGOS, ELEICOES_ORDINARIAS

    assert ELEICOES_ORDINARIAS[2026] == {"6259", "6260"}
    assert set(CARGOS[2026].values()) == {"governador", "deputado_estadual", "deputado_distrital"}
    row = _candidato(2024, "3")
    row["CD_ELEICAO"] = "6259"
    eleito = _eleito(row, 2026, None)
    assert eleito["cargo_atual"] == "governador"
    assert eleito["data_inicio_mandato"].isoformat() == "2027-01-06"
    row["CD_CARGO"] = "1"  # presidente: fora de escopo nesta virada
    assert _eleito(row, 2026, None) is None
    row["CD_CARGO"] = "3"
    row["CD_ELEICAO"] = "6257"  # eleição federal não entra na virada estadual
    assert _eleito(row, 2026, None) is None
