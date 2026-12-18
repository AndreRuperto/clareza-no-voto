"""Tarefas Celery dos jobs do painel de sincronização (ver app.services.sync_jobs)."""
import asyncio
import logging

logger = logging.getLogger(__name__)

try:
    from app.workers.celery_app import celery_app

    if celery_app is not None:

        @celery_app.task(name="app.workers.painel_jobs.executar_job")
        def executar_job(execucao_id: int, chave: str, dias: int | None = None):
            from app.services.sync_jobs import executar
            r = asyncio.run(executar(execucao_id, chave, dias, executor="celery"))
            return r and r["registros"]  # None: a execução já não estava na fila

        @celery_app.task(name="app.workers.painel_jobs.rotina_se_devida")
        def rotina_se_devida():
            """Beat: dispara a rotina diária só se ninguém (API ou cron) a rodou nas últimas 24 h."""
            from app.services.sync_jobs import rodar_aqui, rotina_devida

            async def rodar():
                if await rotina_devida():
                    r = await rodar_aqui("rotina_diaria", "agendado", "celery")
                    return r and r["registros"]
            return asyncio.run(rodar())

except ImportError:
    pass
