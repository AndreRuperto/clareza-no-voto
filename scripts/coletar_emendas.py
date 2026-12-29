"""Baixa as emendas do TransfereGov neste PC e manda para produção pelo `railway ssh` (ADR 012).

O site do governo bloqueia o servidor do Railway, mas responde a este PC. Não usa senha de banco:
quem escolhe o dono, confere e grava é `app.workers.importar_emendas`, dentro do servidor.

    python scripts/coletar_emendas.py                         # simula, ano anterior e corrente
    python scripts/coletar_emendas.py --anos 2023 2024        # simula outros anos
    python scripts/coletar_emendas.py --gravar                # grava em produção
"""
import argparse
import base64
import gzip
import json
import shutil
import subprocess
import sys
import textwrap
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
LOG = RAIZ / "logs" / "coletar_emendas.log"
FONTE = "https://api.transferegov.gestao.gov.br/transferenciasespeciais/plano_acao_especial"
PAGINA = 1000
# O Backend hiberna sem visitas (ADR 010); o worker tem o mesmo código e fica sempre ligado
SERVICO = "Celery Worker"
# Os campos que parse_emenda (backend/app/workers/sync_emendas.py) usa
CAMPOS = (
    "id_plano_acao", "codigo_plano_acao", "ano_plano_acao", "numero_emenda_parlamentar_plano_acao",
    "situacao_plano_acao", "valor_custeio_plano_acao", "valor_investimento_plano_acao",
    "cnpj_beneficiario_plano_acao", "nome_beneficiario_plano_acao", "uf_beneficiario_plano_acao",
    "codigo_descricao_areas_politicas_publicas_plano_acao", "nome_parlamentar_emenda_plano_acao",
)


def pagina(ano: int, inicio: int) -> list[dict]:
    url = FONTE + "?" + urllib.parse.urlencode({
        "ano_plano_acao": f"eq.{ano}", "select": ",".join(CAMPOS), "order": "id_plano_acao",
        "limit": PAGINA, "offset": inicio})
    for tentativa in range(3):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return json.load(r)
        except OSError:
            if tentativa == 2:
                raise
            time.sleep(5 * (tentativa + 1))
    return []


def baixar(ano: int) -> list[dict]:
    emendas: list[dict] = []
    while lote := pagina(ano, len(emendas)):
        emendas += lote
    return emendas


def empacotar(anos: list[int], emendas: list[dict]) -> bytes:
    corpo = json.dumps({"anos": anos, "emendas": emendas}, ensure_ascii=False, separators=(",", ":")).encode()
    linhas = textwrap.wrap(base64.b64encode(gzip.compress(corpo)).decode(), 1000)
    return ("\n".join([*linhas, "FIM"]) + "\n").encode()


def enviar(pacote: bytes, opcoes: list[str]) -> dict:
    railway = shutil.which("railway")
    if not railway:
        raise RuntimeError("Comando railway não encontrado neste PC")
    comando = " ".join(["python -m app.workers.importar_emendas", *opcoes])
    r = subprocess.run([railway, "ssh", "--service", SERVICO, "--", comando], input=pacote, cwd=RAIZ,
                       capture_output=True, timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    saida = r.stdout.decode("utf-8", "replace")
    for linha in saida.splitlines():
        if linha.startswith("RESULTADO "):
            return json.loads(linha.removeprefix("RESULTADO "))
    raise RuntimeError(f"O servidor não respondeu (código {r.returncode}): "
                       + (saida + r.stderr.decode("utf-8", "replace"))[-800:])


def main() -> int:
    ano = date.today().year
    args = argparse.ArgumentParser(description="Coleta as emendas e manda para produção")
    args.add_argument("--anos", type=int, nargs="+", default=[ano - 1, ano])
    args.add_argument("--gravar", action="store_true", help="sem isto, só simula")
    args.add_argument("--max-trocas", type=int, help="aceita mais mudanças de dono do que o normal")
    a = args.parse_args()

    opcoes = ["--gravar"] if a.gravar else []
    if a.max_trocas is not None:
        opcoes += ["--max-trocas", str(a.max_trocas)]
    try:
        with ThreadPoolExecutor(2) as t:
            emendas = [e for lote in t.map(baixar, a.anos) for e in lote]
        resumo = enviar(empacotar(a.anos, emendas), opcoes)
    except Exception as e:  # noqa: BLE001: a tarefa agendada não tem tela, então todo erro vai para o log
        resumo = {"erro": f"{type(e).__name__}: {e}"}

    LOG.parent.mkdir(exist_ok=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {json.dumps(resumo, ensure_ascii=False)}\n")
    print(json.dumps(resumo, ensure_ascii=False, indent=2))
    return 1 if "erro" in resumo else 0


if __name__ == "__main__":
    sys.exit(main())
