"""Limite de tentativas de login erradas, em memória.

Conta só as falhas, numa janela deslizante: 5 senhas erradas para o mesmo e-mail, ou 20 falhas do mesmo
IP em qualquer e-mail, bloqueiam novas tentativas até a falha mais antiga sair da janela. Um login certo
zera as falhas daquele e-mail. O limite por e-mail não depende do IP de propósito: trocar de IP não
recomeça a contagem. O custo é que alguém pode travar o login de um e-mail por 15 minutos.

Fica na memória do processo porque a API roda numa instância só. Com mais de uma instância, o contador
precisaria ir para o Redis, que o projeto já usa no Celery.
"""

import time
from collections import deque
from collections.abc import Callable

from starlette.requests import Request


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


JANELA_S = 15 * 60
por_email = LimiteTentativas(max_falhas=5, janela_s=JANELA_S)
por_ip = LimiteTentativas(max_falhas=20, janela_s=JANELA_S)


def limpar_tudo() -> None:
    por_email.limpar()
    por_ip.limpar()
