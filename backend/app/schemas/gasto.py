from datetime import date

from pydantic import BaseModel, ConfigDict, computed_field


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
    ano_competencia: int | None = None

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def data_suspeita(self) -> bool:
        """A data publicada não combina com o ano da despesa (erro de digitação na fonte)."""
        if self.ano_competencia is None:
            return False
        return abs(self.data.year - self.ano_competencia) > 1 or self.data > date.today()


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
