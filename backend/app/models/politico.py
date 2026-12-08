from sqlalchemy import Column, Date, Integer, String

from app.core.database import Base


class Politico(Base):
    __tablename__ = "politicos"

    id = Column(Integer, primary_key=True, index=True)
    nome = Column(String(255), nullable=False, index=True)
    nome_social = Column(String(255), nullable=True)
    foto_url = Column(String(500), nullable=True)
    data_nascimento = Column(Date, nullable=True)
    cpf = Column(String(14), nullable=True, unique=True)
    cargo_atual = Column(String(50), nullable=False)
    partido = Column(String(50), nullable=True)
    estado = Column(String(2), nullable=True)
    municipio = Column(String(255), nullable=True)
    legislatura = Column(Integer, nullable=True)
    data_inicio_mandato = Column(Date, nullable=True)
    data_fim_mandato = Column(Date, nullable=True)
    id_externo_camara = Column(String(50), nullable=True, unique=True)
    id_externo_senado = Column(String(50), nullable=True, unique=True)
    id_externo_tse = Column(String(50), nullable=True, unique=True)
