"""add noticias table

Revision ID: c7d4e8f12a90
Revises: b5e2a1c03f78
Create Date: 2026-03-27 18:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "c7d4e8f12a90"
down_revision: Union[str, None] = "b5e2a1c03f78"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "noticias",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("politico_id", sa.Integer(), sa.ForeignKey("politicos.id"), nullable=False, index=True),
        sa.Column("titulo", sa.Text(), nullable=False),
        sa.Column("descricao", sa.Text(), nullable=True),
        sa.Column("fonte", sa.String(255), nullable=True),
        sa.Column("url", sa.Text(), nullable=False, unique=True),
        sa.Column("data_publicacao", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("noticias")
