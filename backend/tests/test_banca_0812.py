"""Recomendações da banca de 08/12/2026 (régua 2.1.1): contrato de parâmetros em todo o router de políticos
(r135), datas validadas nas rotas de sync, retry só para erro passageiro (r137) e matriz de autorização (r138)."""
import pytest

pytestmark = pytest.mark.asyncio


# ---------- contrato de parâmetros (r135) ----------

@pytest.mark.parametrize("url", [
    "/politicos/total?foo=1",
    "/politicos/opcoes?foo=1",
    "/vereadores/count-by-state?foo=1",
    "/busca?q=lula&foo=1",
    "/municipios?uf=SP&foo=1",
])
async def test_parametro_desconhecido_da_422_em_todo_o_router(client, url):
    r = await client.get(url)
    assert r.status_code == 422
    assert "foo" in r.json()["detail"]


@pytest.mark.parametrize("url", [
    "/politicos?cargo=xyz",
    "/politicos/total?cargo=xyz",
    "/politicos?estado=XX",
    "/politicos/total?estado=sp",
])
async def test_cargo_e_estado_fora_da_lista_dao_422(client, url):
    assert (await client.get(url)).status_code == 422


async def test_cargo_e_estado_validos_continuam_funcionando(client):
    assert (await client.get("/politicos?cargo=deputado&estado=SP")).status_code == 200
    assert (await client.get("/politicos/total?cargo=vereador")).status_code == 200


async def test_sync_com_data_invalida_da_422(client, make_user, auth_token):
    admin = await make_user(email="admin@test.com", is_admin=True)
    r = await client.post("/sync/votacoes?data_inicio=31-02-2025", headers=auth_token(admin.id))
    assert r.status_code == 422


# ---------- retry só para erro passageiro e paginação com limite (r137) ----------

def test_so_erro_passageiro_repete_a_tarefa():
    import httpx

    import app.workers.sync_gastos as sg

    assert sg.deve_repetir(sg.ConsultasFalharam(2026, ["1"], 10))
    assert sg.deve_repetir(httpx.ConnectError("caiu"))
    assert not sg.deve_repetir(sg.QuedaSuspeita(2026, [("1", 10, 100)], 10))
    assert not sg.deve_repetir(ValueError("dado inválido"))


async def test_paginacao_para_no_limite(monkeypatch):
    import app.workers.sync_gastos as sg

    chamadas = []

    class Resposta:
        def raise_for_status(self):
            pass

        def json(self):
            return {"dados": [], "links": [{"rel": "next", "href": "x"}]}  # "next" para sempre

    class Cliente:
        def __init__(self, *a, **k):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *a):
            return False

        async def get(self, url, params=None):
            chamadas.append(params["pagina"])
            return Resposta()

    monkeypatch.setattr(sg.httpx, "AsyncClient", Cliente)
    monkeypatch.setattr(sg, "MAX_PAGINAS", 5)
    with pytest.raises(sg.PaginacaoSemFim):
        await sg.fetch_gastos_deputado("220544", 2026)
    assert chamadas == [1, 2, 3, 4, 5]


# ---------- autorização por matriz (r138) ----------

def _rotas():
    """Todas as APIRoute do app. Nas versões novas do FastAPI os routers incluídos ficam aninhados
    (original_router); antes vinham achatados em app.routes. O teste aceita as duas formas."""
    from fastapi.routing import APIRoute

    from app.main import app

    def achatar(rotas):
        for r in rotas:
            if isinstance(r, APIRoute):
                yield r
            elif getattr(r, "original_router", None) is not None:
                yield from achatar(r.original_router.routes)

    return list(achatar(app.routes))


def _usa(dependant, funcao) -> bool:
    return dependant.call is funcao or any(_usa(d, funcao) for d in dependant.dependencies)


def _protegida(path: str) -> bool:
    return path.startswith(("/admin", "/sync"))


def test_toda_rota_de_admin_e_sync_exige_admin():
    """Uma rota nova em /admin ou /sync sem get_admin_user faz este teste falhar."""
    from app.core.auth import get_admin_user

    rotas = [r for r in _rotas() if _protegida(r.path)]
    assert len(rotas) > 20
    sem_trava = [f"{sorted(r.methods)[0]} {r.path}" for r in rotas if not _usa(r.dependant, get_admin_user)]
    assert sem_trava == []


async def test_matriz_401_sem_token_e_403_para_usuario_comum(client, make_user, auth_token):
    import re

    comum = await make_user(email="comum@test.com")
    for rota in (r for r in _rotas() if _protegida(r.path)):
        metodo = sorted(rota.methods)[0]
        url = re.sub(r"\{[^}]+\}", "1", rota.path)
        sem_token = await client.request(metodo, url)
        assert sem_token.status_code == 401, f"{metodo} {url} sem token deu {sem_token.status_code}"
        usuario = await client.request(metodo, url, headers=auth_token(comum.id))
        assert usuario.status_code == 403, f"{metodo} {url} com usuário comum deu {usuario.status_code}"
