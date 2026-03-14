from pydantic import BaseModel, ConfigDict


class IndicadorImpactoResponse(BaseModel):
    id: int
    nome: str
    valor: float
    ano: int
    uf: str | None = None
    municipio: str | None = None
    fonte: str | None = None

    model_config = ConfigDict(from_attributes=True)
