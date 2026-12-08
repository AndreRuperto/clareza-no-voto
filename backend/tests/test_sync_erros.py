import pytest


@pytest.mark.asyncio
async def test_falha_no_sync_nao_mostra_o_erro_interno(client, make_user, auth_token, monkeypatch):
    import app.workers.sync_gastos as sync_gastos

    async def quebra(**kwargs):
        raise RuntimeError("connection to postgresql://usuario:senha@host/db failed")

    monkeypatch.setattr(sync_gastos, "_sync_gastos_batch", quebra)
    admin = await make_user(email="admin@test.com", is_admin=True)
    # /sync/gastos ainda roda dentro da requisição (lote pequeno); as rotas que enfileiram não chegam a dar 500
    r = await client.post("/sync/gastos", headers=auth_token(admin.id))
    assert r.status_code == 500
    assert "postgresql" not in r.text
    assert "senha" not in r.text
    assert r.json()["detail"] == "Falha interna na sincronização; detalhes no log do servidor"
