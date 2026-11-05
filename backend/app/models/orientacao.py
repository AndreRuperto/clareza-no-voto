from sqlalchemy import Column, Float, ForeignKey, Integer, String, UniqueConstraint

from app.core.database import Base


class OrientacaoVotacao(Base):
    """Orientação de voto de uma bancada (partido, bloco, Governo, Oposição...) numa votação."""

    __tablename__ = "orientacoes_votacao"
    __table_args__ = (
        UniqueConstraint("votacao_id", "sigla_bancada", name="uq_orientacao_votacao_bancada"),
    )

    id = Column(Integer, primary_key=True, index=True)
    votacao_id = Column(Integer, ForeignKey("votacoes.id"), nullable=False, index=True)
    # Sigla normalizada em maiúsculas, ex.: "PT", "PL", "GOVERNO", "OPOSIÇÃO"
    sigla_bancada = Column(String(100), nullable=False, index=True)
    # Código da Câmara: P (partido), B (bloco), G (governo/liderança) etc.
    tipo_lideranca = Column(String(5), nullable=True)
    # Normalizada: "sim", "não", "liberado", "obstrução", "abstenção"
    orientacao = Column(String(20), nullable=False)


class TetoCota(Base):
    """Valor mensal da CEAP (Câmara) por UF e ano. Preenchido a partir do Ato da Mesa vigente."""

    __tablename__ = "teto_cota"
    __table_args__ = (UniqueConstraint("uf", "ano", name="uq_teto_cota_uf_ano"),)

    id = Column(Integer, primary_key=True, index=True)
    uf = Column(String(2), nullable=False)
    ano = Column(Integer, nullable=False)
    valor_mensal = Column(Float, nullable=False)
    fonte = Column(String(500), nullable=True)
