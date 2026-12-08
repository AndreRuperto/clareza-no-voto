"""campos dos jobs do painel em sync_executions

Revision ID: a7c1e2d3f4b5
Revises: 9c26e11f00aa
"""
import sqlalchemy as sa

from alembic import op

revision = "a7c1e2d3f4b5"
down_revision = "9c26e11f00aa"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sync_executions", sa.Column("executor", sa.String(20), nullable=True))
    op.add_column("sync_executions", sa.Column("progresso", sa.String(300), nullable=True))
    op.add_column("sync_executions", sa.Column("heartbeat_at", sa.DateTime(timezone=True), nullable=True))


def downgrade():
    op.drop_column("sync_executions", "heartbeat_at")
    op.drop_column("sync_executions", "progresso")
    op.drop_column("sync_executions", "executor")
