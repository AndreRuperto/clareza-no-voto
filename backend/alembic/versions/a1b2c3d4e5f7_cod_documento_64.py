"""cod_documento e cod_lote com 64 caracteres (a Câmara passou a mandar UUID em 2025)

Revision ID: a1b2c3d4e5f7
Revises: f7a8b9c0d1e2
"""
import sqlalchemy as sa

from alembic import op

revision = "a1b2c3d4e5f7"
down_revision = "f7a8b9c0d1e2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("gastos") as t:
        t.alter_column("cod_documento", type_=sa.String(64), existing_type=sa.String(30), existing_nullable=True)
        t.alter_column("cod_lote", type_=sa.String(64), existing_type=sa.String(30), existing_nullable=True)


def downgrade() -> None:
    # Os UUIDs (36) não cabem em 30: no downgrade eles viram nulo em vez de quebrar
    op.execute("UPDATE gastos SET cod_documento = NULL WHERE length(cod_documento) > 30")
    op.execute("UPDATE gastos SET cod_lote = NULL WHERE length(cod_lote) > 30")
    with op.batch_alter_table("gastos") as t:
        t.alter_column("cod_documento", type_=sa.String(30), existing_type=sa.String(64), existing_nullable=True)
        t.alter_column("cod_lote", type_=sa.String(30), existing_type=sa.String(64), existing_nullable=True)
