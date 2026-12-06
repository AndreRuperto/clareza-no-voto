"""votos_politicos: um voto por parlamentar em cada votação

Antes de criar a restrição, apaga as repetições que já existirem (fica a linha mais antiga).

Revision ID: f7a8b9c0d1e2
Revises: e5f6a7b8c9d0
"""
from alembic import op

revision = "f7a8b9c0d1e2"
down_revision = "e5f6a7b8c9d0"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""
        DELETE FROM votos_politicos
         WHERE id NOT IN (SELECT MIN(id) FROM votos_politicos GROUP BY politico_id, votacao_id)
    """)
    with op.batch_alter_table("votos_politicos") as t:
        t.create_unique_constraint("uq_voto_politico_votacao", ["politico_id", "votacao_id"])


def downgrade():
    with op.batch_alter_table("votos_politicos") as t:
        t.drop_constraint("uq_voto_politico_votacao", type_="unique")
