from sqlalchemy import Boolean, Column, Date, ForeignKey, Index, Integer, Numeric, SmallInteger, String, Text, UniqueConstraint

from app.core.database import Base


class Gasto(Base):
    """Uma despesa da cota (Câmara ou Senado).

    Lançamentos da Câmara têm `id_lancamento`, montado com os campos que a própria Câmara publica
    (ver ADR 005). Gastos do Senado e linhas antigas ainda sem reprocesso ficam com ele nulo.
    """

    __tablename__ = "gastos"
    __table_args__ = (
        UniqueConstraint("politico_id", "id_lancamento", name="uq_gasto_politico_lancamento"),
        # Busca do reprocesso: lançamentos de um parlamentar num ano de competência
        Index("ix_gastos_politico_ano_competencia", "politico_id", "ano_competencia"),
    )

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    data = Column(Date, nullable=False)
    # Valor exato em centavos no banco; no Python continua float (asdecimal=False) para não
    # misturar Decimal com float nas contas de ranking e indicadores.
    valor = Column(Numeric(12, 2, asdecimal=False), nullable=False)
    categoria = Column(String(100), nullable=True)
    fornecedor = Column(String(255), nullable=True)
    cnpj_fornecedor = Column(String(20), nullable=True)
    documento_url = Column(Text, nullable=True)
    flag_atipico = Column(Boolean, default=False)
    # Identificação do lançamento na Câmara
    # Desde 2025 a Câmara manda codDocumento como UUID (36 caracteres); antes era número
    cod_documento = Column(String(64), nullable=True)
    cod_lote = Column(String(64), nullable=True)
    parcela = Column(Integer, nullable=True)
    num_documento = Column(String(100), nullable=True)
    ano_competencia = Column(SmallInteger, nullable=True)
    id_lancamento = Column(String(48), nullable=True)


def ano_do_gasto():
    """Ano a que a despesa pertence: o de competência informado pela fonte; sem ele, o da data.

    A data do documento às vezes vem digitada errada na fonte (no Senado: 0202-02-24, 1965-10-19),
    então totais e comparações por ano usam a competência.
    """
    from sqlalchemy import extract, func

    return func.coalesce(Gasto.ano_competencia, extract("year", Gasto.data))
