"""Testes do adaptador HTTP sem rede externa e sem credenciais reais."""

import unittest
from unittest.mock import patch

import httpx

from mcp_server.client import (
    ClarezaAPIError, ClarezaClient, api_url, compact, normalize_uf, require_range,
)


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def test_busca_encodes_query_and_uses_public_api(self):
        seen = []

        def responder(req):
            seen.append(req)
            return httpx.Response(200, json=[{"id": 1, "nome": "João"}])

        with patch.dict("os.environ", {"CLAREZA_API_URL": "http://127.0.0.1:8000"}):
            async with ClarezaClient(transport=httpx.MockTransport(responder), token="") as client:
                result = await client.get("/busca", {"q": "João & Maria"})
        self.assertEqual(result["dados"][0]["nome"], "João")
        self.assertEqual(seen[0].url.params["q"], "João & Maria")
        self.assertNotIn("Authorization", seen[0].headers)

    async def test_admin_requires_jwt(self):
        with patch.dict("os.environ", {"CLAREZA_API_URL": "http://127.0.0.1:8000"}):
            async with ClarezaClient(token="") as client:
                with self.assertRaisesRegex(ClarezaAPIError, "CLAREZA_MCP_TOKEN"):
                    await client.get("/admin/dados/cobertura", admin=True)

    async def test_write_is_disabled_by_default(self):
        with patch.dict("os.environ", {"CLAREZA_API_URL": "http://127.0.0.1:8000", "CLAREZA_MCP_ALLOW_WRITES": "0"}):
            async with ClarezaClient(token="fake-token") as client:
                with self.assertRaisesRegex(ClarezaAPIError, "bloqueada"):
                    await client.post_admin("/admin/sincronizacao/teste")

    async def test_admin_token_on_allowed_write(self):
        received = []

        def responder(req):
            received.append(req)
            return httpx.Response(202, json={"status": "iniciado"})

        with patch.dict("os.environ", {"CLAREZA_API_URL": "https://api.example.org", "CLAREZA_MCP_ALLOW_WRITES": "1"}):
            async with ClarezaClient(token="secret-token", transport=httpx.MockTransport(responder)) as client:
                result = await client.post_admin("/admin/sincronizacao/camara", {"dias": 3})
        self.assertEqual(result["dados"]["status"], "iniciado")
        self.assertEqual(received[0].headers["Authorization"], "Bearer secret-token")
        self.assertEqual(received[0].url.params["dias"], "3")

    async def test_errors_are_sanitized(self):
        transport = httpx.MockTransport(lambda req: httpx.Response(401, json={"detail": "SECRET"}))
        with patch.dict("os.environ", {"CLAREZA_API_URL": "http://127.0.0.1:8000"}):
            async with ClarezaClient(token="fake", transport=transport) as client:
                with self.assertRaisesRegex(ClarezaAPIError, "token inválido") as result:
                    await client.get("/admin/sincronizacao", admin=True)
        self.assertNotIn("SECRET", str(result.exception))


class ValidationTests(unittest.TestCase):
    def test_only_local_http(self):
        with patch.dict("os.environ", {"CLAREZA_API_URL": "http://evil.example/"}):
            with self.assertRaises(ValueError):
                api_url()
        with patch.dict("os.environ", {"CLAREZA_API_URL": "https://api.example.org/path"}):
            with self.assertRaises(ValueError):
                api_url()

    def test_uf(self):
        self.assertEqual(normalize_uf(" df "), "DF")
        with self.assertRaises(ValueError):
            normalize_uf("invalid")

    def test_range(self):
        with self.assertRaises(ValueError):
            require_range("limite", 101, 1, 100)

    def test_truncates_large_lists(self):
        result = compact(list(range(70)))
        self.assertEqual(len(result["dados"]), 50)
        self.assertTrue(result["truncado"])
        self.assertEqual(result["total_recebido"], 70)


if __name__ == "__main__":
    unittest.main()
