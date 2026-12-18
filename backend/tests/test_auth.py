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
    assert response.status_code == 409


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


@pytest.mark.asyncio
async def test_register_senha_curta_422(client: AsyncClient):
    response = await client.post("/auth/register", json={
        "email": "curta@example.com", "senha": "1234567", "nome": "Curta"
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_register_senha_longa_demais_422(client: AsyncClient):
    # o bcrypt só usa os primeiros 72 bytes; acima disso a senha é recusada, não cortada em silêncio
    response = await client.post("/auth/register", json={
        "email": "longa@example.com", "senha": "é" * 40, "nome": "Longa"
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_senha_enorme_422(client: AsyncClient):
    response = await client.post("/auth/login", json={
        "email": "x@example.com", "senha": "a" * 10_000
    })
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_login_sexta_tentativa_errada_429(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "alvo@example.com", "senha": "securepassword123", "nome": "Alvo"
    })
    for _ in range(5):
        r = await client.post("/auth/login", json={"email": "alvo@example.com", "senha": "errada123"})
        assert r.status_code == 401
    r = await client.post("/auth/login", json={"email": "alvo@example.com", "senha": "securepassword123"})
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0


@pytest.mark.asyncio
async def test_login_certo_zera_as_falhas(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "zera@example.com", "senha": "securepassword123", "nome": "Zera"
    })
    for _ in range(4):
        await client.post("/auth/login", json={"email": "zera@example.com", "senha": "errada123"})
    ok = await client.post("/auth/login", json={"email": "zera@example.com", "senha": "securepassword123"})
    assert ok.status_code == 200
    for _ in range(4):
        r = await client.post("/auth/login", json={"email": "zera@example.com", "senha": "errada123"})
        assert r.status_code == 401


@pytest.mark.asyncio
async def test_limite_por_ip_em_varios_emails(client: AsyncClient):
    # trocar de e-mail não escapa do limite: o mesmo IP tem um teto próprio
    for i in range(20):
        r = await client.post("/auth/login", json={"email": f"u{i}@example.com", "senha": "errada123"})
        assert r.status_code == 401
    r = await client.post("/auth/login", json={"email": "outro@example.com", "senha": "errada123"})
    assert r.status_code == 429


def test_limitador_libera_depois_da_janela():
    from app.core.limite_login import LimiteTentativas

    agora = [1000.0]
    lim = LimiteTentativas(max_falhas=2, janela_s=60, relogio=lambda: agora[0])
    lim.registrar_falha("k")
    lim.registrar_falha("k")
    assert lim.bloqueado("k") > 0
    agora[0] += 61
    assert lim.bloqueado("k") == 0


def test_ip_do_cliente_usa_o_ultimo_x_forwarded_for():
    from starlette.requests import Request

    from app.core.limite_login import ip_do_cliente

    def req(headers):
        return Request({"type": "http", "headers": headers, "client": ("10.0.0.1", 1)})

    # o primeiro item é o que o cliente mandou (forjável); o último foi o proxy que pôs
    assert ip_do_cliente(req([(b"x-forwarded-for", b"1.1.1.1, 200.1.2.3")])) == "200.1.2.3"
    assert ip_do_cliente(req([])) == "10.0.0.1"


@pytest.mark.asyncio
async def test_trocar_de_ip_nao_zera_o_limite_do_email(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "ipvar@example.com", "senha": "securepassword123", "nome": "Ip"
    })
    for i in range(5):
        await client.post("/auth/login", json={"email": "ipvar@example.com", "senha": "errada123"},
                          headers={"X-Forwarded-For": f"200.0.0.{i}"})
    r = await client.post("/auth/login", json={"email": "ipvar@example.com", "senha": "securepassword123"},
                          headers={"X-Forwarded-For": "200.0.0.99"})
    assert r.status_code == 429


@pytest.mark.asyncio
async def test_cadastro_tem_limite_por_ip(client: AsyncClient):
    # uma rajada de cadastros do mesmo IP é cortada; outro IP continua cadastrando
    from app.core import limite_login

    teto = limite_login.cadastro_por_ip.max_falhas
    for i in range(teto):
        r = await client.post("/auth/register", json={
            "email": f"rajada{i}@example.com", "senha": "securepassword123", "nome": "Rajada"
        }, headers={"X-Forwarded-For": "200.9.9.9"})
        assert r.status_code == 201
    r = await client.post("/auth/register", json={
        "email": "mais-um@example.com", "senha": "securepassword123", "nome": "Rajada"
    }, headers={"X-Forwarded-For": "200.9.9.9"})
    assert r.status_code == 429
    assert int(r.headers["Retry-After"]) > 0
    r = await client.post("/auth/register", json={
        "email": "outro-ip@example.com", "senha": "securepassword123", "nome": "Outro"
    }, headers={"X-Forwarded-For": "200.9.9.10"})
    assert r.status_code == 201


@pytest.mark.asyncio
async def test_bcrypt_roda_fora_do_event_loop(client: AsyncClient, monkeypatch):
    # bcrypt é lento e síncrono: rodando na thread do event loop, trava todas as rotas
    import threading

    from app.api.routes import auth as rota_auth

    threads = []
    hash_original, verificar_original = rota_auth.hash_password, rota_auth.verify_password

    def hash_espiao(senha):
        threads.append(threading.current_thread())
        return hash_original(senha)

    def verificar_espiao(senha, h):
        threads.append(threading.current_thread())
        return verificar_original(senha, h)

    monkeypatch.setattr(rota_auth, "hash_password", hash_espiao)
    monkeypatch.setattr(rota_auth, "verify_password", verificar_espiao)
    await client.post("/auth/register", json={
        "email": "thread@example.com", "senha": "securepassword123", "nome": "Thread"
    })
    await client.post("/auth/login", json={"email": "thread@example.com", "senha": "securepassword123"})
    assert len(threads) == 2
    assert all(t is not threading.main_thread() for t in threads)
