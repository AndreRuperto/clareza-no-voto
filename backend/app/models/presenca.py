from sqlalchemy import Boolean, Column, Date, ForeignKey, Integer, String, Text, UniqueConstraint

from app.core.database import Base


class Presenca(Base):
    __tablename__ = "presencas"
    __table_args__ = (
        UniqueConstraint("politico_id", "sessao_id", name="uq_presenca_politico_sessao"),
    )

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    sessao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    presente = Column(Boolean, nullable=False)
    justificativa = Column(Text, nullable=True)
