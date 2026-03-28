from datetime import date

from pydantic import BaseModel, ConfigDict


class PoliticoBase(BaseModel):
    nome: str
    nome_social: str | None = None
    foto_url: str | None = None
    cargo_atual: str
    partido: str | None = None
    estado: str | None = None


class PoliticoResponse(PoliticoBase):
    id: int
    municipio: str | None = None
    legislatura: int | None = None
    data_inicio_mandato: date | None = None
    data_fim_mandato: date | None = None

    model_config = ConfigDict(from_attributes=True)


class PoliticoDetail(PoliticoResponse):
    data_nascimento: date | None = None
    id_externo_camara: str | None = None
    id_externo_senado: str | None = None
    id_externo_tse: str | None = None


class PoliticoFilters(BaseModel):
    cargo: str | None = None
    partido: str | None = None
    estado: str | None = None
    nome: str | None = None
    page: int = 1
    per_page: int = 20
