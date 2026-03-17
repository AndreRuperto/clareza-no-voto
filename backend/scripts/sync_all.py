"""
Local sync script — runs directly against the database, no HTTP timeouts.

Usage:
    cd backend
    python -m scripts.sync_all                # sync everything
    python -m scripts.sync_all votacoes       # sync only votacoes
    python -m scripts.sync_all gastos         # sync only gastos
    python -m scripts.sync_all deputados      # sync only deputados
    python -m scripts.sync_all senadores      # sync only senadores
"""
import asyncio
import sys
import time


async def sync_deputados():
    from app.workers.sync_camara import _sync_deputados

    print("[deputados] Starting...")
    t = time.time()
    await _sync_deputados()
    print(f"[deputados] Done in {time.time() - t:.1f}s")


async def sync_senadores():
    from app.workers.sync_senado import _sync_senadores

    print("[senadores] Starting...")
    t = time.time()
    await _sync_senadores()
    print(f"[senadores] Done in {time.time() - t:.1f}s")


async def sync_gastos():
    from app.workers.sync_gastos import _sync_gastos_batch

    print("[gastos] Starting...")
    t = time.time()
    offset = 0
    limit = 50
    total = 0
    while True:
        count = await _sync_gastos_batch(offset=offset, limit=limit)
        total += count
        print(f"  batch offset={offset}: {count} deputados")
        if count < limit:
            break
        offset += limit
    print(f"[gastos] Done — {total} deputados in {time.time() - t:.1f}s")


async def sync_votacoes():
    from app.workers.sync_votacoes import _sync_votacoes_chunk

    print("[votacoes] Starting...")
    t = time.time()

    from datetime import date, timedelta

    start = date(2025, 7, 1)
    end = min(date.today(), date(2025, 12, 31))
    chunk_days = 7
    total = 0

    current = start
    while current < end:
        chunk_end = min(current + timedelta(days=chunk_days), end)
        try:
            count = await _sync_votacoes_chunk(current.isoformat(), chunk_end.isoformat())
            total += count
            print(f"  {current} to {chunk_end}: {count} votacoes")
        except Exception as e:
            print(f"  {current} to {chunk_end}: ERROR — {e}")
        current = chunk_end + timedelta(days=1)

    print(f"[votacoes] Done — {total} votacoes in {time.time() - t:.1f}s")


async def main():
    targets = sys.argv[1:] if len(sys.argv) > 1 else ["deputados", "senadores", "gastos", "votacoes"]

    runners = {
        "deputados": sync_deputados,
        "senadores": sync_senadores,
        "gastos": sync_gastos,
        "votacoes": sync_votacoes,
    }

    for target in targets:
        if target not in runners:
            print(f"Unknown target: {target}. Options: {', '.join(runners.keys())}")
            sys.exit(1)

    for target in targets:
        await runners[target]()
        print()

    print("All done!")


if __name__ == "__main__":
    asyncio.run(main())
