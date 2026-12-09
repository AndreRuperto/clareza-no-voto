from datetime import date

from pydantic import BaseModel, ConfigDict


class ProcessoJudicialResponse(BaseModel):
    id: int
    politico_id: int
    numero_processo: str
    numero_formatado: str | None = None
    tribunal: str
    classe: str | None = None
    assunto: str | None = None
    orgao_julgador: str | None = None
    data_ajuizamento: date | None = None
    data_ultima_atualizacao: date | None = None
    grau: str | None = None
    polo: str | None = None
    descricao_movimentacao: str | None = None
    papel: str | None = None

    model_config = ConfigDict(from_attributes=True)
