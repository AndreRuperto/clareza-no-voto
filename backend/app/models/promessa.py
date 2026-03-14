from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text

from app.core.database import Base


class Promessa(Base):
    __tablename__ = "promessas"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    texto = Column(Text, nullable=False)
    categoria = Column(String(100), nullable=True)
    fonte_url = Column(Text, nullable=True)
    data_promessa = Column(Date, nullable=True)
    status = Column(String(50), default="impossivel_avaliar")
    verificado_por = Column(String(255), nullable=True)
    data_verificacao = Column(Date, nullable=True)
