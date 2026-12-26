"""Gastos da Câmara: o valor vem de valorDocumento - valorGlosa, não do sinal de valorLiquido.

A API da Câmara publica valorLiquido com o sinal trocado em boa parte das despesas
(nota de R$ 589 sem glosa sai como -589). Em 2026, 469 de 638 parlamentares
apareciam com total de gastos negativo por causa disso.
"""
from datetime import date

from sqlalchemy import select

import app.workers.sync_gastos as sg
from app.models.gasto import Gasto
from app.models.politico import Politico
from tests.conftest import TestAsyncSession


def _raw(doc, liquido, glosa=0.0, dia="2026-01-05", cnpj="33210337000182"):
    return {
        "dataDocumento": f"{dia}T00:00:00",
        "valorDocumento": doc,
        "valorLiquido": liquido,
        "valorGlosa": glosa,
        "tipoDespesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
        "nomeFornecedor": "POSTO TREVO",
        "cnpjCpfFornecedor": cnpj,
        "urlDocumento": "http://www.camara.leg.br/cota-parlamentar/nota-fiscal-eletronica?ideDocumentoFiscal=1",
    }


def test_valor_ignora_sinal_trocado_do_liquido():
    # Caso real da API: documento de 589, glosa 0, líquido -589
    assert sg.valor_gasto(_raw(589.0, -589.0)) == 589.0


def test_valor_desconta_glosa():
    assert sg.valor_gasto(_raw(1000.0, -800.0, glosa=200.0)) == 800.0


def test_valor_negativo_legitimo_continua_negativo():
    # Compensação de bilhete aéreo: o próprio documento é negativo
    assert sg.valor_gasto(_raw(-1200.0, -1200.0)) == -1200.0


def test_valor_sem_documento_usa_liquido():
    assert sg.valor_gasto({"valorLiquido": 150.0}) == 150.0


def test_parse_gasto_usa_valor_corrigido():
    assert sg.parse_gasto(_raw(589.0, -589.0), politico_id=7)["valor"] == 589.0


async def _cenario():
    """Um deputado com um gasto gravado com sinal trocado e um senador com gasto do CEAPS."""
    async with TestAsyncSession() as db:
        dep = Politico(nome="Deputado", cargo_atual="deputado", id_externo_camara="220544")
        ex = Politico(nome="Ex-deputado", cargo_atual="ex-deputado", id_externo_camara="111")
        sen = Politico(nome="Senador", cargo_atual="senador", id_externo_senado="9")
        db.add_all([dep, ex, sen])
        await db.flush()
        db.add_all([
            Gasto(politico_id=dep.id, data=date(2026, 1, 5), valor=-589.0, cnpj_fornecedor="33210337000182"),
            # Senado: nunca deve ser tocado pela correção da Câmara
            Gasto(politico_id=sen.id, data=date(2026, 1, 5), valor=-50.0, cnpj_fornecedor="1"),
        ])
        await db.commit()
        return dep.id, ex.id, sen.id


async def _gastos():
    async with TestAsyncSession() as db:
        return sorted((await db.execute(select(Gasto.politico_id, Gasto.data, Gasto.valor))).all())


async def test_sync_diaria_corrige_sinal_em_vez_de_duplicar(monkeypatch):
    dep, _, sen = await _cenario()

    async def fetch(id_externo, ano):
        return [_raw(589.0, -589.0), _raw(100.0, -100.0, dia="2026-02-01")] if id_externo == "220544" else []

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    monkeypatch.setattr(sg, "_hoje", lambda: date(2026, 6, 1))

    await sg._sync_gastos_batch(offset=0, limit=50)

    assert await _gastos() == [
        (dep, date(2026, 1, 5), 589.0),   # corrigido no lugar, sem cópia negativa
        (dep, date(2026, 2, 1), 100.0),   # novo, já com o sinal certo
        (sen, date(2026, 1, 5), -50.0),
    ]


async def test_job_de_correcao_acerta_anos_anteriores_e_ex_deputados(monkeypatch):
    dep, ex, sen = await _cenario()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=ex, data=date(2024, 3, 1), valor=-300.0, cnpj_fornecedor="2"))
        await db.commit()

    async def fetch(id_externo, ano):
        if id_externo == "111" and ano == 2024:
            return [_raw(300.0, -300.0, dia="2024-03-01", cnpj="2")]
        if id_externo == "220544" and ano == 2026:
            return [_raw(589.0, -589.0)]
        return []

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    corrigidos = 0
    for ano in (2024, 2026):
        corrigidos += await sg._corrigir_sinal_gastos_camara(ano, offset=0, limit=50)

    assert corrigidos == 2
    assert await _gastos() == [
        (dep, date(2026, 1, 5), 589.0),
        (ex, date(2024, 3, 1), 300.0),
        (sen, date(2026, 1, 5), -50.0),
    ]
    # Rodar de novo não muda nada
    assert await sg._corrigir_sinal_gastos_camara(2026, offset=0, limit=50) == 0


async def test_nota_do_ano_anterior_nao_duplica_nem_quebra(monkeypatch):
    """Despesa de 2023 com documento de dezembro de 2022 (caso que dava UniqueViolation)."""
    dep, _, sen = await _cenario()
    async with TestAsyncSession() as db:
        db.add_all([
            # já gravada com o sinal certo
            Gasto(politico_id=dep, data=date(2022, 12, 20), valor=300.0, cnpj_fornecedor="2"),
            # gravada com o sinal trocado
            Gasto(politico_id=dep, data=date(2022, 12, 21), valor=-100.0, cnpj_fornecedor="2"),
            # rodada anterior deixou as duas versões
            Gasto(politico_id=dep, data=date(2022, 12, 22), valor=-50.0, cnpj_fornecedor="2"),
            Gasto(politico_id=dep, data=date(2022, 12, 22), valor=50.0, cnpj_fornecedor="2"),
        ])
        await db.commit()

    async def fetch(id_externo, ano):
        if id_externo == "220544" and ano == 2023:
            return [
                _raw(300.0, 300.0, dia="2022-12-20", cnpj="2"),
                _raw(100.0, -100.0, dia="2022-12-21", cnpj="2"),
                _raw(50.0, -50.0, dia="2022-12-22", cnpj="2"),
            ]
        return []

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sg._corrigir_sinal_gastos_camara(2023, offset=0, limit=50) == 2
    assert await _gastos() == [
        (dep, date(2022, 12, 20), 300.0),
        (dep, date(2022, 12, 21), 100.0),
        (dep, date(2022, 12, 22), 50.0),
        (dep, date(2026, 1, 5), -589.0),
        (sen, date(2026, 1, 5), -50.0),
    ]


async def test_compensacao_legitima_no_mesmo_dia_fica(monkeypatch):
    """Bilhete emitido e compensado no mesmo dia: os dois lançamentos existem na Câmara."""
    dep, _, _ = await _cenario()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=dep, data=date(2026, 3, 1), valor=-1200.0, cnpj_fornecedor="3"))
        await db.commit()

    async def fetch(id_externo, ano):
        if id_externo == "220544":
            return [_raw(1200.0, 1200.0, dia="2026-03-01", cnpj="3"), _raw(-1200.0, -1200.0, dia="2026-03-01", cnpj="3")]
        return []

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    await sg._corrigir_sinal_gastos_camara(2026, offset=0, limit=50)
    valores = sorted(v for p, d, v in await _gastos() if d == date(2026, 3, 1))
    assert valores == [-1200.0, 1200.0]
