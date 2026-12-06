"""Apaga as linhas antigas de gastos da Câmara que ficaram duplicadas no reprocesso de 06/12/2026.

A linha antiga tinha CNPJ vazio; a Câmara passou a mandar o CNPJ e o reprocesso inseriu o lançamento novo
ao lado, sem adotar a antiga. Regra em `duplicatas_legadas` (sync_gastos.py).

    python scripts/limpar_gastos_duplicados.py             # só mostra o que sairia
    python scripts/limpar_gastos_duplicados.py --aplicar   # apaga, numa transação
    python scripts/limpar_gastos_duplicados.py --orfas [--aplicar]
        # linhas antigas sem lançamento publicado (só depois de um reprocesso completo e sem erro)
"""
import argparse
import asyncio
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, func, select  # noqa: E402

import app.models  # noqa: E402,F401
from app.core.database import async_session  # noqa: E402
from app.models.gasto import Gasto  # noqa: E402
from app.workers.sync_gastos import duplicatas_legadas, legadas_orfas  # noqa: E402


async def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--aplicar", action="store_true", help="apaga de verdade")
    ap.add_argument("--desde", default="2023-02-01", help="data mínima das linhas (AAAA-MM-DD)")
    ap.add_argument("--orfas", action="store_true", help="linhas antigas sem lançamento publicado")
    ap.add_argument("--copia", help="grava as linhas em JSON neste caminho antes de apagar")
    args = ap.parse_args()
    async with async_session() as db:
        regra = legadas_orfas if args.orfas else duplicatas_legadas
        ids = await regra(db, date.fromisoformat(args.desde))
        if not ids:
            print("Nenhuma duplicata.")
            return
        soma, deps = (await db.execute(
            select(func.sum(Gasto.valor), func.count(func.distinct(Gasto.politico_id))).where(Gasto.id.in_(ids))
        )).one()
        tipo = "linhas antigas sem lançamento publicado" if args.orfas else "linhas duplicadas"
        print(f"{len(ids)} {tipo}, {deps} parlamentares, R$ {float(soma):,.2f}")
        if not args.aplicar:
            print("Nada apagado (rode com --aplicar).")
            return
        if args.copia:
            import json

            linhas = (await db.execute(select(Gasto).where(Gasto.id.in_(ids)))).scalars().all()
            dados = [{c.name: getattr(g, c.name) for c in Gasto.__table__.columns} for g in linhas]
            Path(args.copia).write_text(json.dumps(dados, default=str, ensure_ascii=False), encoding="utf-8")
            print(f"Cópia: {args.copia} ({len(dados)} linhas)")
        apagadas = (await db.execute(delete(Gasto).where(Gasto.id.in_(ids)))).rowcount
        await db.commit()
        print(f"Apagadas: {apagadas}.")


if __name__ == "__main__":
    asyncio.run(main())
