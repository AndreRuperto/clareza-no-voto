"""Remove índices de id que duplicam as chaves primárias.

Revision ID: 7da20c6d12a1
Revises: a7c1e9d3f5b2

Nenhum dado, chave primária, chave estrangeira ou índice natural é removido.
"""
from alembic import op

revision = "7da20c6d12a1"
down_revision = "a7c1e9d3f5b2"
branch_labels = None
depends_on = None

TABELAS = (
    "apontamentos_eticos",
    "emendas_parlamentares",
    "financiamentos_campanha",
    "gastos",
    "indicadores_impacto",
    "noticias",
    "orientacoes_votacao",
    "politicos",
    "presencas",
    "processos_judiciais",
    "promessas",
    "redes_sociais",
    "teto_cota",
    "usuarios",
    "votacoes",
    "votos_politicos",
)


def upgrade() -> None:
    # CONCURRENTLY precisa de autocommit. IF EXISTS permite retomar uma
    # migração parcialmente executada se o deploy for interrompido.
    # Cada chave primária continua indexando id e garantindo sua unicidade.
    with op.get_context().autocommit_block():
        for tabela in TABELAS:
            op.execute(f'DROP INDEX CONCURRENTLY IF EXISTS "public"."ix_{tabela}_id"')


def downgrade() -> None:
    # Restaura os índices antigos. Pode bloquear escritas durante a criação;
    # execute apenas numa janela de manutenção se for necessário reverter.
    for tabela in TABELAS:
        op.create_index(f"ix_{tabela}_id", tabela, ["id"], unique=False)
