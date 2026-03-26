from pydantic import BaseModel, ConfigDict, computed_field


class EmendaParlamentarResponse(BaseModel):
    id: int
    politico_id: int
    id_plano_acao: int | None = None
    codigo_plano_acao: str | None = None
    ano: int
    numero_emenda: str | None = None
    situacao: str | None = None
    valor_custeio: float = 0
    valor_investimento: float = 0
    cnpj_beneficiario: str | None = None
    nome_beneficiario: str | None = None
    uf_beneficiario: str | None = None
    area_politica_publica: str | None = None

    @computed_field
    @property
    def valor_total(self) -> float:
        return self.valor_custeio + self.valor_investimento

    model_config = ConfigDict(from_attributes=True)
