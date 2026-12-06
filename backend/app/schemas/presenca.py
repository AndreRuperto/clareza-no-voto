from datetime import date

from pydantic import BaseModel, ConfigDict


class PresencaResponse(BaseModel):
    id: int
    politico_id: int
    sessao_id: str | None = None
    data: date
    presente: bool
    justificativa: str | None = None

    model_config = ConfigDict(from_attributes=True)


class ResumoPresenca(BaseModel):
    presentes: int
    faltas: int


class PaginaPresenca(BaseModel):
    itens: list[PresencaResponse]
    total: int
    page: int
    per_page: int
    resumo: ResumoPresenca
