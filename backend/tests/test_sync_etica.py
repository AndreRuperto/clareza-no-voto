"""Representações do Conselho de Ética: a ementa só pode ir para a ficha do deputado certo."""
from unittest.mock import AsyncMock, patch

from sqlalchemy import select

from app.models.etica import ApontamentoEtico
from app.models.politico import Politico
from app.workers.sync_etica import _extract_deputy_name, _sync_etica_camara
from tests.conftest import TestAsyncSession


def _rep(rep_id: int, ementa: str) -> dict:
    return {"id": rep_id, "ementa": ementa, "ano": 2024, "dataApresentacao": "2024-03-01T10:00"}


async def _sincronizar(db_session, nomes: list[str], reps: list[dict]) -> dict[str, list[int]]:
    """Roda o sync com os deputados `nomes` no banco; devolve nome -> ids das REPs atribuídas."""
    for nome in nomes:
        db_session.add(Politico(nome=nome, cargo_atual="deputado"))
    await db_session.commit()

    async def detalhes(rep_id):
        return {"urlInteiroTeor": f"https://camara.leg.br/rep/{rep_id}"}

    with patch("app.workers.sync_etica.fetch_reps", new_callable=AsyncMock, return_value=reps), \
         patch("app.workers.sync_etica.fetch_rep_details", side_effect=detalhes), \
         patch("app.core.database.async_session", TestAsyncSession):
        await _sync_etica_camara()
    linhas = (await db_session.execute(
        select(Politico.nome, ApontamentoEtico.fonte_url).join(Politico, Politico.id == ApontamentoEtico.politico_id)
    )).all()
    atribuidas: dict[str, list[int]] = {}
    for nome, url in linhas:
        atribuidas.setdefault(nome, []).append(int(url.rsplit("/", 1)[1]))
    return atribuidas


def test_nome_com_dr_abreviado_nao_e_cortado_no_ponto():
    nome = _extract_deputy_name("Representação em desfavor do Deputado Dr. Frederico, por quebra de decoro.")
    assert nome == "DR. FREDERICO"


async def test_trecho_de_nome_com_varios_candidatos_nao_vira_apontamento(db_session):
    atribuidas = await _sincronizar(
        db_session, ["JOÃO SILVA", "MARIA SILVA"],
        [_rep(1, "Representação em desfavor do Deputado SILVA, por quebra de decoro parlamentar.")],
    )
    assert atribuidas == {}


async def test_dr_abreviado_nao_cai_em_quem_tem_dr_no_meio_do_nome(db_session):
    atribuidas = await _sincronizar(
        db_session, ["André Janones", "Dr. Frederico"],
        [_rep(2, "Representação em desfavor do Deputado Dr. Frederico. Quebra de decoro parlamentar.")],
    )
    assert atribuidas == {"Dr. Frederico": [2]}


async def test_trecho_que_e_so_pedaco_de_palavra_nao_casa(db_session):
    # "DR" está dentro de "ANDRÉ", mas não é uma palavra do nome
    atribuidas = await _sincronizar(
        db_session, ["André Janones"],
        [_rep(3, "Representação em desfavor do Deputado Dr")],
    )
    assert atribuidas == {}


async def test_trecho_com_um_unico_candidato_continua_casando(db_session):
    atribuidas = await _sincronizar(
        db_session, ["Carla Zambelli Salgado", "Maria Silva"],
        [_rep(4, "Representação em desfavor da Deputada Carla Zambelli, por quebra de decoro.")],
    )
    assert atribuidas == {"Carla Zambelli Salgado": [4]}


def test_situacao_aprovada_nao_vira_condenado():
    from app.workers.sync_etica import _map_status

    assert _map_status("Parecer aprovado pelo arquivamento") == "arquivado"
    assert _map_status("Parecer Aprovado") == "em_andamento"
    assert _map_status("Arquivada") == "arquivado"
