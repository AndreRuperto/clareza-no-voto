from pydantic import BaseModel


class IndicadorImpactoResponse(BaseModel):
    id: int
    nome: str
    valor: float
    ano: int
    uf: str | None = None
    municipio: str | None = None
    fonte: str | None = None

    class Config:
        from_attributes = True
