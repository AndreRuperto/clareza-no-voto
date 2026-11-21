"""Cliente restrito à API Clareza no Voto. Não acessa o banco nem URLs arbitrárias."""

from __future__ import annotations

import os
from typing import Any
from urllib.parse import urlsplit

import httpx

MAX_ITEMS = 50


class ClarezaAPIError(RuntimeError):
    """Erro legível, sem divulgar token ou URL interna em logs."""


def api_url() -> str:
    raw = os.getenv("CLAREZA_API_URL", "http://127.0.0.1:8000").strip().rstrip("/")
    parsed = urlsplit(raw)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("CLAREZA_API_URL deve ser uma URL http(s) válida")
    if parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ("", "/"):
        raise ValueError("CLAREZA_API_URL deve conter somente origem, sem credenciais, caminho ou query")
    if parsed.scheme == "http" and parsed.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Use HTTPS ao acessar uma API fora do computador local")
    return raw


def require_range(name: str, value: int, minimum: int, maximum: int) -> None:
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} deve estar entre {minimum} e {maximum}")


def normalize_uf(uf: str | None) -> str | None:
    if uf is None:
        return None
    value = uf.strip().upper()
    if len(value) != 2 or not value.isalpha() or not value.isascii():
        raise ValueError("UF deve conter duas letras (ex.: DF ou SP)")
    return value


def compact(data: Any) -> dict[str, Any]:
    """Limita listas para evitar respostas gigantes aos agentes de IA."""
    if isinstance(data, list) and len(data) > MAX_ITEMS:
        return {"dados": data[:MAX_ITEMS], "total_recebido": len(data), "truncado": True}
    return {"dados": data, "truncado": False}


class ClarezaClient:
    def __init__(self, *, transport: httpx.AsyncBaseTransport | None = None, token: str | None = None):
        self._token = token if token is not None else os.getenv("CLAREZA_MCP_TOKEN", "").strip()
        headers = {"Accept": "application/json"}
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        self._client = httpx.AsyncClient(
            base_url=api_url(), headers=headers, timeout=15, follow_redirects=False,
            transport=transport,
        )

    async def __aenter__(self) -> "ClarezaClient":
        return self

    async def __aexit__(self, *_exc: object) -> None:
        await self._client.aclose()

    async def request(self, path: str, params: dict[str, Any] | None = None, *, method: str = "GET", admin: bool = False) -> Any:
        if not path.startswith("/") or path.startswith("//") or "://" in path:
            raise ValueError("Caminho de API inválido")
        if admin and not self._token:
            raise ClarezaAPIError("Configure CLAREZA_MCP_TOKEN com um JWT de administrador")
        clean = {k: v for k, v in (params or {}).items() if v is not None}
        try:
            response = await self._client.request(method, path, params=clean)
        except httpx.RequestError as exc:
            raise ClarezaAPIError("API indisponível; confira CLAREZA_API_URL e se o backend está ligado") from exc
        if response.status_code >= 400:
            reasons = {
                401: "token inválido ou expirado",
                403: "a conta não tem permissão de administrador",
                404: "recurso não encontrado",
                409: "sincronização já em andamento",
                422: "parâmetros rejeitados pela API",
            }
            raise ClarezaAPIError(f"API retornou HTTP {response.status_code}: {reasons.get(response.status_code, 'falha na requisição')}")
        try:
            return response.json()
        except ValueError as exc:
            raise ClarezaAPIError("A API retornou um corpo que não é JSON") from exc

    async def get(self, path: str, params: dict[str, Any] | None = None, *, admin: bool = False) -> dict[str, Any]:
        data = await self.request(path, params, admin=admin)
        return {"origem": f"{api_url()}{path}", **compact(data)}

    async def post_admin(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        if os.getenv("CLAREZA_MCP_ALLOW_WRITES", "0") != "1":
            raise ClarezaAPIError("Execução bloqueada: defina CLAREZA_MCP_ALLOW_WRITES=1 explicitamente")
        data = await self.request(path, params, method="POST", admin=True)
        return {"origem": f"{api_url()}{path}", "dados": data}
