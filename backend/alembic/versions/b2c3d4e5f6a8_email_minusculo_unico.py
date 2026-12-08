"""e-mail em minúsculas e único sem diferenciar caixa (A@x.com e a@x.com são a mesma conta)

Revision ID: b2c3d4e5f6a8
Revises: a1b2c3d4e5f7
"""
import sqlalchemy as sa

from alembic import op

revision = "b2c3d4e5f6a8"
down_revision = "a1b2c3d4e5f7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    con = op.get_bind()
    repetidos = con.execute(sa.text(
        "SELECT lower(trim(email)) AS e, count(*) FROM usuarios GROUP BY lower(trim(email)) HAVING count(*) > 1"
    )).fetchall()
    if repetidos:
        # Não escolhe sozinha qual conta manter: alguém precisa juntar as contas antes
        raise RuntimeError(
            f"{len(repetidos)} e-mail(s) com mais de uma conta (mesmo e-mail, caixa diferente). "
            "Junte as contas antes de aplicar esta migração."
        )
    op.execute("UPDATE usuarios SET email = lower(trim(email)) WHERE email <> lower(trim(email))")
    op.execute("CREATE UNIQUE INDEX uq_usuarios_email_lower ON usuarios (lower(email))")


def downgrade() -> None:
    op.execute("DROP INDEX uq_usuarios_email_lower")
