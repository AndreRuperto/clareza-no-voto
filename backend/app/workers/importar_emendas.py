"""Recebe as emendas baixadas em outra máquina e grava no banco (ADR 012).

O TransfereGov bloqueia o servidor, então quem baixa é o PC (`scripts/coletar_emendas.py`), que manda
os dados pela entrada padrão do `railway ssh`. Aqui ficam a escolha do dono e as travas.

    python -m app.workers.importar_emendas            # simula: não grava nada
    python -m app.workers.importar_emendas --gravar
"""
import argparse
import asyncio
import base64
import gzip
import json
import sys
from collections import Counter
from datetime import UTC, datetime

from sqlalchemy import func, select, update

from app.workers.sync_emendas import achar_dono, indexar_nomes, parlamentares_dos_anos, parse_emenda

FIM = "FIM"
# A fonte não costuma apagar planos: vir bem menos do que já está gravado é download incompleto
MINIMO_DA_FONTE = 0.9
# Mudança de dono é rara. Muitas de uma vez indicam erro no cadastro ou na regra, e pedem conferência
MAXIMO_DE_TROCAS = 20


class ImportacaoRecusada(RuntimeError):
    """Os dados não passaram numa trava; nada foi gravado."""


def ler_pacote(linhas) -> dict:
    """Base64 de JSON compactado, em linhas, até a linha FIM (sem ela, o envio foi cortado)."""
    partes = []
    for linha in linhas:
        linha = linha.strip()
        if linha == FIM:
            return json.loads(gzip.decompress(base64.b64decode("".join(partes))))
        partes.append(linha)
    raise ImportacaoRecusada("O envio terminou antes do fim do pacote")


async def importar(pacote: dict, gravar: bool = False, max_trocas: int = MAXIMO_DE_TROCAS) -> dict:
    """Aplica o pacote numa transação só e devolve o resumo. Sem `gravar`, só calcula."""
    from app.core.database import async_session
    from app.models.emenda import EmendaParlamentar
    from app.models.sync_execution import SyncExecution

    inicio = datetime.now(UTC)
    anos = pacote["anos"]
    planos = {e["id_plano_acao"]: e for e in pacote["emendas"] if e.get("id_plano_acao")}
    if not planos:
        raise ImportacaoRecusada("O pacote veio sem emendas")
    na_fonte = Counter(e["ano_plano_acao"] for e in planos.values())
    if set(na_fonte) - set(anos):
        raise ImportacaoRecusada(f"O pacote traz anos fora do pedido: {sorted(set(na_fonte) - set(anos))}")

    async with async_session() as db:
        politicos = await parlamentares_dos_anos(db, anos)
        ids_por_nome = indexar_nomes(politicos)
        nomes = {p.id: p.nome for p in politicos}

        gravadas = dict((await db.execute(
            select(EmendaParlamentar.ano, func.count()).where(
                EmendaParlamentar.ano.in_(anos), EmendaParlamentar.id_plano_acao.isnot(None)
            ).group_by(EmendaParlamentar.ano)
        )).all())
        for ano, quantas in gravadas.items():
            if na_fonte[ano] < quantas * MINIMO_DA_FONTE:
                raise ImportacaoRecusada(f"{ano}: vieram {na_fonte[ano]} emendas e o banco já tem {quantas}")

        donos = dict((await db.execute(
            select(EmendaParlamentar.id_plano_acao, EmendaParlamentar.politico_id).where(
                EmendaParlamentar.id_plano_acao.isnot(None))
        )).all())

        novas, trocas, sem_dono = Counter(), Counter(), Counter()
        for id_plano, emenda in planos.items():
            autor = emenda.get("nome_parlamentar_emenda_plano_acao")
            dono = achar_dono(autor, ids_por_nome)
            if dono is None:
                if id_plano not in donos:
                    sem_dono[autor or "(sem autor)"] += 1
            elif id_plano not in donos:
                db.add(EmendaParlamentar(**parse_emenda(emenda, dono)))
                novas[nomes[dono]] += 1
            elif donos[id_plano] != dono:
                await db.execute(update(EmendaParlamentar).where(EmendaParlamentar.id_plano_acao == id_plano)
                                 .values(politico_id=dono))
                trocas[f"{nomes.get(donos[id_plano], donos[id_plano])} -> {nomes[dono]}"] += 1

        total_novas, total_trocas = sum(novas.values()), sum(trocas.values())
        if gravar and total_trocas > max_trocas:
            raise ImportacaoRecusada(f"{total_trocas} emendas mudariam de dono (o limite é {max_trocas}): "
                                     + "; ".join(f"{k} ({n})" for k, n in trocas.most_common(10)))
        if gravar:
            db.add(SyncExecution(
                source="emendas", origin="pc", executor="pc", status="sucesso", records=total_novas + total_trocas,
                started_at=inicio, finished_at=datetime.now(UTC),
                progresso=f"{total_novas} novas, {total_trocas} com o dono corrigido"))
            await db.commit()
        else:
            await db.rollback()

    return {
        "gravado": gravar, "anos": anos, "na_fonte": dict(sorted(na_fonte.items())),
        "novas": total_novas, "novas_por_dono": dict(novas.most_common(15)),
        "trocas": total_trocas, "trocas_por_dono": dict(trocas.most_common(15)),
        "sem_dono": sum(sem_dono.values()), "sem_dono_por_autor": dict(sem_dono.most_common(15)),
    }


def main() -> int:
    args = argparse.ArgumentParser(description="Importa as emendas recebidas pela entrada padrão")
    args.add_argument("--gravar", action="store_true", help="sem isto, só simula")
    args.add_argument("--max-trocas", type=int, default=MAXIMO_DE_TROCAS)
    a = args.parse_args()
    try:
        resumo = asyncio.run(importar(ler_pacote(sys.stdin), a.gravar, a.max_trocas))
    except ImportacaoRecusada as e:
        print("RESULTADO " + json.dumps({"erro": str(e)}))
        return 1
    print("RESULTADO " + json.dumps(resumo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
