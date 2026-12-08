"""Auditoria das sincronizações e métricas de cobertura.

Revision ID: 9c26e11f00aa
Revises: f1a2b3c4d5e6
"""
import sqlalchemy as sa

from alembic import op

revision = "9c26e11f00aa"
down_revision = "f1a2b3c4d5e6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "sync_executions",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("source", sa.String(100), nullable=False),
        sa.Column("origin", sa.String(20), nullable=False),
        sa.Column("task_id", sa.String(155), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("records", sa.Integer, nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text, nullable=True),
    )
    op.create_index("ix_sync_executions_source", "sync_executions", ["source"])
    op.create_index("ix_sync_executions_status", "sync_executions", ["status"])
    op.create_index("ix_sync_executions_task_id", "sync_executions", ["task_id"])


def downgrade():
    op.drop_index("ix_sync_executions_task_id", table_name="sync_executions")
    op.drop_index("ix_sync_executions_status", table_name="sync_executions")
    op.drop_index("ix_sync_executions_source", table_name="sync_executions")
    op.drop_table("sync_executions")
