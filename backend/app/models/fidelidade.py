"""Fidelidade partidária pré-calculada (uma linha por deputado), recalculada na rotina diária."""
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, ForeignKey, Integer

from app.core.database import Base


class FidelidadePartidaria(Base):
    __tablename__ = "fidelidade_partidaria"

    politico_id = Column(Integer, ForeignKey("politicos.id", ondelete="CASCADE"), primary_key=True)
    votos_iguais = Column(Integer, nullable=False)
    votos_comparaveis = Column(Integer, nullable=False)
    atualizado_em = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
