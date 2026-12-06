"""Gastos da Câmara identificados pelo lançamento (ADR 005), não pela chave (data, valor, CNPJ).

Caso real: Carlos Gomes (id 75), 2024. A Câmara soma R$ 6,40 em 19 lançamentos; a chave antiga
juntava três passagens iguais de R$ 1.469,95 no mesmo dia, e o total aqui ficava em −R$ 2.826.
"""
from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

import app.workers.sync_gastos as sg
from app.models.gasto import Gasto
from app.models.politico import Politico
from tests.conftest import TestAsyncSession


def _lanc(cod, num, dia, doc, cnpj="02012862000160", parcela=0, mes=12, ano=2024,
          tipo="PASSAGEM AÉREA - SIGEPA"):
    return {
        "ano": ano, "mes": mes, "tipoDespesa": tipo, "codDocumento": cod, "codLote": 0,
        "parcela": parcela, "numDocumento": num, "codTipoDocumento": 0,
        "dataDocumento": f"{dia}T12:00:00" if dia else None,
        "valorDocumento": doc, "valorGlosa": 0.0, "valorLiquido": doc,
        "nomeFornecedor": "CIA AEREA", "cnpjCpfFornecedor": cnpj, "urlDocumento": None,
    }


# Recorte real do Carlos Gomes em dez/2024 (dados abertos da Câmara, deputado 178962)
DEZEMBRO = [
    _lanc(294729, "9572210413541", "2024-12-03", 1469.95),
    _lanc(294732, "9572210415442", "2024-12-03", 1469.95),
    _lanc(294957, "9572210488564", "2024-12-03", 1469.95),
    # bilhete e compensação com o mesmo codDocumento
    _lanc(295982, "BP8YMH", "2024-12-06", 1555.02, cnpj="09296295000160"),
    _lanc(295982, "BP8YMH", "2024-12-18", -1480.07, cnpj="09296295000160"),
    # telefonia sem data do documento e com código 0
    _lanc(0, "7854944", None, 0.10, cnpj="00000000000006", tipo="TELEFONIA"),
]
TOTAL_DEZEMBRO = round(3 * 1469.95 + 1555.02 - 1480.07 + 0.10, 2)


async def _deputado():
    async with TestAsyncSession() as db:
        dep = Politico(nome="Carlos Gomes", cargo_atual="deputado", id_externo_camara="178962")
        db.add(dep)
        await db.commit()
        return dep.id


async def _total(politico_id):
    async with TestAsyncSession() as db:
        n, soma = (await db.execute(
            select(func.count(Gasto.id), func.sum(Gasto.valor)).where(Gasto.politico_id == politico_id)
        )).one()
        return n, round(float(soma or 0), 2)


def _api(monkeypatch, lancamentos_por_ano):
    async def fetch(id_externo, ano):
        if id_externo != "178962":
            return list(lancamentos_por_ano.get(ano, []))[:1]
        return list(lancamentos_por_ano.get(ano, []))

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)


def test_id_do_lancamento_separa_iguais_e_e_estavel():
    lista = [DEZEMBRO[0], DEZEMBRO[0], DEZEMBRO[3], DEZEMBRO[4]]
    ids = sg.ids_lancamento(lista)
    assert len(set(ids)) == 4
    assert ids[0].endswith(":0") and ids[1].endswith(":1")
    assert ids == sg.ids_lancamento(lista)
    assert all(len(i) <= 48 for i in ids)


async def test_lancamentos_iguais_contam_separados(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})

    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    assert await _total(dep) == (6, TOTAL_DEZEMBRO)
    async with TestAsyncSession() as db:
        tel = (await db.execute(select(Gasto).where(Gasto.cod_documento == "0"))).scalar_one()
    assert tel.data == date(2024, 12, 1)  # sem data do documento: mês de competência
    assert tel.ano_competencia == 2024


async def test_reprocesso_nao_duplica_e_nao_zera(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    async with TestAsyncSession() as db:
        ids_antes = sorted((await db.execute(select(Gasto.id))).scalars().all())

    assert await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50) == 0
    async with TestAsyncSession() as db:
        ids_depois = sorted((await db.execute(select(Gasto.id))).scalars().all())
    assert ids_depois == ids_antes  # atualiza no lugar: nenhuma linha apagada e recriada
    assert await _total(dep) == (6, TOTAL_DEZEMBRO)


async def test_linha_antiga_e_adotada_sem_perder_marcacao(monkeypatch):
    """Banco antes da migração: uma das três passagens gravada pela chave antiga, marcada como atípica."""
    dep = await _deputado()
    async with TestAsyncSession() as db:
        antiga = Gasto(politico_id=dep, data=date(2024, 12, 3), valor=1469.95,
                       cnpj_fornecedor="02012862000160", flag_atipico=True)
        db.add(antiga)
        await db.commit()
        antiga_id = antiga.id
    _api(monkeypatch, {2024: DEZEMBRO})

    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    assert await _total(dep) == (6, TOTAL_DEZEMBRO)
    async with TestAsyncSession() as db:
        adotada = await db.get(Gasto, antiga_id)
    assert adotada.id_lancamento is not None and adotada.flag_atipico is True


def _ano_cheio(n=10):
    return [_lanc(1000 + i, f"N{i}", f"2024-{i % 12 + 1:02d}-{i // 12 + 1:02d}", 100.0 + i, mes=i % 12 + 1)
            for i in range(n)]


async def test_resposta_vazia_nao_apaga_o_ano(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    _api(monkeypatch, {2024: []})
    with pytest.raises(sg.QuedaSuspeita) as erro:
        await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert erro.value.casos == [("178962", 6, 6)]
    assert "REVISAR" in str(erro.value)
    assert await _total(dep) == (6, TOTAL_DEZEMBRO)  # a ficha continua inteira


async def test_queda_grande_nao_apaga_e_pede_revisao(monkeypatch):
    dep = await _deputado()
    ano = _ano_cheio(20)
    _api(monkeypatch, {2024: ano})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    # paginação cortada sem erro: só 14 dos 20 voltaram (30% de queda)
    _api(monkeypatch, {2024: ano[:14] + [_lanc(9999, "NOVO", "2024-11-25", 50.0, mes=11)]})
    with pytest.raises(sg.QuedaSuspeita) as erro:
        await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert erro.value.casos == [("178962", 6, 20)]
    n, _ = await _total(dep)
    assert n == 21  # nada apagado, e o lançamento novo entrou


async def test_queda_pequena_apaga_normalmente(monkeypatch):
    dep = await _deputado()
    ano = _ano_cheio(30)
    _api(monkeypatch, {2024: ano})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    _api(monkeypatch, {2024: ano[:25]})  # 5 de 30 retirados: 17%, abaixo do limite
    assert await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50) == 5
    assert (await _total(dep))[0] == 25


async def test_lancamento_que_a_camara_retirou_sai(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    _api(monkeypatch, {2024: DEZEMBRO[:-1]})
    assert await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50) == 1
    assert await _total(dep) == (5, round(TOTAL_DEZEMBRO - 0.10, 2))


async def test_outro_ano_e_senado_ficam_intactos(monkeypatch):
    dep = await _deputado()
    async with TestAsyncSession() as db:
        sen = Politico(nome="Senador", cargo_atual="senador", id_externo_senado="9")
        db.add(sen)
        await db.flush()
        db.add(Gasto(politico_id=sen.id, data=date(2024, 12, 3), valor=99.0))
        await db.commit()
        sen_id = sen.id
    _api(monkeypatch, {2023: [_lanc(1, "x", "2023-05-01", 10.0, mes=5, ano=2023)], 2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2023, offset=0, limit=50)
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    # Reprocessar 2024 não mexe no que é de 2023
    _api(monkeypatch, {2023: [], 2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert await _total(dep) == (7, round(TOTAL_DEZEMBRO + 10.0, 2))
    assert await _total(sen_id) == (1, 99.0)


async def test_banco_recusar_a_gravacao_faz_o_job_falhar(monkeypatch):
    dep = await _deputado()
    async with TestAsyncSession() as db:
        outro = Politico(nome="Outro", cargo_atual="deputado", id_externo_camara="2")
        db.add(outro)
        await db.commit()
        outro_id = outro.id
    _api(monkeypatch, {2024: DEZEMBRO})

    original = sg._gravar_gastos

    async def gravar(db, politico_id, ano, raws, suspeitas=None):
        if politico_id == dep:
            raise IntegrityError("INSERT", {}, Exception("violou"))
        return await original(db, politico_id, ano, raws, suspeitas)

    monkeypatch.setattr(sg, "_gravar_gastos", gravar)

    with pytest.raises(sg.GravacaoFalhou) as erro:
        await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert erro.value.ids == ["178962"]
    assert await _total(outro_id) == (1, 1469.95)  # os outros ficam gravados


async def test_valor_corrigido_pela_camara_atualiza_no_lugar(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)

    corrigido = [dict(DEZEMBRO[0], nomeFornecedor="CIA AEREA LTDA")] + DEZEMBRO[1:]
    _api(monkeypatch, {2024: corrigido})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    async with TestAsyncSession() as db:
        nomes = (await db.execute(select(Gasto.fornecedor).where(Gasto.politico_id == dep))).scalars().all()
    assert "CIA AEREA LTDA" in nomes
    assert await _total(dep) == (6, TOTAL_DEZEMBRO)


async def test_total_negativo_igual_ao_da_camara_nao_e_erro(monkeypatch):
    """Só a compensação, sem o bilhete: a Câmara também soma negativo (caso real de ex-deputados)."""
    dep = await _deputado()
    _api(monkeypatch, {2024: [DEZEMBRO[4]]})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert await _total(dep) == (1, -1480.07)


async def test_total_negativo_que_a_camara_nao_tem_pede_revisao():
    dep = await _deputado()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=dep, data=date(2024, 5, 1), valor=-50.0, ano_competencia=2024,
                     id_lancamento="x:0"))
        await db.commit()
        assert await sg.conferir_gastos(db, 2024, {dep: ("178962", 1)}) == [
            "178962: total do ano negativo (R$ -50.00)"]
        assert await sg.conferir_gastos(db, 2024, {dep: ("178962", 1, 100.0)}) == [
            "178962: total gravado R$ -50.00, a Câmara soma R$ 100.00"]


async def test_cod_documento_uuid_de_2025_grava(monkeypatch):
    """Desde 2025 o codDocumento vem como UUID (36 caracteres); a coluna tinha 30 e o lote inteiro caía."""
    dep = await _deputado()
    uuid = "EE4F9012-47CD-495E-B53C-9D13639F449C"
    _api(monkeypatch, {2025: [_lanc(uuid, "1272313408302", "2025-10-06", 933.1, mes=10, ano=2025)]})
    await sg._corrigir_sinal_gastos_camara(2025, offset=0, limit=50)
    async with TestAsyncSession() as db:
        assert (await db.scalar(select(Gasto.cod_documento).where(Gasto.politico_id == dep))) == uuid


async def test_qualquer_recusa_do_banco_fica_no_parlamentar(monkeypatch):
    from sqlalchemy.exc import DBAPIError

    dep = await _deputado()
    async with TestAsyncSession() as db:
        outro = Politico(nome="Outro", cargo_atual="deputado", id_externo_camara="2")
        db.add(outro)
        await db.commit()
        outro_id = outro.id
    _api(monkeypatch, {2024: DEZEMBRO})
    original = sg._gravar_gastos

    async def gravar(db, politico_id, ano, raws, suspeitas=None):
        if politico_id == dep:
            raise DBAPIError("UPDATE", {}, Exception("value too long for type character varying(30)"))
        return await original(db, politico_id, ano, raws, suspeitas)

    monkeypatch.setattr(sg, "_gravar_gastos", gravar)
    with pytest.raises(sg.GravacaoFalhou) as erro:
        await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    assert erro.value.ids == ["178962"]
    assert await _total(outro_id) == (1, 1469.95)


async def test_contagem_gravada_diferente_da_resposta_e_acusada():
    dep = await _deputado()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=dep, data=date(2024, 5, 1), valor=10.0, ano_competencia=2024,
                     id_lancamento="x:0"))
        await db.commit()
        problemas = await sg.conferir_gastos(db, 2024, {dep: ("178962", 3)})
    assert problemas == ["178962: 1 lançamentos gravados, a Câmara mandou 3"]


async def test_ano_que_bate_nao_acusa_nada(monkeypatch):
    dep = await _deputado()
    _api(monkeypatch, {2024: DEZEMBRO})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    async with TestAsyncSession() as db:
        assert await sg.conferir_gastos(db, 2024, {dep: ("178962", 6)}) == []


async def test_linha_antiga_com_cnpj_vazio_e_adotada(monkeypatch):
    """Caso real de 2026 (Julia Zanatta): a linha antiga tinha CNPJ vazio e a Câmara passou a mandar o CNPJ."""
    dep = await _deputado()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=dep, data=date(2024, 12, 3), valor=1469.95, cnpj_fornecedor="",
                     categoria="PASSAGEM AÉREA - SIGEPA", flag_atipico=True))
        await db.commit()
    _api(monkeypatch, {2024: [DEZEMBRO[0]]})
    await sg._corrigir_sinal_gastos_camara(2024, offset=0, limit=50)
    async with TestAsyncSession() as db:
        linhas = (await db.execute(select(Gasto).where(Gasto.politico_id == dep))).scalars().all()
    assert len(linhas) == 1  # adotada, não duplicada
    assert linhas[0].cnpj_fornecedor == "02012862000160" and linhas[0].id_lancamento
    assert linhas[0].flag_atipico is True


async def test_duplicatas_legadas_so_quando_ha_par_novo():
    dep = await _deputado()
    async with TestAsyncSession() as db:
        db.add_all([
            # par: antiga sem CNPJ + nova com id (sai a antiga)
            Gasto(politico_id=dep, data=date(2026, 1, 8), valor=660.26, cnpj_fornecedor=""),
            Gasto(politico_id=dep, data=date(2026, 1, 8), valor=660.26, cnpj_fornecedor="0201", id_lancamento="a:0"),
            # duas antigas iguais e só uma nova: sai uma só
            Gasto(politico_id=dep, data=date(2026, 2, 1), valor=50.0, cnpj_fornecedor=None),
            Gasto(politico_id=dep, data=date(2026, 2, 1), valor=50.0, cnpj_fornecedor=None),
            Gasto(politico_id=dep, data=date(2026, 2, 1), valor=50.0, cnpj_fornecedor="1", id_lancamento="b:0"),
            # antiga sem par: fica
            Gasto(politico_id=dep, data=date(2026, 3, 1), valor=99.0, cnpj_fornecedor=""),
            # antiga com CNPJ: fica (não é o caso do CNPJ vazio)
            Gasto(politico_id=dep, data=date(2026, 4, 1), valor=10.0, cnpj_fornecedor="9"),
            Gasto(politico_id=dep, data=date(2026, 4, 1), valor=10.0, cnpj_fornecedor="9", id_lancamento="c:0"),
        ])
        await db.commit()
        ids = await sg.duplicatas_legadas(db, date(2023, 1, 1))
        linhas = (await db.execute(select(Gasto).where(Gasto.id.in_(ids)))).scalars().all()
    assert sorted((g.data.month, g.valor) for g in linhas) == [(1, 660.26), (2, 50.0)]
    assert all(g.id_lancamento is None for g in linhas)


async def test_legadas_orfas_so_da_camara_e_sem_id():
    dep = await _deputado()
    async with TestAsyncSession() as db:
        sen = Politico(nome="Ex-deputado senador", cargo_atual="senador", id_externo_camara="5", id_externo_senado="9")
        db.add(sen)
        await db.flush()
        db.add_all([
            Gasto(politico_id=dep, data=date(2026, 1, 26), valor=1852.86, cnpj_fornecedor=""),  # órfã
            Gasto(politico_id=dep, data=date(2026, 1, 27), valor=10.0, id_lancamento="a:0"),     # publicada
            Gasto(politico_id=dep, data=date(2022, 6, 1), valor=7.0),                             # antes do mandato
            Gasto(politico_id=sen.id, data=date(2026, 1, 26), valor=5.0),                         # pode ser do Senado
        ])
        await db.commit()
        ids = await sg.legadas_orfas(db, date(2023, 2, 1))
        linhas = (await db.execute(select(Gasto).where(Gasto.id.in_(ids)))).scalars().all()
    assert [(g.politico_id, g.valor) for g in linhas] == [(dep, 1852.86)]


async def test_reprocesso_sem_erro_retira_orfas_e_com_erro_nao(monkeypatch):
    from app.services import sync_jobs

    dep = await _deputado()
    async with TestAsyncSession() as db:
        db.add(Gasto(politico_id=dep, data=date(2024, 1, 26), valor=1852.86, cnpj_fornecedor=""))
        await db.commit()
    monkeypatch.setattr(sync_jobs, "INICIO_MANDATO", date(2024, 1, 1))
    monkeypatch.setattr(sync_jobs, "date", type("D", (), {"today": staticmethod(lambda: date(2024, 6, 1))}))

    async def nada(progresso): pass

    # com erro num lote: a linha antiga fica
    async def falha(ano, offset, limit):
        raise RuntimeError("Câmara fora do ar")
    monkeypatch.setattr("app.workers.sync_gastos._corrigir_sinal_gastos_camara", falha)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    r = await sync_jobs.job_gastos_sinal(nada)
    assert r["erros"] and await _total(dep) == (1, 1852.86)

    # tudo certo: sai
    async def ok(ano, offset, limit):
        return 0
    monkeypatch.setattr("app.workers.sync_gastos._corrigir_sinal_gastos_camara", ok)
    r = await sync_jobs.job_gastos_sinal(nada)
    assert not r["erros"] and await _total(dep) == (0, 0.0)
