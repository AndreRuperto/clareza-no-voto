import pytest
from httpx import AsyncClient

from app.core.auth import create_access_token, hash_password
from app.models.politico import Politico
from app.models.usuario import Usuario


@pytest.fixture
async def admin_headers(db_session) -> dict:
    admin = Usuario(
        email="admin@test.com",
        senha_hash=hash_password("admin123"),
        nome="Admin",
        is_admin=True,
    )
    db_session.add(admin)
    await db_session.commit()
    await db_session.refresh(admin)
    token = create_access_token(admin.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def non_admin_headers(db_session) -> dict:
    user = Usuario(
        email="user@test.com",
        senha_hash=hash_password("user123"),
        nome="User",
        is_admin=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    token = create_access_token(user.id)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def politico(db_session) -> Politico:
    p = Politico(nome="Admin Test Dep", cargo_atual="deputado", partido="PT", estado="SP")
    db_session.add(p)
    await db_session.commit()
    await db_session.refresh(p)
    return p


@pytest.mark.asyncio
async def test_create_promessa_as_admin(async_client: AsyncClient, admin_headers, politico):
    response = await async_client.post(
        "/admin/promessas",
        json={"politico_id": politico.id, "texto": "Reduzir impostos", "categoria": "economia"},
        headers=admin_headers,
    )
    assert response.status_code == 201
    assert response.json()["texto"] == "Reduzir impostos"


@pytest.mark.asyncio
async def test_create_promessa_forbidden(async_client: AsyncClient, non_admin_headers, politico):
    response = await async_client.post(
        "/admin/promessas",
        json={"politico_id": politico.id, "texto": "Test"},
        headers=non_admin_headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_promessa(async_client: AsyncClient, admin_headers, politico):
    create_resp = await async_client.post(
        "/admin/promessas",
        json={"politico_id": politico.id, "texto": "Original"},
        headers=admin_headers,
    )
    promessa_id = create_resp.json()["id"]
    response = await async_client.put(
        f"/admin/promessas/{promessa_id}",
        json={"status": "cumprida", "verificado_por": "Editor X"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "cumprida"


@pytest.mark.asyncio
async def test_create_etica_as_admin(async_client: AsyncClient, admin_headers, politico):
    response = await async_client.post(
        "/admin/etica",
        json={"politico_id": politico.id, "tipo": "investigacao", "descricao": "Caso X"},
        headers=admin_headers,
    )
    assert response.status_code == 201
    assert response.json()["tipo"] == "investigacao"


@pytest.mark.asyncio
async def test_create_etica_forbidden(async_client: AsyncClient, non_admin_headers, politico):
    response = await async_client.post(
        "/admin/etica",
        json={"politico_id": politico.id, "tipo": "investigacao"},
        headers=non_admin_headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_update_etica(async_client: AsyncClient, admin_headers, politico):
    create_resp = await async_client.post(
        "/admin/etica",
        json={"politico_id": politico.id, "tipo": "processo"},
        headers=admin_headers,
    )
    etica_id = create_resp.json()["id"]
    response = await async_client.put(
        f"/admin/etica/{etica_id}",
        json={"status": "concluido"},
        headers=admin_headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "concluido"


@pytest.mark.asyncio
async def test_no_auth(async_client: AsyncClient):
    response = await async_client.post(
        "/admin/promessas", json={"politico_id": 1, "texto": "Test"}
    )
    assert response.status_code in (401, 403)
