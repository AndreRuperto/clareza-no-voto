from sqlalchemy import Column, Float, ForeignKey, Integer, String

from app.core.database import Base


class IndicadorImpacto(Base):
    __tablename__ = "indicadores_impacto"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(100), nullable=False)
    valor = Column(Float, nullable=False)
    ano = Column(Integer, nullable=False)
    uf = Column(String(2), nullable=True)
    municipio = Column(String(255), nullable=True)
    fonte = Column(String(255), nullable=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=True, index=True)
