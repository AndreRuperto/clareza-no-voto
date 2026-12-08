"""fidelidade partidária pré-calculada

Revision ID: b8d2f4a6c1e3
Revises: a7c1e2d3f4b5
"""
import sqlalchemy as sa

from alembic import op

revision = "b8d2f4a6c1e3"
down_revision = "a7c1e2d3f4b5"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "fidelidade_partidaria",
        sa.Column("politico_id", sa.Integer(), sa.ForeignKey("politicos.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("votos_iguais", sa.Integer(), nullable=False),
        sa.Column("votos_comparaveis", sa.Integer(), nullable=False),
        sa.Column("atualizado_em", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("fidelidade_partidaria")
