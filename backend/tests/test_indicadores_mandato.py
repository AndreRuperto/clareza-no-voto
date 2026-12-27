from datetime import date

import pytest

from app.models.gasto import Gasto
from app.models.orientacao import OrientacaoVotacao, TetoCota
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.votacao import Votacao, VotoPolitico
from app.services.indicadores_mandato_service import (
    PeriodoInvalido,
    comparar,
    parse_periodo,
)
from app.workers.sync_orientacoes import parse_orientacao

# ---------- funções puras ----------

def test_comparar_percentil_e_mediana():
    r = comparar(80.0, [90.0, 50.0, 80.0, 60.0])
    assert r == {"mediana": 70.0, "percentil": 50, "n_pares": 4,
                 "distribuicao": [50.0, 60.0, 80.0, 90.0]}


def test_comparar_sem_pares():
    assert comparar(10.0, []) == {"mediana": None, "percentil": None, "n_pares": 0, "distribuicao": []}


def test_parse_periodo_ano_e_mandato():
    p = Politico(nome="X", cargo_atual="deputado", data_inicio_mandato=date(2023, 2, 1))
    hoje = date(2026, 11, 5)
    ano = parse_periodo("ano:2026", p, hoje)
    assert (ano.inicio, ano.fim) == (date(2026, 1, 1), hoje)
    mandato = parse_periodo("mandato", p, hoje)
    assert (mandato.inicio, mandato.fim) == (date(2023, 2, 1), hoje)


@pytest.mark.parametrize("valor", ["ano:abc", "ano:1990", "ano:2099", "semana"])
def test_parse_periodo_invalido(valor):
    p = Politico(nome="X", cargo_atual="deputado")
    with pytest.raises(PeriodoInvalido):
        parse_periodo(valor, p, date(2026, 11, 5))


def test_parse_orientacao_normaliza():
    assert parse_orientacao({"siglaPartidoBloco": "pt", "codTipoLideranca": "P", "orientacaoVoto": "Não"}) == {
        "sigla_bancada": "PT", "tipo_lideranca": "P", "orientacao": "não",
    }
    assert parse_orientacao({"siglaPartidoBloco": "Governo", "orientacaoVoto": "Liberado"})["orientacao"] == "liberado"
    assert parse_orientacao({"siglaPartidoBloco": "PL", "orientacaoVoto": ""}) is None


# ---------- endpoint ----------

async def _deputado(db, nome, partido="PT", estado="SP"):
    p = Politico(nome=nome, cargo_atual="deputado", partido=partido, estado=estado,
                 data_inicio_mandato=date(2023, 2, 1))
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return p


def _por_chave(resp_json):
    return {i["chave"]: i for i in resp_json["indicadores"]}


@pytest.mark.asyncio
async def test_indicadores_404(async_client):
    r = await async_client.get("/politicos/999/indicadores-mandato")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_indicadores_periodo_invalido(async_client, db_session):
    p = await _deputado(db_session, "A")
    r = await async_client.get(f"/politicos/{p.id}/indicadores-mandato?periodo=xyz")
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_presenca_compara_com_pares(async_client, db_session):
    a = await _deputado(db_session, "A")
    b = await _deputado(db_session, "B")
    for i in range(20):
        d = date(2026, 3, 1 + i)
        db_session.add(Presenca(politico_id=a.id, sessao_id=f"s{i}", data=d, presente=True))
        db_session.add(Presenca(politico_id=b.id, sessao_id=f"s{i}", data=d, presente=i < 10,
                                justificativa="licença" if i == 10 else None))
    await db_session.commit()

    r = await async_client.get(f"/politicos/{b.id}/indicadores-mandato?periodo=ano:2026")
    assert r.status_code == 200
    pres = _por_chave(r.json())["presenca"]
    assert pres["status"] == "ok"
    assert pres["valor"] == 50.0
    assert pres["mediana"] == 75.0
    assert pres["percentil"] == 0
    assert pres["n_pares"] == 2
    # A Câmara não publica o motivo da falta: não dá para dizer quantas foram justificadas (ADR 011)
    assert pres["detalhe"] == {"sessoes": 20, "presencas": 10, "faltas": 10, "faltas_justificadas": None,
                               "faltas_nao_justificadas": None}


@pytest.mark.asyncio
async def test_presenca_insuficiente(async_client, db_session):
    a = await _deputado(db_session, "A")
    db_session.add(Presenca(politico_id=a.id, sessao_id="s1", data=date(2026, 3, 1), presente=True))
    await db_session.commit()
    r = await async_client.get(f"/politicos/{a.id}/indicadores-mandato?periodo=ano:2026")
    assert _por_chave(r.json())["presenca"]["status"] == "insuficiente"


@pytest.mark.asyncio
async def test_uso_cota_indisponivel_sem_teto(async_client, db_session):
    a = await _deputado(db_session, "A")
    r = await async_client.get(f"/politicos/{a.id}/indicadores-mandato?periodo=ano:2026")
    assert _por_chave(r.json())["uso_cota"]["status"] == "indisponivel"


@pytest.mark.asyncio
async def test_uso_cota_com_teto(async_client, db_session):
    a = await _deputado(db_session, "A")
    db_session.add(TetoCota(uf="SP", ano=2025, valor_mensal=10000.0))
    db_session.add(Gasto(politico_id=a.id, data=date(2025, 5, 10), valor=30000.0))
    await db_session.commit()
    r = await async_client.get(f"/politicos/{a.id}/indicadores-mandato?periodo=ano:2025")
    cota = _por_chave(r.json())["uso_cota"]
    assert cota["status"] == "ok"
    assert cota["detalhe"] == {"gasto": 30000.0, "teto_periodo": 120000.0}
    assert cota["valor"] == 25.0


@pytest.mark.asyncio
async def test_fidelidade_e_governo(async_client, db_session):
    a = await _deputado(db_session, "A", partido="PT")
    votos = []
    for i in range(12):
        v = Votacao(id_externo=f"v{i}", data=date(2026, 4, 1 + i), casa="camara")
        db_session.add(v)
        await db_session.flush()
        db_session.add(OrientacaoVotacao(votacao_id=v.id, sigla_bancada="PT", orientacao="sim"))
        db_session.add(OrientacaoVotacao(votacao_id=v.id, sigla_bancada="GOVERNO", orientacao="não"))
        # 9 votos "sim", 2 "não", 1 obstrução
        voto = "sim" if i < 9 else ("não" if i < 11 else "obstrução")
        votos.append(VotoPolitico(politico_id=a.id, votacao_id=v.id, voto=voto))
    db_session.add_all(votos)
    await db_session.commit()

    r = await async_client.get(f"/politicos/{a.id}/indicadores-mandato?periodo=ano:2026")
    ind = _por_chave(r.json())
    fid = ind["fidelidade_partido"]
    assert fid["status"] == "ok"
    assert fid["detalhe"] == {"votos_iguais": 9, "votos_comparaveis": 11, "obstrucoes": 1, "abstencoes": 0}
    assert fid["valor"] == round(9 / 11 * 100, 2)
    gov = ind["alinhamento_governo"]
    assert gov["detalhe"]["votos_iguais"] == 2


@pytest.mark.asyncio
async def test_senador_marca_indisponivel(async_client, db_session):
    s = Politico(nome="S", cargo_atual="senador", partido="PL", estado="RJ")
    db_session.add(s)
    await db_session.commit()
    await db_session.refresh(s)
    r = await async_client.get(f"/politicos/{s.id}/indicadores-mandato")
    ind = _por_chave(r.json())
    assert r.json()["casa"] == "senado"
    assert ind["fidelidade_partido"]["status"] == "indisponivel"
    assert ind["alinhamento_governo"]["status"] == "indisponivel"
    assert ind["uso_cota"]["status"] == "indisponivel"
    assert ind["processos"]["valor"] == 0.0


@pytest.mark.asyncio
async def test_voto_que_casa_com_partido_e_federacao_conta_uma_vez(async_client, db_session):
    from app.services.indicadores_mandato_service import orientacao_do_partido  # noqa: F401

    a = await _deputado(db_session, "A", partido="PT")
    for i in range(12):
        v = Votacao(id_externo=f"f{i}", data=date(2026, 4, 1 + i), casa="camara")
        db_session.add(v)
        await db_session.flush()
        # governo e "Gov." orientam igual: o mesmo voto casa com as duas linhas
        db_session.add(OrientacaoVotacao(votacao_id=v.id, sigla_bancada="GOVERNO", orientacao="sim"))
        db_session.add(OrientacaoVotacao(votacao_id=v.id, sigla_bancada="GOV.", orientacao="sim"))
        db_session.add(VotoPolitico(politico_id=a.id, votacao_id=v.id, voto="Sim"))
    await db_session.commit()
    r = await async_client.get(f"/politicos/{a.id}/indicadores-mandato?periodo=ano:2026")
    gov = _por_chave(r.json())["alinhamento_governo"]
    assert gov["detalhe"]["votos_comparaveis"] == 12
    assert gov["detalhe"]["votos_iguais"] == 12
