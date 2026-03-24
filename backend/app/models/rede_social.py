from sqlalchemy import Column, Integer, String, Float, ForeignKey, Date

from app.core.database import Base


class RedeSocial(Base):
    __tablename__ = "redes_sociais"

    id = Column(Integer, primary_key=True, index=True)
    politico_id = Column(Integer, ForeignKey("politicos.id"), nullable=False, index=True)
    plataforma = Column(String(50), nullable=False)  # instagram, twitter, youtube, tiktok
    username = Column(String(255), nullable=True)
    seguidores = Column(Integer, nullable=True)
    engajamento_medio = Column(Float, nullable=True)  # média de interações por post
    data_atualizacao = Column(Date, nullable=True)
