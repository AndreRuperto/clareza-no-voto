from sqlalchemy import Column, Float, ForeignKey, Integer, String

from app.core.database import Base


class EmendaParlamentar(Base):
    __tablename__ = "emendas_parlamentares"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    id_plano_acao = Column(Integer, nullable=True, unique=True)
    codigo_plano_acao = Column(String(50), nullable=True)
    ano = Column(Integer, nullable=False, index=True)
    numero_emenda = Column(String(50), nullable=True)
    situacao = Column(String(100), nullable=True)
    valor_custeio = Column(Float, default=0)
    valor_investimento = Column(Float, default=0)
    cnpj_beneficiario = Column(String(20), nullable=True)
    nome_beneficiario = Column(String(500), nullable=True)
    uf_beneficiario = Column(String(2), nullable=True)
    area_politica_publica = Column(String(500), nullable=True)
