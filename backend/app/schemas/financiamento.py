from pydantic import BaseModel, ConfigDict


class FinanciamentoCampanhaResponse(BaseModel):
    id: int
    politico_id: int
    ano_eleicao: int
    cargo_disputado: str | None = None
    numero_candidato: str | None = None
    total_receitas: float | None = None
    total_despesas: float | None = None
    doacoes_pf: float = 0
    doacoes_pj: float = 0
    fundo_partidario: float = 0
    fundo_eleitoral: float = 0
    limite_gastos: float | None = None
    divida_campanha: float = 0
    bens_declarados: float | None = None
    situacao_candidatura: str | None = None
    fonte_url: str | None = None

    model_config = ConfigDict(from_attributes=True)
