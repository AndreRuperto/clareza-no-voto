from sqlalchemy import Column, Date, ForeignKey, Index, Integer, String, Text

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
    # Como o processo foi ligado ao parlamentar (ver app/workers/sync_processos.py::classificar_vinculo).
    # Só "confirmado" aparece na ficha, no ranking e no indicador.
    vinculo_status = Column(String(20), nullable=False, default="sem_partes", server_default="sem_partes")
    # Papel da parte como a fonte descreve ("Requerido", "Impetrado"...), quando ela informa
    papel = Column(String(100), nullable=True)

    __table_args__ = (Index("ix_processos_judiciais_politico_vinculo", "politico_id", "vinculo_status"),)


VINCULO_CONFIRMADO = "confirmado"
