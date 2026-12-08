"""uma execução ativa por job do painel (índice único parcial)

Revision ID: d4e9a1c7b2f0
Revises: b8d2f4a6c1e3
"""
import sqlalchemy as sa

from alembic import op

revision = "d4e9a1c7b2f0"
down_revision = "b8d2f4a6c1e3"
branch_labels = None
depends_on = None

ATIVA = "status IN ('na_fila', 'executando') AND origin <> 'celery'"


def upgrade():
    # Se já houver duas execuções ativas do mesmo job (a corrida que este índice fecha), fica a mais nova;
    # as outras viram 'interrompido', como faria marcar_interrompidas().
    op.execute(f"""
        UPDATE sync_executions SET status = 'interrompido',
               error_message = 'Execução duplicada encerrada ao criar a trava por job.'
         WHERE {ATIVA}
           AND id NOT IN (SELECT MAX(id) FROM sync_executions WHERE {ATIVA} GROUP BY source)
    """)
    op.create_index("uq_sync_execucao_ativa_por_job", "sync_executions", ["source"], unique=True,
                    postgresql_where=sa.text(ATIVA), sqlite_where=sa.text(ATIVA))


def downgrade():
    op.drop_index("uq_sync_execucao_ativa_por_job", table_name="sync_executions")
