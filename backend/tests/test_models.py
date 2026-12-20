from app.models.etica import ApontamentoEtico
from app.models.gasto import Gasto
from app.models.indicador import IndicadorImpacto
from app.models.politico import Politico
from app.models.presenca import Presenca
from app.models.promessa import Promessa
from app.models.usuario import Usuario
from app.models.votacao import Votacao, VotoPolitico


def test_politico_model_exists():
    p = Politico(nome="Test", cargo_atual="deputado", partido="PT", estado="SP")
    assert p.nome == "Test"
    assert p.cargo_atual == "deputado"


def test_usuario_model_exists():
    u = Usuario(email="test@test.com", nome="Test User")
    assert u.email == "test@test.com"


def test_votacao_model_exists():
    v = Votacao(data="2024-01-01", casa="camara")
    assert v.casa == "camara"


def test_voto_politico_model_exists():
    vp = VotoPolitico(politico_id=1, votacao_id=1, voto="sim")
    assert vp.voto == "sim"


def test_gasto_model_exists():
    g = Gasto(politico_id=1, data="2024-01-01", valor=100.0)
    assert g.valor == 100.0


def test_presenca_model_exists():
    p = Presenca(politico_id=1, data="2024-01-01", presente=True)
    assert p.presente is True


def test_promessa_model_exists():
    p = Promessa(politico_id=1, texto="Construir escola")
    assert p.texto == "Construir escola"


def test_indicador_impacto_model_exists():
    i = IndicadorImpacto(nome="IDH", valor=0.8, ano=2024)
    assert i.nome == "IDH"


def test_apontamento_etico_model_exists():
    a = ApontamentoEtico(politico_id=1, tipo="investigacao")
    assert a.tipo == "investigacao"


def test_models_init_exports():
    from app.models import (
        ApontamentoEtico,
        Gasto,
        IndicadorImpacto,
        Politico,
        Presenca,
        Promessa,
        Usuario,
        Votacao,
        VotoPolitico,
        usuario_politico_seguido,
    )
    assert Politico is not None
    assert usuario_politico_seguido is not None


async def test_voto_repetido_na_mesma_votacao_e_recusado(db_session):
    from datetime import date

    import pytest
    from sqlalchemy.exc import IntegrityError

    from app.models.politico import Politico
    from app.models.votacao import Votacao, VotoPolitico

    p = Politico(nome="Dep", cargo_atual="deputado")
    v = Votacao(data=date(2024, 1, 1), casa="camara")
    db_session.add_all([p, v])
    await db_session.flush()
    db_session.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto="Sim"))
    await db_session.flush()
    db_session.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto="Não"))
    with pytest.raises(IntegrityError):
        await db_session.flush()


def test_chaves_primarias_sem_indice_id_duplicado():
    from app.core.database import Base

    tabelas = (
        "apontamentos_eticos",
        "emendas_parlamentares",
        "financiamentos_campanha",
        "gastos",
        "indicadores_impacto",
        "noticias",
        "orientacoes_votacao",
        "politicos",
        "presencas",
        "processos_judiciais",
        "promessas",
        "redes_sociais",
        "teto_cota",
        "usuarios",
        "votacoes",
        "votos_politicos",
    )
    for nome in tabelas:
        tabela = Base.metadata.tables[nome]
        assert list(tabela.primary_key.columns.keys()) == ["id"]
        assert not any(
            list(indice.columns.keys()) == ["id"] for indice in tabela.indexes
        ), nome
