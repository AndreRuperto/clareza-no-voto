from datetime import date
from typing import Literal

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
    # O que estava em votação, nas palavras da fonte (ADR 013)
    em_votacao: str | None = None
    em_votacao_situacao: Literal["informado", "nao_informado", "nao_coletado"]
    registro_oficial: str | None = None
    explicacao: str | None = None
    fonte_url: str | None = None


class ResumoVotos(BaseModel):
    por_voto: dict[str, int]


class PaginaVotacoes(BaseModel):
    itens: list[VotoNaVotacao]
    total: int
    page: int
    per_page: int
    resumo: ResumoVotos
