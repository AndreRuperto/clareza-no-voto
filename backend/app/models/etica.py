from sqlalchemy import Column, Date, ForeignKey, Integer, String, Text

from app.core.database import Base


class ApontamentoEtico(Base):
    __tablename__ = "apontamentos_eticos"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    tipo = Column(String(50), nullable=False)
    descricao = Column(Text, nullable=True)
    fonte_url = Column(Text, nullable=True)
    data = Column(Date, nullable=True)
    status = Column(String(50), default="em_andamento")
    verificado_por = Column(String(255), nullable=True)
    data_verificacao = Column(Date, nullable=True)
