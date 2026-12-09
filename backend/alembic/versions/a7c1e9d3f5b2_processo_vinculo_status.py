"""processos_judiciais: status do vínculo com o parlamentar e papel da parte

Revision ID: a7c1e9d3f5b2
Revises: c3d4e5f6a7b9

O coletor ligava processo a parlamentar por trecho do nome, e o DataJud público não devolve as
partes. Nenhum registro antigo tem identidade confirmada: todos começam como "sem_partes" e saem
da ficha, do ranking e do indicador. Nada é apagado.
"""
import sqlalchemy as sa

from alembic import op

revision = "a7c1e9d3f5b2"
down_revision = "c3d4e5f6a7b9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "processos_judiciais",
        sa.Column("vinculo_status", sa.String(20), nullable=False, server_default="sem_partes"),
    )
    op.add_column("processos_judiciais", sa.Column("papel", sa.String(100), nullable=True))
    op.create_index(
        "ix_processos_judiciais_politico_vinculo",
        "processos_judiciais",
        ["politico_id", "vinculo_status"],
    )


def downgrade() -> None:
    op.drop_index("ix_processos_judiciais_politico_vinculo", table_name="processos_judiciais")
    op.drop_column("processos_judiciais", "papel")
    op.drop_column("processos_judiciais", "vinculo_status")
