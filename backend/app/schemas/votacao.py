from datetime import date

from pydantic import BaseModel, ConfigDict


class VotacaoResponse(BaseModel):
    id: int
    proposicao_id: str | None = None
    data: date
    descricao: str | None = None
    resumo_simples: str | None = None
    resultado: str | None = None
    casa: str

    model_config = ConfigDict(from_attributes=True)


class VotoPoliticoResponse(BaseModel):
    id: int
    politico_id: int
    votacao_id: int
    voto: str

    model_config = ConfigDict(from_attributes=True)


class VotoNaVotacao(VotacaoResponse):
    voto: str | None = None


class ResumoVotos(BaseModel):
    por_voto: dict[str, int]


class PaginaVotacoes(BaseModel):
    itens: list[VotoNaVotacao]
    total: int
    page: int
    per_page: int
    resumo: ResumoVotos
