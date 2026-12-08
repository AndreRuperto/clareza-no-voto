"""gastos: identificação do lançamento da Câmara e valor em Numeric(12,2)

A chave natural (politico, data, valor, cnpj) juntava lançamentos reais diferentes (ADR 005).
As linhas que já existem ficam com id_lancamento nulo; o próximo reprocesso de cada ano as adota
pela chave antiga, sem apagar nada, e a ficha não zera no meio do caminho.

Revision ID: e5f6a7b8c9d0
Revises: d4e9a1c7b2f0
"""
import sqlalchemy as sa

from alembic import op

revision = "e5f6a7b8c9d0"
down_revision = "d4e9a1c7b2f0"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("gastos") as t:
        t.add_column(sa.Column("cod_documento", sa.String(30), nullable=True))
        t.add_column(sa.Column("cod_lote", sa.String(30), nullable=True))
        t.add_column(sa.Column("parcela", sa.Integer(), nullable=True))
        t.add_column(sa.Column("num_documento", sa.String(100), nullable=True))
        t.add_column(sa.Column("ano_competencia", sa.SmallInteger(), nullable=True))
        t.add_column(sa.Column("id_lancamento", sa.String(48), nullable=True))
        t.alter_column("valor", type_=sa.Numeric(12, 2), existing_type=sa.Float(),
                       existing_nullable=False, postgresql_using="round(valor::numeric, 2)")
        t.drop_constraint("uq_gasto_politico_data_valor_cnpj", type_="unique")
        t.create_unique_constraint("uq_gasto_politico_lancamento", ["politico_id", "id_lancamento"])
    # Busca do reprocesso: lançamentos de um parlamentar num ano de competência
    op.create_index("ix_gastos_politico_ano_competencia", "gastos", ["politico_id", "ano_competencia"])


def downgrade():
    op.drop_index("ix_gastos_politico_ano_competencia", table_name="gastos")
    with op.batch_alter_table("gastos") as t:
        t.drop_constraint("uq_gasto_politico_lancamento", type_="unique")
        # Volta a chave antiga: falha se houver lançamentos iguais que a chave nova permitiu
        t.create_unique_constraint("uq_gasto_politico_data_valor_cnpj",
                                   ["politico_id", "data", "valor", "cnpj_fornecedor"])
        t.alter_column("valor", type_=sa.Float(), existing_type=sa.Numeric(12, 2), existing_nullable=False)
        for col in ("id_lancamento", "ano_competencia", "num_documento", "parcela", "cod_lote", "cod_documento"):
            t.drop_column(col)
