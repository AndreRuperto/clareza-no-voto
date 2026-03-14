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
