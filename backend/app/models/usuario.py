from sqlalchemy import Boolean, Column, ForeignKey, Index, Integer, String, Table, func

from app.core.database import Base

usuario_politico_seguido = Table(
    "usuario_politico_seguido",
    Base.metadata,
    Column("usuario_id", Integer, ForeignKey("usuarios.id"), primary_key=True),
    Column("politico_id", Integer, ForeignKey("politicos.id"), primary_key=True),
)


class Usuario(Base):
    __tablename__ = "usuarios"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), nullable=False, unique=True, index=True)
    senha_hash = Column(String(255), nullable=True)
    nome = Column(String(255), nullable=True)
    provider_social = Column(String(50), nullable=True)
    is_admin = Column(Boolean, default=False)
    # Sobe a cada troca de senha ou "sair de todos os aparelhos"; tokens com versão antiga deixam de valer.
    token_versao = Column(Integer, nullable=False, default=0, server_default="0")


# O e-mail é gravado em minúsculas (schemas de auth); o índice garante a unicidade sem diferenciar caixa.
Index("uq_usuarios_email_lower", func.lower(Usuario.email), unique=True)
