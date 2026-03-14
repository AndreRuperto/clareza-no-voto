from sqlalchemy import Boolean, Column, Integer, String, Table, ForeignKey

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
