"""Histórico observável de execuções de importadores."""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, String, Text

from app.core.database import Base


class SyncExecution(Base):
    __tablename__ = "sync_executions"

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
