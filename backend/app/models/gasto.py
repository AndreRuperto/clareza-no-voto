from sqlalchemy import Column, Integer, String, Date, Float, Boolean, ForeignKey, Text, UniqueConstraint

from app.core.database import Base


class Gasto(Base):
    __tablename__ = "gastos"
    __table_args__ = (
        UniqueConstraint("politico_id", "data", "valor", "cnpj_fornecedor", name="uq_gasto_politico_data_valor_cnpj"),
    )

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    data = Column(Date, nullable=False)
    valor = Column(Float, nullable=False)
    categoria = Column(String(100), nullable=True)
    fornecedor = Column(String(255), nullable=True)
    cnpj_fornecedor = Column(String(20), nullable=True)
    documento_url = Column(Text, nullable=True)
    flag_atipico = Column(Boolean, default=False)
