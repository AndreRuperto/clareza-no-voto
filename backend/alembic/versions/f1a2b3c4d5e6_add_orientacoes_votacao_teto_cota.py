"""add orientacoes_votacao and teto_cota

Revision ID: f1a2b3c4d5e6
Revises: 3e3f248069a1
Create Date: 2026-11-05 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'f1a2b3c4d5e6'
down_revision: Union[str, Sequence[str], None] = '3e3f248069a1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'orientacoes_votacao',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('votacao_id', sa.Integer(), nullable=False),
        sa.Column('sigla_bancada', sa.String(length=100), nullable=False),
        sa.Column('tipo_lideranca', sa.String(length=5), nullable=True),
        sa.Column('orientacao', sa.String(length=20), nullable=False),
        sa.ForeignKeyConstraint(['votacao_id'], ['votacoes.id']),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('votacao_id', 'sigla_bancada', name='uq_orientacao_votacao_bancada'),
    )
    op.create_index(op.f('ix_orientacoes_votacao_id'), 'orientacoes_votacao', ['id'], unique=False)
    op.create_index(op.f('ix_orientacoes_votacao_votacao_id'), 'orientacoes_votacao', ['votacao_id'], unique=False)
    op.create_index(op.f('ix_orientacoes_votacao_sigla_bancada'), 'orientacoes_votacao', ['sigla_bancada'], unique=False)

    op.create_table(
        'teto_cota',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('uf', sa.String(length=2), nullable=False),
        sa.Column('ano', sa.Integer(), nullable=False),
        sa.Column('valor_mensal', sa.Float(), nullable=False),
        sa.Column('fonte', sa.String(length=500), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('uf', 'ano', name='uq_teto_cota_uf_ano'),
    )
    op.create_index(op.f('ix_teto_cota_id'), 'teto_cota', ['id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_teto_cota_id'), table_name='teto_cota')
    op.drop_table('teto_cota')
    op.drop_index(op.f('ix_orientacoes_votacao_sigla_bancada'), table_name='orientacoes_votacao')
    op.drop_index(op.f('ix_orientacoes_votacao_votacao_id'), table_name='orientacoes_votacao')
    op.drop_index(op.f('ix_orientacoes_votacao_id'), table_name='orientacoes_votacao')
    op.drop_table('orientacoes_votacao')
