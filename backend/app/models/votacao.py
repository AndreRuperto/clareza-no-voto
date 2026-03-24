from sqlalchemy import Column, Integer, String, Date, ForeignKey, Text

from app.core.database import Base


class Votacao(Base):
    __tablename__ = "votacoes"

    id = Column(Integer, primary_key=True, index=True)
    id_externo = Column(String(100), nullable=True, unique=True, index=True)
    proposicao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    descricao = Column(Text, nullable=True)
    resumo_simples = Column(Text, nullable=True)
    resultado = Column(String(50), nullable=True)
    casa = Column(String(20), nullable=False)


class VotoPolitico(Base):
    __tablename__ = "votos_politicos"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    votacao_id = Column(Integer, ForeignKey("votacoes.id"), nullable=False, index=True)
    voto = Column(String(20), nullable=False)
