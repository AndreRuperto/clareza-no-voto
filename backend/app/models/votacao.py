from sqlalchemy import Column, Date, ForeignKey, Integer, String, Text, UniqueConstraint

from app.core.database import Base


class Votacao(Base):
    __tablename__ = "votacoes"

    id = Column(Integer, primary_key=True)
    id_externo = Column(String(100), nullable=True, unique=True, index=True)
    proposicao_id = Column(String(100), nullable=True)
    data = Column(Date, nullable=False)
    descricao = Column(Text, nullable=True)
    # O que a Câmara diz que abriu para votação. NULL = ainda não buscado; "" = a fonte não informou (ADR 013)
    texto_abertura = Column(Text, nullable=True)
    resumo_simples = Column(Text, nullable=True)
    resultado = Column(String(50), nullable=True)
    casa = Column(String(20), nullable=False)


class VotoPolitico(Base):
    __tablename__ = "votos_politicos"
    # Um voto por parlamentar em cada votação; os jobs já evitam repetir, isto é a última barreira
    __table_args__ = (
        UniqueConstraint("politico_id", "votacao_id", name="uq_voto_politico_votacao"),
    )

    id = Column(Integer, primary_key=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    votacao_id = Column(Integer, ForeignKey("votacoes.id"), nullable=False, index=True)
    voto = Column(String(20), nullable=False)
