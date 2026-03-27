from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class NoticiaResponse(BaseModel):
    id: int
    politico_id: int
    titulo: str
    descricao: str | None = None
    fonte: str | None = None
    url: str
    data_publicacao: date | None = None
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)
