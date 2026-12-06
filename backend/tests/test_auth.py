import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_register_user(client: AsyncClient):
    response = await client.post("/auth/register", json={
        "email": "test@example.com",
        "senha": "securepassword123",
        "nome": "Test User"
    })
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data


@pytest.mark.asyncio
async def test_register_duplicate_email(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "dup@example.com",
        "senha": "securepassword123",
        "nome": "Dup User"
    })
    response = await client.post("/auth/register", json={
        "email": "dup@example.com",
        "senha": "securepassword123",
        "nome": "Dup User 2"
    })
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_login_user(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "login@example.com",
        "senha": "securepassword123",
        "nome": "Login User"
    })
    response = await client.post("/auth/login", json={
        "email": "login@example.com",
        "senha": "securepassword123"
    })
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "wrong@example.com",
        "senha": "securepassword123",
        "nome": "Wrong User"
    })
    response = await client.post("/auth/login", json={
        "email": "wrong@example.com",
        "senha": "wrongpassword"
    })
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_token_nao_vale_como_access(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "tipo@example.com", "senha": "securepassword123", "nome": "Tipo"
    })
    tokens = (await client.post("/auth/login", json={
        "email": "tipo@example.com", "senha": "securepassword123"
    })).json()
    ok = await client.get("/feed", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert ok.status_code == 200
    recusado = await client.get(
        "/feed", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )
    assert recusado.status_code == 401


@pytest.mark.asyncio
async def test_access_token_nao_serve_para_refresh(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "tipo2@example.com", "senha": "securepassword123", "nome": "Tipo"
    })
    tokens = (await client.post("/auth/login", json={
        "email": "tipo2@example.com", "senha": "securepassword123"
    })).json()
    r = await client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]})
    assert r.status_code == 401


def test_secret_key_padrao_recusada_fora_de_dev():
    from app.core.config import SECRET_KEY_DEV, Settings

    with pytest.raises(RuntimeError):
        Settings(AMBIENTE="producao", SECRET_KEY=SECRET_KEY_DEV).validar_segredo()
    with pytest.raises(RuntimeError):
        Settings(AMBIENTE="producao", SECRET_KEY="curta").validar_segredo()
    Settings(AMBIENTE="producao", SECRET_KEY="x" * 40).validar_segredo()
    Settings(AMBIENTE="dev", SECRET_KEY=SECRET_KEY_DEV).validar_segredo()


async def test_sem_token_da_401_e_nao_403(client):
    r = await client.get("/admin/dados/cobertura")
    assert r.status_code == 401
    assert r.headers.get("www-authenticate") == "Bearer"
