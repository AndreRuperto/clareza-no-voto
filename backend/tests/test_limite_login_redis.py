"""Limite de login no Redis (recomendação r118 da banca): vale entre réplicas, sobrevive a reinício
e, se o Redis cair, o login continua com o limite na memória do processo."""
import os

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core import limite_login
from app.core.limite_login import Limite, LimiteRedis

TEST_REDIS_URL = os.getenv("TEST_REDIS_URL")
precisa_redis = pytest.mark.skipif(not TEST_REDIS_URL, reason="defina TEST_REDIS_URL para rodar no Redis")


class RedisForaDoAr:
    """Cliente que falha em tudo, como um Redis desligado; conta quantas vezes foi chamado."""

    def __init__(self):
        self.chamadas = 0

    def pipeline(self, transaction=True):
        self.chamadas += 1
        raise RedisConnectionError("sem Redis")

    async def delete(self, *chaves):
        self.chamadas += 1
        raise RedisConnectionError("sem Redis")


async def test_sem_redis_o_limite_cai_para_a_memoria():
    agora = [0.0]
    fora = RedisForaDoAr()
    lim = Limite("t", max_falhas=2, janela_s=60, cliente=fora, relogio=lambda: agora[0])
    await lim.registrar_falha("a@b.com")
    await lim.registrar_falha("a@b.com")
    assert await lim.bloqueado("a@b.com") > 0  # contou na memória
    # depois da primeira falha, não insiste no Redis a cada pedido
    assert fora.chamadas == 1
    agora[0] += limite_login.ESPERA_REDIS_S
    await lim.bloqueado("a@b.com")
    assert fora.chamadas == 2  # passou a espera: tenta o Redis de novo


async def test_login_continua_funcionando_com_redis_fora(client):
    limite_login.usar_cliente(RedisForaDoAr())
    await client.post("/auth/register", json={
        "email": "semredis@example.com", "senha": "securepassword123", "nome": "Sem Redis"
    })
    r = await client.post("/auth/login", json={"email": "semredis@example.com", "senha": "securepassword123"})
    assert r.status_code == 200
    for _ in range(5):
        await client.post("/auth/login", json={"email": "semredis@example.com", "senha": "errada123"})
    r = await client.post("/auth/login", json={"email": "semredis@example.com", "senha": "securepassword123"})
    assert r.status_code == 429


@pytest.fixture
async def redis_cliente():
    import redis.asyncio as redis_async

    cliente = redis_async.from_url(TEST_REDIS_URL)
    chaves = [k async for k in cliente.scan_iter(match="teste-limite:*")]
    if chaves:
        await cliente.delete(*chaves)
    yield cliente
    chaves = [k async for k in cliente.scan_iter(match="teste-limite:*")]
    if chaves:
        await cliente.delete(*chaves)
    await cliente.aclose()


@precisa_redis
async def test_falhas_valem_entre_replicas_e_depois_de_reiniciar(redis_cliente):
    replica_a = LimiteRedis(redis_cliente, "teste-limite", max_falhas=3, janela_s=60)
    replica_b = LimiteRedis(redis_cliente, "teste-limite", max_falhas=3, janela_s=60)
    await replica_a.registrar_falha("alvo@example.com")
    await replica_b.registrar_falha("alvo@example.com")
    assert await replica_a.bloqueado("alvo@example.com") == 0
    await replica_a.registrar_falha("alvo@example.com")
    assert await replica_b.bloqueado("alvo@example.com") > 0
    # "reinício": uma instância nova, sem nada na memória, enxerga as mesmas falhas
    nova = LimiteRedis(redis_cliente, "teste-limite", max_falhas=3, janela_s=60)
    espera = await nova.bloqueado("alvo@example.com")
    assert 0 < espera <= 61
    await nova.zerar("alvo@example.com")
    assert await replica_a.bloqueado("alvo@example.com") == 0


@precisa_redis
async def test_janela_deslizante_e_expiracao_no_redis(redis_cliente):
    agora = [1_000_000.0]
    lim = LimiteRedis(redis_cliente, "teste-limite", max_falhas=2, janela_s=60, relogio=lambda: agora[0])
    await lim.registrar_falha("k@example.com")
    agora[0] += 30
    await lim.registrar_falha("k@example.com")
    assert await lim.bloqueado("k@example.com") == 31  # a mais antiga sai em 30 s (+1)
    agora[0] += 31
    assert await lim.bloqueado("k@example.com") == 0
    chaves = [k async for k in redis_cliente.scan_iter(match="teste-limite:*")]
    assert len(chaves) == 1
    assert b"k@example.com" not in chaves[0]  # o e-mail entra como hash
    assert 0 < await redis_cliente.ttl(chaves[0]) <= 61
