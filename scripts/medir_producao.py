"""Mede a API pública em produção e grava o JSON bruto em docs/measurements/.

Os números do README saem daqui, não de contas à mão. Só lê endpoints públicos (nada de admin).

    python scripts/medir_producao.py --rotulo antes-da-correcao
    python scripts/medir_producao.py --api http://localhost:8000 --amostra 20

O que mede:
- totais do banco (`/dados/resumo`);
- gastos da Câmara por ano numa amostra fixa de deputados: o ranking de gastos (`/rankings/gastos`,
  todos os deputados) ordenado pelo id, um a cada N, para a amostra não depender de quem gasta mais;
- quantos deputados da amostra têm o ano completo (pelo menos MINIMO_LANCAMENTOS lançamentos; com
  menos que isso são notas de dezembro que caíram no ano seguinte, não o ano em si);
- mediana do total anual entre quem tem o ano completo e quantos totais anuais são negativos;
- tempo de resposta da ficha de gastos (`/politicos/{id}/gastos`): p50 e p95 das chamadas da amostra.
  Até 06/12/2026 a rota devolvia todos os gastos; depois, a primeira página (50) com o resumo de todos.
  Os tempos de antes e de depois não são comparáveis.
"""
from __future__ import annotations

import argparse
import collections
import json
import statistics
import subprocess
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

API = "https://clareza-no-voto-api.up.railway.app"
MINIMO_LANCAMENTOS = 20
ANOS = ("2023", "2024", "2025", "2026")
RAIZ = Path(__file__).resolve().parents[1]


def _get(api: str, caminho: str) -> tuple[object, float]:
    inicio = time.perf_counter()
    with urllib.request.urlopen(api + caminho, timeout=90) as r:
        corpo = json.load(r)
    return corpo, (time.perf_counter() - inicio) * 1000


def _percentil(valores: list[float], p: float) -> float:
    ordenados = sorted(valores)
    k = (len(ordenados) - 1) * p
    baixo, alto = int(k), min(int(k) + 1, len(ordenados) - 1)
    return ordenados[baixo] + (ordenados[alto] - ordenados[baixo]) * (k - baixo)


def _commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=RAIZ, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def medir(api: str, tamanho: int) -> dict:
    resumo, _ = _get(api, "/dados/resumo")
    ranking, _ = _get(api, "/rankings/gastos?limit=1000&casa=camara")
    deputados = sorted(ranking, key=lambda d: d["id"])
    passo = max(1, len(deputados) // tamanho)
    amostra = deputados[::passo][:tamanho]

    por_deputado, tempos = [], []
    for d in amostra:
        corpo, ms = _get(api, f"/politicos/{d['id']}/gastos")
        tempos.append(ms)
        lanc, soma = collections.Counter(), collections.Counter()
        if isinstance(corpo, list):
            # API antiga: a rota devolvia todos os gastos de uma vez
            for g in corpo:
                ano = str(g.get("data") or "")[:4]
                lanc[ano] += 1
                soma[ano] += float(g.get("valor") or 0)
        else:
            # API paginada (06/12/2026): o resumo de cada ano vem pronto, filtrando pela data do documento
            for a in ANOS:
                ano, _ = _get(api, f"/politicos/{d['id']}/gastos?data_inicio={a}-01-01&data_fim={a}-12-31&per_page=1")
                lanc[a] = ano["resumo"]["quantidade"]
                soma[a] = ano["resumo"]["valor_total"]
        por_deputado.append({
            "id": d["id"], "nome": d["nome"],
            "lancamentos": {a: lanc[a] for a in ANOS},
            "total": {a: round(soma[a], 2) for a in ANOS},
        })

    por_ano = {}
    for a in ANOS:
        completos = [p["total"][a] for p in por_deputado if p["lancamentos"][a] >= MINIMO_LANCAMENTOS]
        por_ano[a] = {
            "deputados_com_ano_completo": len(completos),
            "mediana_total": round(statistics.median(completos), 2) if completos else None,
            "totais_negativos": sum(1 for p in por_deputado if p["total"][a] < 0),
        }

    return {
        "medido_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "api": api,
        "commit_local": _commit(),
        "metodo": {
            "amostra": f"{len(amostra)} de {len(deputados)} deputados do ranking de gastos, ordenados por id, um a cada {passo}",
            "ano_completo": f"pelo menos {MINIMO_LANCAMENTOS} lançamentos no ano (pela data do documento)",
            "tempo": f"uma chamada por deputado da amostra, em sequência, de {api}",
        },
        "resumo": resumo,
        "gastos_por_ano": por_ano,
        "ficha_de_gastos_ms": {"chamadas": len(tempos), "p50": round(_percentil(tempos, .5)),
                               "p95": round(_percentil(tempos, .95))},
        "amostra": por_deputado,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--api", default=API)
    ap.add_argument("--amostra", type=int, default=40)
    ap.add_argument("--rotulo", default="producao", help="vai no nome do arquivo")
    ap.add_argument("--saida", type=Path, default=RAIZ / "docs" / "measurements")
    args = ap.parse_args()

    dados = medir(args.api.rstrip("/"), args.amostra)
    dados["rotulo"] = args.rotulo
    args.saida.mkdir(parents=True, exist_ok=True)
    agora = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H%M")
    arquivo = args.saida / f"{agora}-{args.rotulo}.json"
    arquivo.write_text(json.dumps(dados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    n = args.amostra
    print(f"{arquivo.relative_to(RAIZ)}")
    print(f"políticos: {dados['resumo'].get('total_politicos')}  gastos: {dados['resumo'].get('gastos')}")
    print("| Ano | Deputados com o ano completo | Mediana do total | Totais negativos |")
    print("|---|---|---|---|")
    for a, v in dados["gastos_por_ano"].items():
        mediana = f"R$ {v['mediana_total']:,.0f}".replace(",", ".") if v["mediana_total"] is not None else "—"
        print(f"| {a} | {v['deputados_com_ano_completo']} de {n} | {mediana} | {v['totais_negativos']} |")
    t = dados["ficha_de_gastos_ms"]
    print(f"ficha de gastos: p50 {t['p50']} ms, p95 {t['p95']} ms ({t['chamadas']} chamadas)")


if __name__ == "__main__":
    main()
