from datetime import date

from pydantic import BaseModel


class PresencaResponse(BaseModel):
    id: int
    politico_id: int
    sessao_id: str | None = None
    data: date
    presente: bool
    justificativa: str | None = None

    class Config:
        from_attributes = True
