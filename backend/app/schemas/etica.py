from datetime import date

from pydantic import BaseModel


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

    class Config:
        from_attributes = True
