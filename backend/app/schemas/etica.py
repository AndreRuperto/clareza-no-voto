from datetime import date

from pydantic import BaseModel, ConfigDict


class ApontamentoEticoResponse(BaseModel):
    id: int
    politico_id: int
    tipo: str
    descricao: str | None = None
    fonte_url: str | None = None
    data: date | None = None
    status: str = "em_andamento"
    verificado_por: str | None = None
    data_verificacao: date | None = None

    model_config = ConfigDict(from_attributes=True)
