"""add financiamento emendas processos

Revision ID: a3f7b2e91d04
Revises: c93d8c407362
Create Date: 2026-03-26 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a3f7b2e91d04'
down_revision: Union[str, Sequence[str], None] = 'c93d8c407362'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('financiamentos_campanha',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('politico_id', sa.Integer(), nullable=False),
        sa.Column('ano_eleicao', sa.Integer(), nullable=False),
        sa.Column('cargo_disputado', sa.String(length=50), nullable=True),
        sa.Column('numero_candidato', sa.String(length=20), nullable=True),
        sa.Column('total_receitas', sa.Float(), nullable=True),
        sa.Column('total_despesas', sa.Float(), nullable=True),
        sa.Column('doacoes_pf', sa.Float(), nullable=True),
        sa.Column('doacoes_pj', sa.Float(), nullable=True),
        sa.Column('fundo_partidario', sa.Float(), nullable=True),
        sa.Column('fundo_eleitoral', sa.Float(), nullable=True),
        sa.Column('limite_gastos', sa.Float(), nullable=True),
        sa.Column('divida_campanha', sa.Float(), nullable=True),
        sa.Column('bens_declarados', sa.Float(), nullable=True),
        sa.Column('situacao_candidatura', sa.String(length=100), nullable=True),
        sa.Column('fonte_url', sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(['politico_id'], ['politicos.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_financiamentos_campanha_id'), 'financiamentos_campanha', ['id'], unique=False)
    op.create_index(op.f('ix_financiamentos_campanha_politico_id'), 'financiamentos_campanha', ['politico_id'], unique=False)
    op.create_index(op.f('ix_financiamentos_campanha_ano_eleicao'), 'financiamentos_campanha', ['ano_eleicao'], unique=False)

    op.create_table('emendas_parlamentares',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('politico_id', sa.Integer(), nullable=False),
        sa.Column('id_plano_acao', sa.Integer(), nullable=True),
        sa.Column('codigo_plano_acao', sa.String(length=50), nullable=True),
        sa.Column('ano', sa.Integer(), nullable=False),
        sa.Column('numero_emenda', sa.String(length=50), nullable=True),
        sa.Column('situacao', sa.String(length=100), nullable=True),
        sa.Column('valor_custeio', sa.Float(), nullable=True),
        sa.Column('valor_investimento', sa.Float(), nullable=True),
        sa.Column('cnpj_beneficiario', sa.String(length=20), nullable=True),
        sa.Column('nome_beneficiario', sa.String(length=500), nullable=True),
        sa.Column('uf_beneficiario', sa.String(length=2), nullable=True),
        sa.Column('area_politica_publica', sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(['politico_id'], ['politicos.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('id_plano_acao'),
    )
    op.create_index(op.f('ix_emendas_parlamentares_id'), 'emendas_parlamentares', ['id'], unique=False)
    op.create_index(op.f('ix_emendas_parlamentares_politico_id'), 'emendas_parlamentares', ['politico_id'], unique=False)
    op.create_index(op.f('ix_emendas_parlamentares_ano'), 'emendas_parlamentares', ['ano'], unique=False)

    op.create_table('processos_judiciais',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('politico_id', sa.Integer(), nullable=False),
        sa.Column('numero_processo', sa.String(length=50), nullable=False),
        sa.Column('numero_formatado', sa.String(length=50), nullable=True),
        sa.Column('tribunal', sa.String(length=20), nullable=False),
        sa.Column('classe', sa.String(length=200), nullable=True),
        sa.Column('assunto', sa.String(length=500), nullable=True),
        sa.Column('orgao_julgador', sa.String(length=300), nullable=True),
        sa.Column('data_ajuizamento', sa.Date(), nullable=True),
        sa.Column('data_ultima_atualizacao', sa.Date(), nullable=True),
        sa.Column('grau', sa.String(length=50), nullable=True),
        sa.Column('polo', sa.String(length=20), nullable=True),
        sa.Column('descricao_movimentacao', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['politico_id'], ['politicos.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_processos_judiciais_id'), 'processos_judiciais', ['id'], unique=False)
    op.create_index(op.f('ix_processos_judiciais_politico_id'), 'processos_judiciais', ['politico_id'], unique=False)
    op.create_index(op.f('ix_processos_judiciais_numero_processo'), 'processos_judiciais', ['numero_processo'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_processos_judiciais_numero_processo'), table_name='processos_judiciais')
    op.drop_index(op.f('ix_processos_judiciais_politico_id'), table_name='processos_judiciais')
    op.drop_index(op.f('ix_processos_judiciais_id'), table_name='processos_judiciais')
    op.drop_table('processos_judiciais')

    op.drop_index(op.f('ix_emendas_parlamentares_ano'), table_name='emendas_parlamentares')
    op.drop_index(op.f('ix_emendas_parlamentares_politico_id'), table_name='emendas_parlamentares')
    op.drop_index(op.f('ix_emendas_parlamentares_id'), table_name='emendas_parlamentares')
    op.drop_table('emendas_parlamentares')

    op.drop_index(op.f('ix_financiamentos_campanha_ano_eleicao'), table_name='financiamentos_campanha')
    op.drop_index(op.f('ix_financiamentos_campanha_politico_id'), table_name='financiamentos_campanha')
    op.drop_index(op.f('ix_financiamentos_campanha_id'), table_name='financiamentos_campanha')
    op.drop_table('financiamentos_campanha')
