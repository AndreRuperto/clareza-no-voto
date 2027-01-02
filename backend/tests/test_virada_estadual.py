"""Virada estadual de 2027 (decisões de 01/01/2027, docs/posses-2027.md).

Presidente fora do sistema; quem sai vira ex-* preservando a ficha;
importação de 2026 manual, só depois da posse de cada cargo, casando a
pessoa para reeleito não duplicar ficha.
"""
import csv
import io
import zipfile
from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.models.politico import Politico
from app.workers import sync_eleitos_tse as importer


def _linha(sq, cargo="3", nome="PESSOA TESTE", civil="PESSOA COMPLETA TESTE",
           uf="SP", cpf="12345678901", nascimento="01/01/1980", eleicao="6259"):
    return {
        "CD_ELEICAO": eleicao, "CD_CARGO": cargo, "DS_SIT_TOT_TURNO": "ELEITO",
        "SQ_CANDIDATO": sq, "NM_URNA_CANDIDATO": nome, "NM_CANDIDATO": civil,
        "SG_PARTIDO": "ABC", "SG_UF": uf, "NM_UE": "SAO PAULO", "SG_UE": "71072",
        "NR_CPF_CANDIDATO": cpf, "DT_NASCIMENTO": nascimento,
    }


def _mock_zip(monkeypatch, httpx_mock, db_session, rows, vezes=1):
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
    payload = io.BytesIO()
    with zipfile.ZipFile(payload, "w") as z:
        z.writestr("consulta_cand_2026_BRASIL.csv", stream.getvalue().encode("latin-1"))
    for _ in range(vezes):
        httpx_mock.add_response(content=payload.getvalue())
    monkeypatch.setattr(
        importer, "async_session",
        async_sessionmaker(db_session.bind, expire_on_commit=False),
    )


async def test_antes_da_posse_so_dry_run(db_session, monkeypatch, httpx_mock):
    _mock_zip(monkeypatch, httpx_mock, db_session, [_linha("9001")])  # recusa nem baixa
    with pytest.raises(ValueError, match="Posse ainda não aconteceu"):
        await importer._sync_eleitos_tse(
            2026, {"governador"}, uf="SP", hoje=date(2027, 1, 5))
    assert await importer._sync_eleitos_tse(
        2026, {"governador"}, uf="SP", dry_run=True, hoje=date(2027, 1, 5)) == 1
    assert await db_session.scalar(select(func.count(Politico.id))) == 0


async def test_deputado_estadual_so_em_fevereiro(db_session):
    with pytest.raises(ValueError, match="deputado_estadual em 01/02/2027"):
        await importer._sync_eleitos_tse(
            2026, {"deputado_estadual"}, uf="SP", hoje=date(2027, 1, 6))


async def test_reeleito_casa_por_cpf_e_nao_duplica(db_session, monkeypatch, httpx_mock):
    db_session.add(Politico(
        nome="Pessoa Teste", nome_social="Pessoa Completa Teste",
        cargo_atual="governador", partido="XYZ", estado="SP",
        cpf="12345678901", id_externo_tse="sq-2022",
        data_nascimento=date(1980, 1, 1),
        data_inicio_mandato=date(2023, 1, 1), data_fim_mandato=date(2026, 12, 31),
    ))
    await db_session.commit()
    _mock_zip(monkeypatch, httpx_mock, db_session, [_linha("sq-2026")], vezes=2)

    assert await importer._sync_eleitos_tse(
        2026, {"governador"}, uf="SP", hoje=date(2027, 1, 6)) == 1
    # Rerun idempotente: mesmo SQ novo casa com a mesma ficha.
    assert await importer._sync_eleitos_tse(
        2026, {"governador"}, uf="SP", hoje=date(2027, 1, 6)) == 1
    fichas = (await db_session.execute(select(Politico))).scalars().all()
    assert len(fichas) == 1
    p = fichas[0]
    assert p.id_externo_tse == "sq-2026"
    assert p.cargo_atual == "governador"
    assert p.data_inicio_mandato == date(2027, 1, 6)
    assert p.data_fim_mandato == date(2031, 1, 5)


async def test_reeleito_sem_cpf_casa_por_nome_nascimento_uf(db_session, monkeypatch, httpx_mock):
    db_session.add(Politico(
        nome="Pessoa Teste", nome_social="Pessoa Completa Teste",
        cargo_atual="deputado_estadual", estado="SP", id_externo_tse="sq-2022",
        data_nascimento=date(1980, 1, 1),
        data_inicio_mandato=date(2023, 2, 1), data_fim_mandato=date(2027, 1, 31),
    ))
    await db_session.commit()
    _mock_zip(monkeypatch, httpx_mock, db_session, [_linha("sq-2026", cargo="7")])

    assert await importer._sync_eleitos_tse(
        2026, {"deputado_estadual"}, uf="SP", hoje=date(2027, 2, 1)) == 1
    fichas = (await db_session.execute(select(Politico))).scalars().all()
    assert len(fichas) == 1
    assert fichas[0].cpf == "12345678901"  # CPF aprendido para a próxima virada
    assert fichas[0].data_inicio_mandato == date(2027, 2, 1)


async def test_virada_completa_aposenta_quem_sai(db_session, monkeypatch, httpx_mock):
    # 27 governadores eleitos (um por UF); o de SP é reeleito, o antigo de
    # RJ perdeu e vira ex-governador, sem ficha duplicada.
    ufs = "AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO".split()
    rows = [
        _linha(f"sq-{uf}", uf=uf, nome=f"GOV {uf}", civil=f"GOVERNADOR {uf} TESTE",
               cpf=f"{i:011d}", nascimento="02/02/1975")
        for i, uf in enumerate(ufs, start=1)
    ]
    db_session.add_all([
        Politico(nome="Gov SP", nome_social="Governador SP Teste", cargo_atual="governador",
                 estado="SP", cpf=f"{ufs.index('SP') + 1:011d}", id_externo_tse="velho-sp",
                 data_nascimento=date(1975, 2, 2),
                 data_inicio_mandato=date(2023, 1, 1), data_fim_mandato=date(2026, 12, 31)),
        Politico(nome="Gov Antigo RJ", nome_social="Antigo RJ Teste", cargo_atual="governador",
                 estado="RJ", id_externo_tse="velho-rj",
                 data_inicio_mandato=date(2023, 1, 1), data_fim_mandato=date(2026, 12, 31)),
    ])
    await db_session.commit()
    _mock_zip(monkeypatch, httpx_mock, db_session, rows)

    assert await importer._sync_eleitos_tse(
        2026, {"governador"}, hoje=date(2027, 1, 6)) == 27
    por_cargo = dict((await db_session.execute(
        select(Politico.cargo_atual, func.count(Politico.id)).group_by(Politico.cargo_atual)
    )).all())
    assert por_cargo == {"governador": 27, "ex-governador": 1}
    antigo = (await db_session.execute(
        select(Politico).where(Politico.estado == "RJ", Politico.cargo_atual == "ex-governador")
    )).scalar_one()
    assert antigo.nome == "Gov Antigo RJ"  # histórico preservado


async def test_virada_com_arquivo_truncado_nao_importa_nada(db_session, monkeypatch, httpx_mock):
    db_session.add(Politico(nome="Gov SP", cargo_atual="governador", estado="SP",
                            data_fim_mandato=date(2026, 12, 31)))
    await db_session.commit()
    _mock_zip(monkeypatch, httpx_mock, db_session, [_linha("sq-1")])  # só 1 de 27

    with pytest.raises(ValueError, match="abaixo do mínimo"):
        await importer._sync_eleitos_tse(2026, {"governador"}, hoje=date(2027, 1, 6))
    p = (await db_session.execute(select(Politico))).scalar_one()
    assert p.cargo_atual == "governador"  # ninguém aposentado por arquivo truncado


async def test_importacao_parcial_nao_aposenta_ninguem(db_session, monkeypatch, httpx_mock):
    db_session.add(Politico(nome="Gov RJ", cargo_atual="governador", estado="RJ",
                            data_fim_mandato=date(2026, 12, 31)))
    await db_session.commit()
    _mock_zip(monkeypatch, httpx_mock, db_session, [_linha("sq-sp")])

    assert await importer._sync_eleitos_tse(
        2026, {"governador"}, uf="SP", hoje=date(2027, 1, 6)) == 1
    rj = (await db_session.execute(
        select(Politico).where(Politico.estado == "RJ"))).scalar_one()
    assert rj.cargo_atual == "governador"
