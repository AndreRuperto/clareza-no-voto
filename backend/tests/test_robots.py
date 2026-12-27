"""robots.txt da API e do site: só o meta-webindexer fica de fora (ADR 010)."""
from pathlib import Path
from urllib.robotparser import RobotFileParser

import pytest
from fastapi.testclient import TestClient

from app.main import app

SITE = Path(__file__).resolve().parents[2] / "frontend" / "public" / "robots.txt"


def _da_api() -> str:
    resposta = TestClient(app).get("/robots.txt")
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/plain")
    return resposta.text


def _do_site() -> str:
    return SITE.read_text(encoding="utf-8")


@pytest.mark.parametrize("ler", [_da_api, _do_site])
def test_so_o_meta_webindexer_fica_de_fora(ler):
    regras = RobotFileParser()
    regras.parse(ler().splitlines())
    assert not regras.can_fetch("meta-webindexer", "/politico/1")
    for robo in ("Googlebot", "facebookexternalhit", "OAI-SearchBot"):
        assert regras.can_fetch(robo, "/politico/1"), robo
