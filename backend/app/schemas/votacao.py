from datetime import date

from pydantic import BaseModel


class VotacaoResponse(BaseModel):
    id: int
    proposicao_id: str | None = None
    data: date
    descricao: str | None = None
    resumo_simples: str | None = None
    resultado: str | None = None
    casa: str

    class Config:
        from_attributes = True


class VotoPoliticoResponse(BaseModel):
    id: int
    politico_id: int
    votacao_id: int
    voto: str

    class Config:
        from_attributes = True
