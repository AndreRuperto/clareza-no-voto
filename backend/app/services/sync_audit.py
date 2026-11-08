"""Registra resultado das execuções manuais e agendadas, sem segredos."""
import asyncio
import logging
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.database import async_session
from app.models.sync_execution import SyncExecution

logger = logging.getLogger(__name__)


async def registrar_execucao(
    source: str, origin: str, status: str,
    records: int | None = None, error_message: str | None = None,
    task_id: str | None = None,
    started_at: datetime | None = None,
):
    async with async_session() as db:
        record = SyncExecution(
            source=source[:100], origin=origin, task_id=task_id,
            status=status, records=records,
            started_at=started_at or datetime.now(timezone.utc),
            finished_at=datetime.now(timezone.utc),
            error_message=(error_message or "")[:500] or None,
        )
        db.add(record)
        await db.commit()


async def iniciar_tarefa(source: str, task_id: str):
    async with async_session() as db:
        db.add(SyncExecution(
            source=source[:100], origin="celery", task_id=task_id,
            status="executando", started_at=datetime.now(timezone.utc),
        ))
        await db.commit()


async def finalizar_tarefa(task_id: str, status: str, error: str | None = None, records: int | None = None):
    async with async_session() as db:
        record = (await db.execute(
            select(SyncExecution)
            .where(SyncExecution.task_id == task_id)
            .order_by(SyncExecution.id.desc()).limit(1)
        )).scalar_one_or_none()
        if record:
            record.status = status
            record.finished_at = datetime.now(timezone.utc)
            record.error_message = (error or "")[:500] or record.error_message
            record.records = records
            await db.commit()


def _safe_run(coro):
    try:
        asyncio.run(coro)
    except Exception:
        # Auditoria nunca pode derrubar uma tarefa da fila.
        logger.exception("Não foi possível atualizar histórico de sincronização")


def registrar_sinais_celery():
    try:
        from celery import signals
    except ImportError:
        return

    @signals.task_prerun.connect(weak=False)
    def _prerun(task_id=None, task=None, **kwargs):
        if task_id and task and task.name.startswith("app.workers.sync_"):
            _safe_run(iniciar_tarefa(task.name.rsplit(".", 1)[-1], task_id))

    @signals.task_failure.connect(weak=False)
    def _failure(task_id=None, exception=None, **kwargs):
        if task_id:
            _safe_run(finalizar_tarefa(task_id, "erro", type(exception).__name__ if exception else None))

    @signals.task_postrun.connect(weak=False)
    def _postrun(task_id=None, state=None, retval=None, **kwargs):
        if task_id:
            status = {
                "SUCCESS": "sucesso", "FAILURE": "erro", "RETRY": "tentando_novamente",
                "REVOKED": "cancelado",
            }.get(state, state or "desconhecido")
            _safe_run(finalizar_tarefa(
                task_id, status, records=retval if isinstance(retval, int) else None,
            ))
