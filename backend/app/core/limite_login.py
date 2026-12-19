"""Limite de tentativas de login erradas, guardado no Redis.

Conta só as falhas, numa janela deslizante: 5 senhas erradas para o mesmo e-mail, ou 20 falhas do mesmo
IP em qualquer e-mail, bloqueiam novas tentativas até a falha mais antiga sair da janela. Um login certo
zera as falhas daquele e-mail. O limite por e-mail não depende do IP de propósito: trocar de IP não
recomeça a contagem. O custo é que alguém pode travar o login de um e-mail por 15 minutos.

O contador fica no Redis que o projeto já usa como fila do Celery: sobrevive a reinício da API e vale
para todas as réplicas. Cada chave é um sorted set com o horário de cada falha, e expira sozinha depois
da janela. O e-mail entra na chave como hash, para não deixar endereço em texto no Redis.

Se o Redis não responder, o login não para: o limite cai para a memória do processo (o comportamento
antigo) e tenta o Redis de novo depois de ``ESPERA_REDIS_S``. Entre a conferência e o registro da falha
não há trava, então pedidos simultâneos podem passar um pouco do teto; para senha, isso não muda nada.
"""

import hashlib
import logging
import time
import uuid
from collections import deque
from collections.abc import Callable

import redis.asyncio as redis_async
from redis.exceptions import RedisError
from starlette.requests import Request

from app.core.config import settings

logger = logging.getLogger(__name__)

JANELA_S = 15 * 60
ESPERA_REDIS_S = 30.0


def ip_do_cliente(request: Request) -> str:
    """IP de quem fez o pedido.

    Atrás do proxy do Railway, ``request.client`` é o próprio proxy. O proxy acrescenta o IP real no
    fim do X-Forwarded-For; os itens anteriores vêm do cliente e podem ser inventados, então vale só o último.
    """
    encaminhado = request.headers.get("x-forwarded-for")
    if encaminhado:
        ultimo = encaminhado.split(",")[-1].strip()
        if ultimo:
            return ultimo
    return request.client.host if request.client else "desconhecido"


class LimiteTentativas:
    """Contador em memória: a reserva para quando o Redis está fora do ar."""

    def __init__(self, max_falhas: int, janela_s: float, relogio: Callable[[], float] = time.monotonic):
        self.max_falhas = max_falhas
        self.janela_s = janela_s
        self._relogio = relogio
        self._falhas: dict[str, deque[float]] = {}

    def _recentes(self, chave: str) -> deque[float]:
        fila = self._falhas.get(chave)
        if fila is None:
            return deque()
        limite = self._relogio() - self.janela_s
        while fila and fila[0] <= limite:
            fila.popleft()
        if not fila:
            del self._falhas[chave]
        return fila

    def bloqueado(self, chave: str) -> int:
        """Segundos até liberar (0 se a chave pode tentar)."""
        fila = self._recentes(chave)
        if len(fila) < self.max_falhas:
            return 0
        return max(1, int(fila[0] + self.janela_s - self._relogio()) + 1)

    def registrar_falha(self, chave: str) -> None:
        self._recentes(chave)
        self._falhas.setdefault(chave, deque()).append(self._relogio())

    def zerar(self, chave: str) -> None:
        self._falhas.pop(chave, None)

    def limpar(self) -> None:
        self._falhas.clear()


class LimiteRedis:
    """O mesmo contador num sorted set do Redis por chave (membro único, nota = horário da falha)."""

    def __init__(self, cliente, prefixo: str, max_falhas: int, janela_s: float,
                 relogio: Callable[[], float] = time.time):
        self.cliente = cliente
        self.prefixo = prefixo
        self.max_falhas = max_falhas
        self.janela_s = janela_s
        # Relógio de parede, não monotonic: as réplicas precisam concordar sobre o horário das falhas
        self._relogio = relogio

    def _chave(self, chave: str) -> str:
        return f"{self.prefixo}:{hashlib.sha256(chave.encode()).hexdigest()}"

    async def bloqueado(self, chave: str) -> int:
        """Segundos até liberar (0 se a chave pode tentar)."""
        agora = self._relogio()
        k = self._chave(chave)
        async with self.cliente.pipeline(transaction=True) as pipe:
            pipe.zremrangebyscore(k, "-inf", agora - self.janela_s)
            pipe.zcard(k)
            pipe.zrange(k, 0, 0, withscores=True)
            _, total, mais_antiga = await pipe.execute()
        if total < self.max_falhas or not mais_antiga:
            return 0
        return max(1, int(mais_antiga[0][1] + self.janela_s - agora) + 1)

    async def registrar_falha(self, chave: str) -> None:
        agora = self._relogio()
        k = self._chave(chave)
        async with self.cliente.pipeline(transaction=True) as pipe:
            pipe.zremrangebyscore(k, "-inf", agora - self.janela_s)
            pipe.zadd(k, {f"{agora}:{uuid.uuid4().hex}": agora})
            pipe.expire(k, int(self.janela_s) + 1)
            await pipe.execute()

    async def zerar(self, chave: str) -> None:
        await self.cliente.delete(self._chave(chave))


class Limite:
    """O limite que a rota usa: Redis quando responde, memória do processo quando falha."""

    def __init__(self, prefixo: str, max_falhas: int, janela_s: float, cliente=None,
                 relogio: Callable[[], float] = time.monotonic):
        self.prefixo = prefixo
        self.max_falhas = max_falhas
        self.janela_s = janela_s
        self.memoria = LimiteTentativas(max_falhas, janela_s)
        self._relogio = relogio
        self.redis: LimiteRedis | None = None
        self._redis_fora_ate = 0.0
        self.usar_cliente(cliente)

    def usar_cliente(self, cliente) -> None:
        self.redis = (
            LimiteRedis(cliente, self.prefixo, self.max_falhas, self.janela_s) if cliente is not None else None
        )
        self._redis_fora_ate = 0.0

    def _redis_disponivel(self) -> bool:
        return self.redis is not None and self._relogio() >= self._redis_fora_ate

    def _redis_falhou(self, erro: Exception) -> None:
        self._redis_fora_ate = self._relogio() + ESPERA_REDIS_S
        logger.warning("Limite de login sem Redis (%s); usando a memória do processo por %ss",
                       type(erro).__name__, int(ESPERA_REDIS_S))

    async def bloqueado(self, chave: str) -> int:
        if self._redis_disponivel():
            try:
                return await self.redis.bloqueado(chave)
            except (RedisError, OSError) as erro:
                self._redis_falhou(erro)
        return self.memoria.bloqueado(chave)

    async def registrar_falha(self, chave: str) -> None:
        if self._redis_disponivel():
            try:
                await self.redis.registrar_falha(chave)
                return
            except (RedisError, OSError) as erro:
                self._redis_falhou(erro)
        self.memoria.registrar_falha(chave)

    async def zerar(self, chave: str) -> None:
        self.memoria.zerar(chave)
        if self._redis_disponivel():
            try:
                await self.redis.zerar(chave)
            except (RedisError, OSError) as erro:
                self._redis_falhou(erro)


def _cliente_padrao():
    # Prazos curtos: com o Redis fora do ar, o login espera no máximo isso antes de cair para a memória
    return redis_async.from_url(settings.REDIS_URL, socket_connect_timeout=1, socket_timeout=1)


_cliente = _cliente_padrao()
por_email = Limite("login:falhas:email", max_falhas=5, janela_s=JANELA_S, cliente=_cliente)
por_ip = Limite("login:falhas:ip", max_falhas=20, janela_s=JANELA_S, cliente=_cliente)
# Cadastro: aqui cada tentativa conta (não só as falhas), para cortar rajadas de contas e de bcrypt
cadastro_por_ip = Limite("cadastro:ip", max_falhas=10, janela_s=60 * 60, cliente=_cliente)


def usar_cliente(cliente) -> None:
    """Troca o Redis dos limites (``None`` = só memória, como nos testes sem Redis)."""
    por_email.usar_cliente(cliente)
    por_ip.usar_cliente(cliente)
    cadastro_por_ip.usar_cliente(cliente)


def limpar_tudo() -> None:
    por_email.memoria.limpar()
    por_ip.memoria.limpar()
    cadastro_por_ip.memoria.limpar()
