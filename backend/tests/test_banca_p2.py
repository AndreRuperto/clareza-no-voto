"""Recomendações da banca de 07/12/2026: e-mail sem diferenciar caixa, sync manual na fila,
readiness com o banco e 422 para parâmetro desconhecido em /politicos."""
import time

import pytest

from app.core.database import get_db
from app.main import app
from app.services import sync_jobs
from tests.conftest import TestAsyncSession

pytestmark = pytest.mark.asyncio


# ---------- e-mail (r114) ----------

async def test_mesmo_email_com_outra_caixa_nao_cria_segunda_conta(client):
    dados = {"senha": "senhasegura123", "nome": "Ana"}
    r1 = await client.post("/auth/register", json={**dados, "email": "Ana@Exemplo.com"})
    assert r1.status_code == 201
    assert r1.json()["email"] == "ana@exemplo.com"
    r2 = await client.post("/auth/register", json={**dados, "email": "ana@exemplo.com"})
    assert r2.status_code == 400


async def test_login_funciona_com_qualquer_caixa_e_espacos(client):
    await client.post("/auth/register", json={"email": "bia@exemplo.com", "senha": "senhasegura123", "nome": "Bia"})
    for email in ("BIA@exemplo.com", "  bia@EXEMPLO.com "):
        r = await client.post("/auth/login", json={"email": email, "senha": "senhasegura123"})
        assert r.status_code == 200, email


async def test_login_de_conta_antiga_gravada_com_maiusculas(client, make_user):
    await make_user(email="Caio@Exemplo.com")  # senha do fixture: password123
    r = await client.post("/auth/login", json={"email": "caio@exemplo.com", "senha": "password123"})
    assert r.status_code == 200


# ---------- sync manual na fila (r115) ----------

@pytest.fixture
def fila_falsa(monkeypatch):
    chamadas = []

    async def disparar(chave, origem="painel", dias=None):
        chamadas.append((chave, origem))
        return {"execucao_id": 42, "job": chave, "executor": "api", "aviso": None}

    monkeypatch.setattr(sync_jobs, "disparar", disparar)
    return chamadas


async def test_sync_deputados_enfileira_e_responde_202_na_hora(client, make_user, auth_token, fila_falsa):
    admin = await make_user(email="admin@test.com", is_admin=True)
    inicio = time.perf_counter()
    r = await client.post("/sync/deputados", headers=auth_token(admin.id))
    assert time.perf_counter() - inicio < 1
    assert r.status_code == 202
    assert r.json()["execucao_id"] == 42
    assert fila_falsa == [("cadastro", "manual")]


async def test_sync_ja_rodando_responde_409(client, make_user, auth_token, monkeypatch):
    class Ativa:
        id = 7

    async def ocupado(chave, origem="painel", dias=None):
        raise sync_jobs.JaEmAndamento(Ativa())

    monkeypatch.setattr(sync_jobs, "disparar", ocupado)
    admin = await make_user(email="admin@test.com", is_admin=True)
    r = await client.post("/sync/etica", headers=auth_token(admin.id))
    assert r.status_code == 409


async def test_sync_enfileirado_exige_admin(client, make_user, auth_token, fila_falsa):
    comum = await make_user(email="comum@test.com")
    r = await client.post("/sync/all", headers=auth_token(comum.id))
    assert r.status_code == 403
    assert fila_falsa == []


# ---------- readiness (r116) ----------

async def test_ready_com_banco_ok(client):
    r = await client.get("/ready")
    assert r.status_code == 200
    assert r.json()["banco"] == "ok"


async def test_ready_com_banco_fora_do_ar_responde_503(client):
    class BancoFora:
        async def execute(self, *a, **k):
            raise ConnectionError("banco fora do ar")

    async def sessao_quebrada():
        yield BancoFora()

    anterior = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = sessao_quebrada
    try:
        r = await client.get("/ready")
    finally:
        app.dependency_overrides[get_db] = anterior
    assert r.status_code == 503
    assert "fora do ar" not in r.text


# ---------- parâmetro desconhecido (r117) ----------

async def test_politicos_recusa_parametro_desconhecido(client):
    r = await client.get("/politicos?limit=1")
    assert r.status_code == 422
    assert "limit" in r.json()["detail"]


async def test_politicos_aceita_os_filtros_conhecidos(client):
    r = await client.get("/politicos?cargo=deputado_federal&estado=SP&page=1&per_page=5")
    assert r.status_code == 200
