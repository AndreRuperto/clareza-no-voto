"""add unique constraints presenca gastos

Revision ID: b5e2a1c03f78
Revises: a3f7b2e91d04
Create Date: 2026-03-27 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'b5e2a1c03f78'
down_revision: Union[str, Sequence[str], None] = 'a3f7b2e91d04'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_unique_constraint(
        'uq_presenca_politico_sessao', 'presencas',
        ['politico_id', 'sessao_id'],
    )
    op.create_unique_constraint(
        'uq_gasto_politico_data_valor_cnpj', 'gastos',
        ['politico_id', 'data', 'valor', 'cnpj_fornecedor'],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint('uq_gasto_politico_data_valor_cnpj', 'gastos', type_='unique')
    op.drop_constraint('uq_presenca_politico_sessao', 'presencas', type_='unique')
