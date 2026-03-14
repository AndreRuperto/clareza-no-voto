import pytest
from httpx import AsyncClient

from app.core.auth import create_access_token
from app.models.politico import Politico
from app.models.usuario import Usuario


@pytest.fixture
async def auth_headers(db_session) -> dict:
    user = Usuario(email="feed@test.com", senha_hash="fake", nome="Feed User")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def politico(db_session) -> Politico:
    p = Politico(nome="Feed Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p


@pytest.mark.asyncio
async def test_feed_requires_auth(async_client: AsyncClient):
    response = await async_client.get("/feed")
    assert response.status_code in [401, 403]


@pytest.mark.asyncio
async def test_seguir_politico(async_client: AsyncClient, auth_headers, politico):
    response = await async_client.post(
        f"/seguir/{politico.id}", headers=auth_headers
    )
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_seguir_duplicado(async_client: AsyncClient, auth_headers, politico):
    await async_client.post(f"/seguir/{politico.id}", headers=auth_headers)
    response = await async_client.post(
        f"/seguir/{politico.id}", headers=auth_headers
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_deixar_de_seguir(async_client: AsyncClient, auth_headers, politico):
    await async_client.post(f"/seguir/{politico.id}", headers=auth_headers)
    response = await async_client.delete(
        f"/seguir/{politico.id}", headers=auth_headers
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_feed_empty(async_client: AsyncClient, auth_headers):
    response = await async_client.get("/feed", headers=auth_headers)
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_seguir_politico_inexistente(async_client: AsyncClient, auth_headers):
    response = await async_client.post("/seguir/9999", headers=auth_headers)
    assert response.status_code == 404
