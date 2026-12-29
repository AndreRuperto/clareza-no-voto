"""votacoes: texto de abertura publicado pela Câmara

Revision ID: c4e8a1f6d2b9
Revises: 7da20c6d12a1

A ficha mostrava só a ementa do projeto, e um requerimento parecia a votação do próprio projeto. A
coluna guarda o texto da fonte (ADR 013). NULL = ainda não buscado; "" = a Câmara não informou.
Só acrescenta: nenhuma linha é alterada, e as antigas são completadas pela rotina de votações.
"""
import sqlalchemy as sa

from alembic import op

revision = "c4e8a1f6d2b9"
down_revision = "7da20c6d12a1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("votacoes", sa.Column("texto_abertura", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("votacoes", "texto_abertura")
