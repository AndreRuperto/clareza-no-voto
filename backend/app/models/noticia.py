from sqlalchemy import Column, Integer, String, Date, Text, ForeignKey, DateTime, func

from app.core.database import Base


class Noticia(Base):
    __tablename__ = "noticias"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    titulo = Column(Text, nullable=False)
    descricao = Column(Text, nullable=True)
    fonte = Column(String(255), nullable=True)
    url = Column(Text, nullable=False, unique=True)
    data_publicacao = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
