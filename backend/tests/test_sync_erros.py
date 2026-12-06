import pytest


@pytest.mark.asyncio
async def test_falha_no_sync_nao_mostra_o_erro_interno(client, make_user, auth_token, monkeypatch):
    import app.workers.sync_camara as sync_camara

    async def quebra():
        raise RuntimeError("connection to postgresql://usuario:senha@host/db failed")

    monkeypatch.setattr(sync_camara, "_sync_deputados", quebra)
    admin = await make_user(email="admin@test.com", is_admin=True)
    r = await client.post("/sync/deputados", headers=auth_token(admin.id))
    assert r.status_code == 500
    assert "postgresql" not in r.text
    assert "senha" not in r.text
    assert r.json()["detail"] == "Falha interna na sincronização; detalhes no log do servidor"
