from sqlalchemy import Column, Integer, String, Date, Boolean, ForeignKey, Text

from app.core.database import Base


class Presenca(Base):
    __tablename__ = "presencas"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    sessao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    presente = Column(Boolean, nullable=False)
    justificativa = Column(Text, nullable=True)
