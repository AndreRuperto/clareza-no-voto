"""Banca 08/12/2026, rodada 2: refresh token (r153), cadastro duplicado (r154) e revogação (r157)."""
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy.exc import IntegrityError

from app.core.auth import create_refresh_token
from app.core.config import settings


def _token(payload: dict) -> str:
    base = {"exp": datetime.now(UTC) + timedelta(minutes=5), "type": "refresh"}
    return jwt.encode({**base, **payload}, settings.SECRET_KEY, algorithm="HS256")


async def test_refresh_sem_sub_da_401(client):
    r = await client.post("/auth/refresh", json={"refresh_token": _token({})})
    assert r.status_code == 401


async def test_refresh_de_usuario_apagado_da_401(client, make_user, db_session):
    u = await make_user(email="some@test.com")
    token = create_refresh_token(u.id)
    await db_session.delete(u)
    await db_session.commit()
    r = await client.post("/auth/refresh", json={"refresh_token": token})
    assert r.status_code == 401


async def test_refresh_valido_continua_funcionando(client, make_user):
    u = await make_user(email="ok@test.com")
    r = await client.post("/auth/refresh", json={"refresh_token": create_refresh_token(u.id)})
    assert r.status_code == 200
    assert r.json()["access_token"]


async def test_cadastro_duplicado_da_409(client):
    dados = {"email": "dup2@example.com", "senha": "securepassword123", "nome": "A"}
    assert (await client.post("/auth/register", json=dados)).status_code == 201
    assert (await client.post("/auth/register", json=dados)).status_code == 409


async def test_cadastro_em_corrida_da_409_e_nao_500(client, monkeypatch):
    """Duas requisições passam juntas pela checagem; o índice único recusa a segunda no commit."""
    from sqlalchemy.ext.asyncio import AsyncSession

    async def commit_recusado(self):
        raise IntegrityError("INSERT", {}, Exception("uq_usuarios_email_lower"))

    monkeypatch.setattr(AsyncSession, "commit", commit_recusado)
    r = await client.post("/auth/register", json={"email": "corrida@example.com", "senha": "securepassword123", "nome": "B"})
    assert r.status_code == 409


async def test_sair_de_todos_revoga_access_e_refresh(client):
    dados = {"email": "rev@example.com", "senha": "securepassword123"}
    await client.post("/auth/register", json={**dados, "nome": "R"})
    tokens = (await client.post("/auth/login", json=dados)).json()
    cabecalho = {"Authorization": f"Bearer {tokens['access_token']}"}

    assert (await client.post("/auth/sair-de-todos", headers=cabecalho)).status_code == 204
    assert (await client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})).status_code == 401
    assert (await client.post("/auth/sair-de-todos", headers=cabecalho)).status_code == 401

    novos = (await client.post("/auth/login", json=dados)).json()  # login novo volta a valer
    assert (await client.post("/auth/refresh", json={"refresh_token": novos["refresh_token"]})).status_code == 200


async def test_token_antigo_sem_versao_continua_valendo(client, make_user):
    """Tokens emitidos antes do campo "ver" não derrubam quem já está logado."""
    u = await make_user(email="antigo@test.com")
    r = await client.post("/auth/refresh", json={"refresh_token": _token({"sub": str(u.id)})})
    assert r.status_code == 200
