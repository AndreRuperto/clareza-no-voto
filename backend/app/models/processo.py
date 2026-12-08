from sqlalchemy import Column, Date, ForeignKey, Integer, String, Text

from app.core.database import Base


class ProcessoJudicial(Base):
    __tablename__ = "processos_judiciais"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    numero_processo = Column(String(50), nullable=False, index=True)
    numero_formatado = Column(String(50), nullable=True)
    tribunal = Column(String(20), nullable=False)
    classe = Column(String(200), nullable=True)
    assunto = Column(String(500), nullable=True)
    orgao_julgador = Column(String(300), nullable=True)
    data_ajuizamento = Column(Date, nullable=True)
    data_ultima_atualizacao = Column(Date, nullable=True)
    grau = Column(String(50), nullable=True)
    polo = Column(String(20), nullable=True)
    descricao_movimentacao = Column(Text, nullable=True)
