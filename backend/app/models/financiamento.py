from sqlalchemy import Column, Integer, String, Float, ForeignKey

from app.core.database import Base


class FinanciamentoCampanha(Base):
    __tablename__ = "financiamentos_campanha"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    ano_eleicao = Column(Integer, nullable=False, index=True)
    cargo_disputado = Column(String(50), nullable=True)
    numero_candidato = Column(String(20), nullable=True)
    total_receitas = Column(Float, nullable=True, default=None)
    total_despesas = Column(Float, nullable=True, default=None)
    doacoes_pf = Column(Float, default=0)
    doacoes_pj = Column(Float, default=0)
    fundo_partidario = Column(Float, default=0)
    fundo_eleitoral = Column(Float, default=0)
    limite_gastos = Column(Float, nullable=True)
    divida_campanha = Column(Float, default=0)
    bens_declarados = Column(Float, nullable=True)
    situacao_candidatura = Column(String(100), nullable=True)
    fonte_url = Column(String(500), nullable=True)
