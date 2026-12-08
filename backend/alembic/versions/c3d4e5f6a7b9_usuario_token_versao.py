"""usuarios.token_versao: revogar tokens ao trocar senha ou sair de todos os aparelhos

Revision ID: c3d4e5f6a7b9
Revises: b2c3d4e5f6a8
"""
import sqlalchemy as sa

from alembic import op

revision = "c3d4e5f6a7b9"
down_revision = "b2c3d4e5f6a8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # server_default 0: as contas existentes e os tokens já emitidos (sem "ver") continuam valendo.
    op.add_column("usuarios", sa.Column("token_versao", sa.Integer(), nullable=False, server_default="0"))


def downgrade() -> None:
    op.drop_column("usuarios", "token_versao")
