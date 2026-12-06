"""Seed pequeno para rodar o projeto local sem sincronizar nada da Câmara.

Cria 4 parlamentares de exemplo (nomes fictícios, marcados como exemplo), com votações, presenças e
gastos, no banco de DATABASE_URL. Precisa das migrações aplicadas antes (`alembic upgrade head`).
Rodar de novo não duplica: se os exemplos já existem, só confere.

    python scripts/seed_demo.py             # grava os exemplos
    python scripts/seed_demo.py --conferir  # grava (se faltar) e confere a ficha pela própria API
"""
import argparse
import asyncio
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import func, select  # noqa: E402

import app.models  # noqa: E402,F401  (registra todas as tabelas)
from app.core.database import async_session  # noqa: E402
from app.models.gasto import Gasto  # noqa: E402
from app.models.politico import Politico  # noqa: E402
from app.models.presenca import Presenca  # noqa: E402
from app.models.votacao import Votacao, VotoPolitico  # noqa: E402

PREFIXO = "Exemplo · "
PARLAMENTARES = [
    ("Deputada A", "deputado", "BA"),
    ("Deputado B", "deputado", "SP"),
    ("Senadora C", "senador", "BA"),
    ("Senador D", "senador", "MG"),
]
CATEGORIAS = ["COMBUSTÍVEIS E LUBRIFICANTES.", "PASSAGEM AÉREA - SIGEPA", "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR."]
INICIO = date(2026, 3, 2)


async def semear() -> bool:
    """Grava os exemplos. Devolve False se já estavam no banco."""
    async with async_session() as db:
        ja = await db.scalar(select(func.count(Politico.id)).where(Politico.nome.like(f"{PREFIXO}%")))
        if ja:
            return False
        pols = [Politico(nome=PREFIXO + nome, cargo_atual=cargo, partido="EX", estado=uf)
                for nome, cargo, uf in PARLAMENTARES]
        db.add_all(pols)
        await db.flush()
        for k in range(12):
            dia = INICIO + timedelta(days=7 * k)
            v = Votacao(id_externo=f"exemplo-{k}", data=dia, casa="camara" if k % 2 == 0 else "senado",
                        descricao=f"Votação de exemplo nº {k + 1}", resultado="Aprovada" if k % 3 else "Rejeitada")
            db.add(v)
            await db.flush()
            for j, p in enumerate(pols):
                db.add(VotoPolitico(politico_id=p.id, votacao_id=v.id, voto=["Sim", "Não", "Sim", "Abstenção"][(j + k) % 4]))
                db.add(Presenca(politico_id=p.id, sessao_id=f"exemplo-{k}", data=dia, presente=(j + k) % 5 != 0))
                db.add(Gasto(politico_id=p.id, data=dia, valor=round(250.0 + 133.7 * ((j + k) % 6), 2),
                             categoria=CATEGORIAS[k % 3], fornecedor="FORNECEDOR DE EXEMPLO"))
        await db.commit()
    return True


async def conferir() -> None:
    """Pede a ficha de um exemplo à própria API (em processo) e confere o formato paginado."""
    from httpx import ASGITransport, AsyncClient

    from app.main import app

    async with async_session() as db:
        pid = await db.scalar(select(Politico.id).where(Politico.nome == PREFIXO + PARLAMENTARES[0][0]))
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://local") as api:
        gastos = (await api.get(f"/politicos/{pid}/gastos", params={"per_page": 5})).json()
        assert gastos["total"] == 12 and len(gastos["itens"]) == 5, gastos
        assert gastos["resumo"]["valor_total"] > 0
        votos = (await api.get(f"/politicos/{pid}/votacoes")).json()
        assert votos["total"] == 12, votos
        assert (await api.get("/politicos/999999999/gastos")).status_code == 404
    print(f"Conferido: ficha {pid} com {gastos['total']} gastos "
          f"(R$ {gastos['resumo']['valor_total']:.2f}) e {votos['total']} votos.")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--conferir", action="store_true", help="confere a ficha pela API depois de gravar")
    args = parser.parse_args()
    gravou = await semear()
    print("Exemplos gravados." if gravou else "Exemplos já estavam no banco.")
    if args.conferir:
        await conferir()


if __name__ == "__main__":
    asyncio.run(main())
