import pytest


@pytest.mark.asyncio
async def test_falha_no_sync_nao_mostra_o_erro_interno(client, make_user, auth_token, monkeypatch):
    import app.workers.sync_noticias as sync_noticias

    async def quebra(**kwargs):
        raise RuntimeError("connection to postgresql://usuario:senha@host/db failed")

    monkeypatch.setattr(sync_noticias, "_sync_noticias", quebra)
    admin = await make_user(email="admin@test.com", is_admin=True)
    # /sync/noticias ainda roda dentro da requisição (lote pequeno); as rotas que enfileiram não chegam a dar 500
    r = await client.post("/sync/noticias", headers=auth_token(admin.id))
    assert r.status_code == 500
    assert "postgresql" not in r.text
    assert "senha" not in r.text
    assert r.json()["detail"] == "Falha interna na sincronização; detalhes no log do servidor"


@pytest.mark.asyncio
async def test_gastos_senado_sem_ano_usa_o_ano_atual(client, make_user, auth_token, monkeypatch):
    from datetime import date

    import app.workers.sync_gastos_senado as carga

    anos = []

    async def falso(ano):
        anos.append(ano)
        return 3

    monkeypatch.setattr(carga, "_sync_gastos_senado", falso)
    admin = await make_user(email="admin@test.com", is_admin=True)
    r = await client.post("/sync/gastos-senado", headers=auth_token(admin.id))
    assert r.status_code == 200
    assert anos == [date.today().year]
    # ano fora da faixa dos dados abertos é recusado antes de chamar a API
    assert (await client.post("/sync/gastos-senado?ano=1990", headers=auth_token(admin.id))).status_code == 422
    proximo = date.today().year + 1
    assert (await client.post(f"/sync/gastos-senado?ano={proximo}", headers=auth_token(admin.id))).status_code == 422
    assert anos == [date.today().year]


@pytest.mark.asyncio
async def test_pedido_anonimo_ou_rota_inexistente_nao_grava_auditoria(client, make_user, auth_token, monkeypatch):
    import app.services.sync_audit as sync_audit
    import app.workers.sync_noticias as sync_noticias

    gravados = []

    async def espiao(**kwargs):
        gravados.append(kwargs["source"])

    async def ok(**kwargs):
        return 1

    monkeypatch.setattr(sync_audit, "registrar_execucao", espiao)
    monkeypatch.setattr(sync_noticias, "_sync_noticias", ok)
    # sem token: rota inexistente (404), método errado (405), parâmetro inválido
    assert (await client.post("/sync/lixo-qualquer")).status_code == 404
    assert (await client.post("/sync/noticias?limit=abc")).status_code in (401, 422)
    admin = await make_user(email="admin@test.com", is_admin=True)
    cab = auth_token(admin.id)
    assert (await client.post("/sync/outro-lixo", headers=cab)).status_code == 404
    assert (await client.post("/sync/noticias?limit=999", headers=cab)).status_code == 422
    assert gravados == []
    # execução de verdade, por admin, continua registrada
    assert (await client.post("/sync/noticias", headers=cab)).status_code == 200
    assert gravados == ["noticias"]
