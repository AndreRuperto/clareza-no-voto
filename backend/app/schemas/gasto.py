from datetime import date

from pydantic import BaseModel, ConfigDict


class GastoResponse(BaseModel):
    id: int
    politico_id: int
    data: date
    valor: float
    categoria: str | None = None
    fornecedor: str | None = None
    cnpj_fornecedor: str | None = None
    documento_url: str | None = None
    flag_atipico: bool | None = False

    model_config = ConfigDict(from_attributes=True)


class CategoriaGasto(BaseModel):
    categoria: str | None = None
    valor: float


class ResumoGastos(BaseModel):
    quantidade: int
    valor_total: float
    mediana: float | None = None
    meses_com_gasto: int
    por_categoria: list[CategoriaGasto]


class PaginaGastos(BaseModel):
    itens: list[GastoResponse]
    total: int
    page: int
    per_page: int
    resumo: ResumoGastos
