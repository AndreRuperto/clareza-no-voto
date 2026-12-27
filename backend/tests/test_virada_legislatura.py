"""Simulação da troca de legislatura em 01/02/2027 (ADR 011).

Antes, no dia da troca: a ficha de todo reeleito ficava com o mandato de um dia, a mediana dos anos
passados mudava porque os colegas viravam ex-deputados, e os gastos, votos e emendas de quem saiu
paravam de entrar.
"""
from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

import app.workers.sync_gastos as sg
import app.workers.sync_votacoes as sv
from app.models.gasto import Gasto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.votacao import Votacao, VotoPolitico
from app.services.indicadores_mandato_service import (
    PeriodoInvalido,
    calcular_indicadores,
    parse_periodo,
    resolver_periodo,
)
from app.services.legislatura import legislatura, legislatura_em
from tests.conftest import TestAsyncSession

VESPERA, POSSE, MARCO = date(2027, 1, 31), date(2027, 2, 1), date(2027, 3, 15)
DEP57 = {"data_inicio_mandato": date(2023, 2, 1), "data_fim_mandato": VESPERA}
DEP58 = {"data_inicio_mandato": POSSE, "data_fim_mandato": date(2031, 1, 31)}


def _data_fixa(hoje: date):
    """`date` cujo today() é o dia da simulação."""

    class Dia(date):
        @classmethod
        def today(cls):
            return hoje

    return Dia


def _presencas(politico_id, inicio, n, presentes=None, prefixo="s", justificativa=None):
    presentes = n if presentes is None else presentes
    return [Presenca(politico_id=politico_id, sessao_id=f"{prefixo}{inicio}-{i}", data=inicio + timedelta(days=i),
                     presente=i < presentes, justificativa=None if i < presentes else justificativa)
            for i in range(n)]


async def _presenca_de(db, politico, valor, hoje):
    periodo = await resolver_periodo(db, valor, politico, hoje)
    return {i["chave"]: i for i in await calcular_indicadores(db, politico, periodo)}["presenca"]


# ---------- datas ----------

@pytest.mark.parametrize("dia, numero", [
    (date(2023, 1, 31), 56), (date(2023, 2, 1), 57), (date(2026, 12, 27), 57),
    (VESPERA, 57), (POSSE, 58), (date(2031, 1, 31), 58), (date(2031, 2, 1), 59),
])
def test_legislatura_muda_em_1_de_fevereiro(dia, numero):
    leg = legislatura_em(dia)
    assert leg.numero == numero
    assert leg.inicio <= dia <= leg.fim


def test_datas_da_58():
    assert (legislatura(58).inicio, legislatura(58).fim) == (POSSE, date(2031, 1, 31))


def test_periodo_legislatura_so_aceita_as_que_ja_comecaram_e_tem_dados():
    p = Politico(nome="X", cargo_atual="deputado")
    antiga = parse_periodo("legislatura:57", p, MARCO)
    assert (antiga.inicio, antiga.fim, antiga.legislatura) == (date(2023, 2, 1), VESPERA, 57)
    nova = parse_periodo("legislatura:58", p, MARCO)
    assert (nova.inicio, nova.fim) == (POSSE, MARCO)
    for valor, hoje in [("legislatura:58", VESPERA), ("legislatura:56", MARCO), ("legislatura:x", MARCO)]:
        with pytest.raises(PeriodoInvalido):
            parse_periodo(valor, p, hoje)


# ---------- "mandato" na ficha ----------

async def test_reeleito_mantem_o_mandato_anterior_ate_ter_sessoes_no_novo(db_session, make_politico):
    p = await make_politico(nome="Reeleito", **DEP57)
    db_session.add_all(_presencas(p.id, date(2026, 3, 1), 20))
    await db_session.commit()
    vespera = await resolver_periodo(db_session, "mandato", p, VESPERA)
    assert (vespera.inicio, vespera.fim, vespera.legislatura) == (date(2023, 2, 1), VESPERA, 57)

    # O cadastro do dia da posse troca as datas do mandato
    p.data_inicio_mandato, p.data_fim_mandato = DEP58["data_inicio_mandato"], DEP58["data_fim_mandato"]
    db_session.add_all(_presencas(p.id, date(2027, 2, 2), 9))
    await db_session.commit()
    for hoje in (POSSE, date(2027, 2, 12)):
        assert (await resolver_periodo(db_session, "mandato", p, hoje)).legislatura == 57
        assert (await _presenca_de(db_session, p, "mandato", hoje))["status"] == "ok"

    db_session.add_all(_presencas(p.id, date(2027, 2, 20), 1))  # décima sessão
    await db_session.commit()
    marco = await resolver_periodo(db_session, "mandato", p, MARCO)
    assert (marco.inicio, marco.fim, marco.legislatura) == (POSSE, MARCO, 58)
    assert (await _presenca_de(db_session, p, "mandato", MARCO))["detalhe"]["sessoes"] == 10


async def test_novato_e_quem_saiu(db_session, make_politico):
    novato = await make_politico(nome="Novato", **DEP58)
    saiu = await make_politico(nome="Saiu", cargo_atual="ex-deputado", **DEP57)
    db_session.add_all(_presencas(saiu.id, date(2026, 3, 1), 20))
    await db_session.commit()
    assert (await resolver_periodo(db_session, "mandato", novato, POSSE)).legislatura == 58
    # Quem saiu fica com o mandato que teve, também anos depois
    for hoje in (POSSE, date(2029, 6, 1)):
        periodo = await resolver_periodo(db_session, "mandato", saiu, hoje)
        assert (periodo.inicio, periodo.fim) == (date(2023, 2, 1), VESPERA)
    assert (await _presenca_de(db_session, saiu, "mandato", MARCO))["status"] == "ok"


async def test_fora_do_congresso_vale_a_data_do_proprio_mandato(db_session, make_politico):
    p = await make_politico(nome="Governo", cargo_atual="governador",
                            data_inicio_mandato=date(2023, 1, 1), data_fim_mandato=date(2026, 12, 31))
    periodo = await resolver_periodo(db_session, "mandato", p, MARCO)
    assert (periodo.inicio, periodo.fim, periodo.legislatura) == (date(2023, 1, 1), date(2026, 12, 31), None)


# ---------- colegas ----------

async def test_mediana_de_2025_nao_muda_quando_um_colega_sai(db_session, make_politico):
    a, b, c = [await make_politico(nome=n, **DEP57) for n in "ABC"]
    for p, presentes in ((a, 20), (b, 10), (c, 4)):
        db_session.add_all(_presencas(p.id, date(2025, 3, 1), 20, presentes))
    await db_session.commit()
    antes = await _presenca_de(db_session, a, "ano:2025", VESPERA)
    assert (antes["mediana"], antes["n_pares"]) == (50.0, 3)

    c.cargo_atual = "ex-deputado"
    await db_session.commit()
    assert await _presenca_de(db_session, a, "ano:2025", POSSE) == antes


async def test_quem_nunca_esteve_presente_nao_entra_na_comparacao(db_session, make_politico):
    a = await make_politico(nome="A", **DEP57)
    fora = await make_politico(nome="Fora do exercício", cargo_atual="ex-deputado")
    db_session.add_all(_presencas(a.id, date(2025, 3, 1), 20, 15) + _presencas(fora.id, date(2025, 3, 1), 20, 0))
    await db_session.commit()
    assert (await _presenca_de(db_session, a, "ano:2025", VESPERA))["n_pares"] == 1
    assert (await _presenca_de(db_session, fora, "ano:2025", VESPERA))["valor"] == 0.0


async def test_senado_mantem_o_motivo_e_nao_mistura_as_casas(db_session, make_politico):
    # Foi deputado no mesmo período e hoje é senador: só as sessões do Senado contam
    p = await make_politico(nome="Mudou de Casa", cargo_atual="senador")
    db_session.add_all(_presencas(p.id, date(2026, 3, 1), 20, 18, prefixo="senado-", justificativa="LS")
                       + _presencas(p.id, date(2026, 3, 1), 20, 0, prefixo="cd-"))
    await db_session.commit()
    ind = await _presenca_de(db_session, p, "ano:2026", VESPERA)
    assert ind["detalhe"] == {"sessoes": 20, "presencas": 18, "faltas": 2, "faltas_justificadas": 2,
                              "faltas_nao_justificadas": 0}


# ---------- cadastro ----------

@pytest.mark.parametrize("hoje, numero, inicio, fim", [
    (VESPERA, 57, date(2023, 2, 1), VESPERA),
    (POSSE, 58, POSSE, date(2031, 1, 31)),
])
async def test_cadastro_antes_e_depois_da_posse(monkeypatch, hoje, numero, inicio, fim):
    import app.workers.sync_camara as sc

    async with TestAsyncSession() as db:
        db.add(Politico(nome="Não reeleito", cargo_atual="deputado", id_externo_camara="9999", **DEP57))
        await db.commit()
    pedidas = []

    async def fetch(leg, *, em_exercicio=None):
        pedidas.append(leg)
        if not em_exercicio:
            return []
        ids = [*range(1, 513), 9999 if hoje == VESPERA else 8888]
        return [sc.parse_deputado({"id": n, "nome": f"Dep {n}", "idLegislatura": numero}) for n in ids]

    monkeypatch.setattr(sc, "date", _data_fixa(hoje))
    monkeypatch.setattr(sc, "fetch_deputados", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    await sc._sync_deputados()

    assert pedidas[0] == numero
    async with TestAsyncSession() as db:
        atual = await db.scalar(select(Politico).where(Politico.id_externo_camara == "1"))
        assert (atual.data_inicio_mandato, atual.data_fim_mandato) == (inicio, fim)
        antigo = await db.scalar(select(Politico).where(Politico.id_externo_camara == "9999"))
        # Quem saiu mantém o fim do mandato que teve: é ele que diz até quando reler os gastos
        assert antigo.cargo_atual == ("deputado" if hoje == VESPERA else "ex-deputado")
        assert antigo.data_fim_mandato == VESPERA


async def test_rotina_diaria_comeca_pelo_cadastro(monkeypatch):
    import inspect

    from app.services import sync_jobs

    fonte = inspect.getsource(sync_jobs.job_rotina_diaria)
    assert fonte.index("await _cadastro(p)") < fonte.index("await _camara(p, None)")
    assert fonte.index("await _cadastro(p)") < fonte.index("await _gastos(p)")


# ---------- gastos ----------

@pytest.mark.parametrize("hoje, entra", [
    (POSSE, True), (date(2027, 5, 1), True), (date(2027, 5, 2), False),
])
async def test_gastos_de_quem_saiu_sao_relidos_por_90_dias(monkeypatch, hoje, entra):
    async with TestAsyncSession() as db:
        db.add_all([
            Politico(nome="Saiu", cargo_atual="ex-deputado", id_externo_camara="10", **DEP57),
            Politico(nome="Reeleito", cargo_atual="deputado", id_externo_camara="11", **DEP58),
            Politico(nome="Saiu em 2023", cargo_atual="ex-deputado", id_externo_camara="12",
                     data_fim_mandato=date(2023, 1, 31)),
            Politico(nome="Sem data", cargo_atual="ex-deputado", id_externo_camara="13"),
        ])
        await db.commit()
    pedidos = set()

    async def fetch(id_externo, ano):
        pedidos.add(id_externo)
        return []

    monkeypatch.setattr(sg, "fetch_gastos_deputado", fetch)
    monkeypatch.setattr(sg, "_hoje", lambda: hoje)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    esperados = {"10", "11"} if entra else {"11"}

    await sg._sync_gastos_batch(offset=0, limit=50)
    assert pedidos == esperados
    pedidos.clear()
    await sg._sync_gastos_camara()
    assert pedidos == esperados
    async with TestAsyncSession() as db:  # o job divide os lotes por esta contagem
        assert await db.scalar(
            select(func.count()).select_from(Politico).where(sg.deputados_a_reler())) == len(esperados)


async def test_gastos_de_ex_senador_entram_uma_vez_so(monkeypatch):
    from app.workers import sync_gastos_senado as carga
    from tests.test_datas_senado import _Cliente

    async with TestAsyncSession() as db:
        ex = Politico(nome="Ex Teste", cargo_atual="ex-senador", id_externo_senado="97")
        db.add(ex)
        await db.commit()
        ex_id = ex.id

    class Cliente(_Cliente):
        dados = [{"codSenador": 97, "nomeSenador": "EX TESTE", "data": "2027-01-20", "ano": 2027, "mes": 1,
                  "fornecedor": "POSTO", "valorReembolsado": 80, "tipoDespesa": "Combustível"}]

    monkeypatch.setattr(carga.httpx, "AsyncClient", Cliente)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    assert await carga._sync_gastos_senado(ano=2027) == 1
    assert await carga._sync_gastos_senado(ano=2027) == 0
    async with TestAsyncSession() as db:
        assert (await db.execute(select(Gasto.politico_id, Gasto.valor))).all() == [(ex_id, 80.0)]


# ---------- votos ----------

async def test_voto_de_ex_senador_e_gravado(monkeypatch):
    from app.workers import sync_votacoes_senado as svs

    async with TestAsyncSession() as db:
        db.add(Politico(nome="Ex", cargo_atual="ex-senador", id_externo_senado="50"))
        await db.commit()

    async def fetch(ini, fim):
        return [{"CodigoSessao": "1", "CodigoSessaoVotacao": "2", "DataSessao": "2026-12-15",
                 "DescricaoVotacao": "PL 1", "Resultado": "A",
                 "Votos": {"VotoParlamentar": [{"CodigoParlamentar": "50", "Voto": "Sim"}]}}]

    monkeypatch.setattr(svs, "fetch_votacoes_senado", fetch)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    await svs._sync_votacoes_senado_chunk("2026-12-01", "2026-12-31")
    async with TestAsyncSession() as db:
        assert (await db.execute(select(VotoPolitico.voto))).scalars().all() == ["sim"]


@pytest.mark.parametrize("data, hoje, relida", [
    (date(2027, 2, 2), date(2027, 2, 5), True),
    (date(2027, 2, 2), date(2027, 4, 15), False),   # já deu tempo de o cadastro chegar
    (date(2027, 3, 10), date(2027, 3, 12), False),  # fora do primeiro mês
    (date(2023, 2, 2), date(2027, 2, 5), False),    # carga completa não relê 2023
])
def test_so_o_comeco_da_legislatura_atual_e_relido(monkeypatch, data, hoje, relida):
    monkeypatch.setattr(sv, "_hoje", lambda: hoje)
    assert sv._inicio_de_legislatura(data) is relida


async def test_voto_de_deputado_novo_entra_quando_o_cadastro_chega(monkeypatch):
    """A votação da primeira sessão foi gravada antes de o deputado novo estar no cadastro."""
    async with TestAsyncSession() as db:
        db.add(Politico(nome="Reeleito", cargo_atual="deputado", id_externo_camara="1"))
        await db.commit()

    async def lista(ini, fim):
        return [{"id": "A", "data": "2027-02-03T10:00:00", "descricao": "Aprovado", "aprovacao": 1}]

    async def detalhe(client, ext_id):
        return {"proposicoesAfetadas": [{"siglaTipo": "REQ", "numero": 1, "ano": 2027, "ementa": "x"}]}

    async def votos(ext_id, client=None):
        return [{"deputado_": {"id": n}, "tipoVoto": "Sim"} for n in (1, 2)]

    monkeypatch.setattr(sv, "fetch_votacoes_camara", lista)
    monkeypatch.setattr(sv, "fetch_votacao_detalhe", detalhe)
    monkeypatch.setattr(sv, "fetch_votos", votos)
    monkeypatch.setattr(sv, "_hoje", lambda: date(2027, 2, 6))
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    await sv._sync_votacoes_chunk("2027-02-01", "2027-02-06")
    async with TestAsyncSession() as db:
        assert await db.scalar(select(func.count()).select_from(VotoPolitico)) == 1
        db.add(Politico(nome="Novo", cargo_atual="deputado", id_externo_camara="2"))
        await db.commit()

    for _ in range(2):  # a segunda volta não duplica
        await sv._sync_votacoes_chunk("2027-02-01", "2027-02-06")
        async with TestAsyncSession() as db:
            assert await db.scalar(select(func.count()).select_from(Votacao)) == 1
            assert await db.scalar(select(func.count()).select_from(VotoPolitico)) == 2


# ---------- emendas ----------

async def test_emendas_do_ano_da_troca_incluem_quem_saiu_no_ano(monkeypatch):
    from app.workers import sync_emendas as se

    async with TestAsyncSession() as db:
        db.add_all([
            Politico(nome="Atual", cargo_atual="deputado", **DEP58),
            Politico(nome="Saiu em 2027", cargo_atual="ex-deputado", **DEP57),
            Politico(nome="Saiu em 2023", cargo_atual="ex-deputado", data_fim_mandato=date(2023, 1, 31)),
        ])
        await db.commit()
    pedidos = []

    async def fetch(nome, ano, pagina=1):
        pedidos.append((nome, ano))
        return []

    async def sem_espera(_):
        return None

    monkeypatch.setattr(se, "fetch_emendas_por_autor", fetch)
    monkeypatch.setattr(se.asyncio, "sleep", sem_espera)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)
    await se._sync_emendas([2027])
    assert sorted(pedidos) == [("Atual", 2027), ("Saiu em 2027", 2027)]
    pedidos.clear()
    await se._sync_emendas([2028])
    assert pedidos == [("Atual", 2028)]
