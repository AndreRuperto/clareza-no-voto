import sys
from importlib.metadata import PackageNotFoundError
from pathlib import Path

from tests import ambiente


def test_le_versoes_fixadas_com_extras_comentario_e_outro_arquivo(tmp_path):
    (tmp_path / "requirements.txt").write_text("redis==5.1.0\nuvicorn[standard]==0.30.0\n", encoding="utf-8")
    dev = tmp_path / "dev.txt"
    dev.write_text("# só testes\n-r requirements.txt\npytest-httpx==0.32.0  # simula a rede\n", encoding="utf-8")
    assert ambiente.fixadas(dev) == {"redis": "5.1.0", "uvicorn": "0.30.0", "pytest-httpx": "0.32.0"}


def test_acusa_versao_diferente_e_pacote_ausente():
    def instalada(nome):
        if nome == "pytest-httpx":
            raise PackageNotFoundError(nome)
        return {"redis": "5.3.1", "httpx": "0.27.0"}[nome]

    faltas = ambiente.diferencas({"redis": "5.1.0", "httpx": "0.27.0", "pytest-httpx": "0.32.0"}, instalada)
    assert faltas == ["redis: o projeto pede 5.1.0, aqui está 5.3.1", "pytest-httpx: o projeto pede 0.32.0, aqui está não instalado"]


def test_acha_o_ambiente_da_pasta_principal_a_partir_de_uma_worktree(tmp_path):
    backend = tmp_path / ".claude" / "worktrees" / "x" / "backend"
    backend.mkdir(parents=True)
    python = tmp_path / ".venv" / "bin" / "python"
    python.parent.mkdir(parents=True)
    python.touch()
    assert ambiente.python_do_projeto(backend) == python


def test_aviso_diz_o_comando_certo_em_cada_caso():
    outro = Path("/repo/.venv/bin/python")
    assert f'"{outro}" -m pytest' in ambiente.aviso(["x"], outro)
    assert "python -m venv .venv" in ambiente.aviso(["x"], None)
    atual = Path(sys.prefix) / "bin" / "python"
    assert "desatualizado" in ambiente.aviso(["x"], atual)
