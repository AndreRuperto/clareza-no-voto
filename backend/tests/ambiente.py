"""Recusa rodar os testes fora do ambiente do projeto.

Com o Python do PC, de bibliotecas mais velhas, os testes acusavam falhas que não existem (fixture httpx_mock ausente,
redis incompatível). Aconteceu em três sessões entre 10/11 e 09/12/2026. Só usa a biblioteca padrão, porque roda antes
de tudo.
"""

import re
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
FIXADA = re.compile(r"^([A-Za-z0-9._-]+)(?:\[[^\]]*\])?==([^\s;#]+)")


def fixadas(arquivo: Path) -> dict[str, str]:
    """As versões exatas do arquivo de requisitos, seguindo os `-r`."""
    saida: dict[str, str] = {}
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if linha.startswith("-r "):
            saida |= fixadas(arquivo.parent / linha[3:].strip())
        elif achado := FIXADA.match(linha):
            saida[achado[1]] = achado[2]
    return saida


def diferencas(requisitos: dict[str, str], instalada=version) -> list[str]:
    saida = []
    for nome, pedida in requisitos.items():
        try:
            tem = instalada(nome)
        except PackageNotFoundError:
            tem = "não instalado"
        if tem != pedida:
            saida.append(f"{nome}: o projeto pede {pedida}, aqui está {tem}")
    return saida


def python_do_projeto(pasta: Path = BACKEND) -> Path | None:
    """O Python do .venv do repositório. Numa worktree, sobe até o da pasta principal."""
    for base in (pasta, *pasta.parents):
        for relativo in ("Scripts/python.exe", "bin/python"):
            if (base / ".venv" / relativo).is_file():
                return base / ".venv" / relativo
    return None


def aviso(faltas: list[str], python: Path | None) -> str:
    linhas = [f"Testes parados: {sys.executable} não tem as versões do projeto.", *(f"  - {f}" for f in faltas), ""]
    requisitos = BACKEND / "requirements-dev.txt"
    if python is None:
        linhas += ["Crie o ambiente do projeto na raiz do repositório (Python 3.12):", "  python -m venv .venv",
                   "Depois, com o Python de dentro do .venv:", f'  python -m pip install -r "{requisitos}"']
    elif Path(sys.prefix).resolve() == python.parents[1].resolve():
        linhas += ["O ambiente do projeto está desatualizado. Atualize com:", f'  "{python}" -m pip install -r "{requisitos}"']
    else:
        linhas += ["Use o Python do projeto, na pasta backend:", f'  "{python}" -m pytest -q']
    return "\n".join(linhas)


def conferir() -> str | None:
    """O aviso para parar os testes, ou None se o ambiente está certo."""
    faltas = diferencas(fixadas(BACKEND / "requirements-dev.txt"))
    return aviso(faltas, python_do_projeto()) if faltas else None
