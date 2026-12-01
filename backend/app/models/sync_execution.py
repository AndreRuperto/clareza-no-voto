"""Histórico observável de execuções de importadores."""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Index, Integer, String, Text, text

from app.core.database import Base


# Só uma execução ativa por job do painel. A conferência em registrar() sozinha deixava passar dois agendadores
# no mesmo instante (ADR 004); o índice faz o banco recusar o segundo. As linhas de auditoria das tarefas do
# Celery (origin="celery") ficam de fora: tarefas com o mesmo nome podem rodar em paralelo.
EXECUCAO_ATIVA = "status IN ('na_fila', 'executando') AND origin <> 'celery'"


class SyncExecution(Base):
    __tablename__ = "sync_executions"
    __table_args__ = (
        Index("uq_sync_execucao_ativa_por_job", "source", unique=True,
              postgresql_where=text(EXECUCAO_ATIVA), sqlite_where=text(EXECUCAO_ATIVA)),
    )

    id = Column(Integer, primary_key=True)
    source = Column(String(100), nullable=False, index=True)
    origin = Column(String(20), nullable=False, default="manual")
    task_id = Column(String(155), nullable=True, index=True)
    status = Column(String(20), nullable=False, index=True)
    records = Column(Integer, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    finished_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(Text, nullable=True)
    # Campos dos jobs do painel: quem executou, passo atual e último sinal de vida
    executor = Column(String(20), nullable=True)
    progresso = Column(String(300), nullable=True)
    heartbeat_at = Column(DateTime(timezone=True), nullable=True)
