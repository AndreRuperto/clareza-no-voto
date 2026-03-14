from datetime import date

from pydantic import BaseModel


class GastoResponse(BaseModel):
    id: int
    politico_id: int
    data: date
    valor: float
    categoria: str | None = None
    fornecedor: str | None = None
    cnpj_fornecedor: str | None = None
    documento_url: str | None = None
    flag_atipico: bool = False

    class Config:
        from_attributes = True
