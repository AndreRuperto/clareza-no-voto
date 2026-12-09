"""Processo só fica ligado ao parlamentar quando as partes confirmam a identidade."""
import pytest
from sqlalchemy import select

import app.workers.sync_processos as sp
from app.models.politico import Politico
from app.models.processo import ProcessoJudicial
from app.workers.sync_processos import classificar_vinculo, normalizar_nome
from tests.conftest import TestAsyncSession

CPF = "123.456.789-09"


def _raw(**polos):
    return {"numeroProcesso": "0001", **polos}


def test_cpf_igual_confirma_e_guarda_o_papel_da_fonte():
    raw = _raw(poloPassivo=[{"nome": "José da Silva", "documento": "12345678909", "tipoParte": "Impetrado"}])
    assert classificar_vinculo(raw, "JOSÉ DA SILVA", CPF) == {
        "vinculo_status": "confirmado", "polo": "passivo", "papel": "Impetrado",
    }


def test_homonimo_com_outro_cpf_e_descartado():
    raw = _raw(poloPassivo=[{"nome": "JOSE DA SILVA", "documento": "98765432100"}])
    assert classificar_vinculo(raw, "José da Silva", CPF) is None


def test_nome_igual_sem_documento_fica_so_nome():
    raw = _raw(poloAtivo=[{"nome": "jose  da silva", "papel": "Requerente"}])
    assert classificar_vinculo(raw, "José da Silva", CPF) == {
        "vinculo_status": "nome_apenas", "polo": "ativo", "papel": "Requerente",
    }


def test_politico_sem_cpf_nunca_confirma():
    raw = _raw(poloPassivo=[{"nome": "JOSE DA SILVA", "documento": "12345678909"}])
    assert classificar_vinculo(raw, "José da Silva", None)["vinculo_status"] == "nome_apenas"


@pytest.mark.parametrize("parte", ["JOSE DA SILVA FILHO", "SILVA", "", None])
def test_trecho_de_nome_ou_nome_vazio_nao_casa(parte):
    raw = _raw(poloPassivo=[{"nome": parte}])
    assert classificar_vinculo(raw, "José da Silva", CPF) is None


def test_sem_partes_e_descartado():
    # O DataJud público não devolve partes: a busca por texto livre não basta para ligar o processo
    assert classificar_vinculo(_raw(), "José da Silva", CPF) is None
    assert classificar_vinculo(_raw(poloAtivo=[], poloPassivo=[]), "José da Silva", CPF) is None


def test_normalizar_nome():
    assert normalizar_nome("  João  D'Ávila-Neto ") == "JOAO D AVILA NETO"


async def test_coletor_grava_so_o_que_tem_identidade(monkeypatch):
    async with TestAsyncSession() as db:
        db.add(Politico(nome="José da Silva", cargo_atual="deputado", cpf=CPF))
        await db.commit()

    async def buscar(tribunal, termo, size=10):
        if tribunal != "stj":
            return []
        return [
            {"numeroProcesso": "1", "poloPassivo": [{"nome": "JOSE DA SILVA", "documento": "12345678909",
                                                     "tipoParte": "Recorrido"}]},
            {"numeroProcesso": "2", "poloPassivo": [{"nome": "JOSE DA SILVA"}]},
            {"numeroProcesso": "3", "poloPassivo": [{"nome": "JOSE DA SILVA", "documento": "11111111111"}]},
            {"numeroProcesso": "4", "assuntos": [{"nome": "Silva"}]},
        ]

    async def sem_espera(_):
        pass

    monkeypatch.setattr(sp.settings, "DATAJUD_API_KEY", "teste")
    monkeypatch.setattr(sp, "buscar_processos", buscar)
    monkeypatch.setattr(sp.asyncio, "sleep", sem_espera)
    monkeypatch.setattr("app.core.database.async_session", TestAsyncSession)

    assert await sp._sync_processos() == 2
    async with TestAsyncSession() as db:
        linhas = (await db.execute(
            select(ProcessoJudicial.numero_processo, ProcessoJudicial.vinculo_status, ProcessoJudicial.papel)
            .order_by(ProcessoJudicial.numero_processo)
        )).all()
    assert linhas == [("1", "confirmado", "Recorrido"), ("2", "nome_apenas", None)]


async def test_ficha_e_indicador_mostram_so_confirmados(async_client, db_session):
    p = Politico(nome="Fulano", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    db_session.add_all([
        ProcessoJudicial(politico_id=p.id, numero_processo="1", tribunal="STJ", polo="passivo",
                         papel="Impetrado", vinculo_status="confirmado"),
        ProcessoJudicial(politico_id=p.id, numero_processo="2", tribunal="STJ", polo="ativo",
                         vinculo_status="nome_apenas"),
        ProcessoJudicial(politico_id=p.id, numero_processo="3", tribunal="TRF1"),  # acervo antigo
    ])
    await db_session.commit()

    ficha = (await async_client.get(f"/politicos/{p.id}/processos")).json()
    assert [(x["numero_processo"], x["papel"]) for x in ficha] == [("1", "Impetrado")]

    ind = {i["chave"]: i for i in (await async_client.get(f"/politicos/{p.id}/indicadores-mandato")).json()["indicadores"]}
    assert ind["processos"]["valor"] == 1.0
    assert ind["processos"]["detalhe"] == {"por_polo": {"passivo": 1}, "nao_confirmados": 1}
