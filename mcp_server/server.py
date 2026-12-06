"""MCP stdio compartilhado pelo Claude Code e pelo Codex."""

from __future__ import annotations

from typing import Literal

try:
    # SDK Python v2
    from mcp.server import MCPServer
except ImportError:
    # SDK Python v1
    from mcp.server.fastmcp import FastMCP as MCPServer

from .client import ClarezaClient, normalize_uf, require_range

mcp = MCPServer("clareza-no-voto")

Recurso = Literal[
    "votacoes", "gastos", "presenca", "promessas", "etica", "indicadores",
    "indicadores-mandato", "noticias", "redes-sociais", "financiamento",
    "emendas", "processos",
]
Ranking = Literal["gastos", "presenca", "fidelidade", "emendas", "processos", "financiamento"]


@mcp.tool()
async def verificar_api() -> dict:
    """Verifica se a API do Clareza no Voto responde; útil antes de consultar dados."""
    async with ClarezaClient() as api:
        return await api.get("/health")


@mcp.tool()
async def resumo_base() -> dict:
    """Mostra totais públicos de políticos e gastos importados no banco."""
    async with ClarezaClient() as api:
        return await api.get("/dados/resumo")


@mcp.tool()
async def buscar_politicos(nome: str, limite: int = 20) -> dict:
    """Localiza políticos pelo nome. Use para obter o ID antes de abrir uma ficha."""
    if not 2 <= len(nome.strip()) <= 120:
        raise ValueError("nome deve ter entre 2 e 120 caracteres")
    require_range("limite", limite, 1, 50)
    async with ClarezaClient() as api:
        result = await api.get("/busca", {"q": nome.strip()})
    if isinstance(result["dados"], list):
        result["total_encontrado"] = result.get("total_recebido", len(result["dados"]))
        result["dados"] = result["dados"][:limite]
    return result


@mcp.tool()
async def listar_politicos(
    cargo: str | None = None, partido: str | None = None,
    uf: str | None = None, municipio: str | None = None,
    nome: str | None = None, pagina: int = 1, por_pagina: int = 20,
) -> dict:
    """Lista políticos com filtros de cargo, partido, estado e município; pagina resultados."""
    require_range("pagina", pagina, 1, 10000)
    require_range("por_pagina", por_pagina, 1, 100)
    params = {
        "cargo": cargo, "partido": partido, "estado": normalize_uf(uf),
        "municipio": municipio, "nome": nome, "page": pagina, "per_page": por_pagina,
    }
    async with ClarezaClient() as api:
        return await api.get("/politicos", params)


@mcp.tool()
async def consultar_politico(politico_id: int) -> dict:
    """Abre a ficha básica de um parlamentar ou outro político pelo ID interno."""
    require_range("politico_id", politico_id, 1, 2_147_483_647)
    async with ClarezaClient() as api:
        return await api.get(f"/politicos/{politico_id}")


@mcp.tool()
async def consultar_dados_politico(
    politico_id: int, recurso: Recurso, periodo: str = "mandato",
    ano: int | None = None, pagina: int = 1, por_pagina: int = 20,
) -> dict:
    """Consulta votações, gastos, presenças, promessas, ética, indicadores, notícias, redes sociais, financiamento, emendas ou processos. Não interprete registros judiciais como condenação."""
    require_range("politico_id", politico_id, 1, 2_147_483_647)
    params: dict = {}
    if recurso == "indicadores-mandato":
        if periodo != "mandato" and not (
            periodo.startswith("ano:") and len(periodo) == 8 and periodo[4:].isdigit()
        ):
            raise ValueError("periodo deve ser 'mandato' ou 'ano:AAAA'")
        params["periodo"] = periodo
    if recurso in ("financiamento", "emendas") and ano is not None:
        require_range("ano", ano, 1900, 2100)
        params["ano"] = ano
    if recurso in ("noticias", "votacoes", "gastos", "presenca"):
        # Essas rotas são paginadas; votações, gastos e presença trazem também um "resumo" de todos
        require_range("pagina", pagina, 1, 10000)
        require_range("por_pagina", por_pagina, 1, 50)
        params.update(page=pagina, per_page=por_pagina)
    async with ClarezaClient() as api:
        return await api.get(f"/politicos/{politico_id}/{recurso}", params)


@mcp.tool()
async def consultar_ranking(
    tipo: Ranking, limite: int = 10, casa: str | None = None,
    cargo: str | None = None, uf: str | None = None,
    partido: str | None = None, nome: str | None = None,
) -> dict:
    """Consulta ranking público por gastos, presença, fidelidade, emendas, processos ou financiamento. Rankings não equivalem a julgamento de mérito."""
    require_range("limite", limite, 1, 50)
    params = {"limit": limite, "casa": casa, "cargo": cargo,
              "uf": normalize_uf(uf), "partido": partido, "nome": nome}
    async with ClarezaClient() as api:
        return await api.get(f"/rankings/{tipo}", params)


@mcp.tool()
async def consultar_opcoes_filtro() -> dict:
    """Consulta cargos e partidos disponíveis para filtrar a base de políticos."""
    async with ClarezaClient() as api:
        return await api.get("/politicos/opcoes")


@mcp.tool()
async def consultar_municipios(uf: str) -> dict:
    """Lista municípios cadastrados para a UF informada."""
    async with ClarezaClient() as api:
        return await api.get("/municipios", {"uf": normalize_uf(uf)})


@mcp.tool()
async def consultar_cobertura(uf: str | None = None) -> dict:
    """ADMIN/LEITURA: auditoria de cobertura, lacunas e completude de dados por UF. Exige CLAREZA_MCP_TOKEN de administrador."""
    async with ClarezaClient() as api:
        return await api.get("/admin/dados/cobertura", {"uf": normalize_uf(uf)}, admin=True)


@mcp.tool()
async def consultar_sincronizacoes(limite: int = 30) -> dict:
    """ADMIN/LEITURA: jobs, últimas execuções, falhas e histórico. Exige token de administrador."""
    require_range("limite", limite, 1, 100)
    async with ClarezaClient() as api:
        return await api.get("/admin/sincronizacao", {"limite": limite}, admin=True)


@mcp.tool()
async def executar_sincronizacao(chave: str, confirmacao: str, dias: int | None = None) -> dict:
    """ADMIN/ESCRITA: dispara UM job existente, somente com token admin, CLAREZA_MCP_ALLOW_WRITES=1 e confirmacao='EXECUTAR'. Pode alterar dados; solicite aprovação explícita do usuário antes de usar."""
    if confirmacao != "EXECUTAR":
        raise ValueError("Informe confirmacao='EXECUTAR' após aprovação explícita do usuário")
    if not chave or len(chave) > 80 or not all(c.isascii() and (c.isalnum() or c in "_-" ) for c in chave):
        raise ValueError("Chave de job inválida")
    if dias is not None:
        require_range("dias", dias, 1, 1500)
    async with ClarezaClient() as api:
        return await api.post_admin(f"/admin/sincronizacao/{chave}", {"dias": dias})


if __name__ == "__main__":
    mcp.run(transport="stdio")
