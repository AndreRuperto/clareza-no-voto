from datetime import date

from pydantic import BaseModel, ConfigDict


class PromessaResponse(BaseModel):
    id: int
    politico_id: int
    texto: str
    categoria: str | None = None
    fonte_url: str | None = None
    data_promessa: date | None = None
    status: str = "impossivel_avaliar"
    verificado_por: str | None = None
    data_verificacao: date | None = None

    model_config = ConfigDict(from_attributes=True)
