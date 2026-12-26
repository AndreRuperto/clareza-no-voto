from datetime import date

from pydantic import BaseModel, ConfigDict, computed_field

# Carga feita por script, sem conferência registro a registro nas fontes (ADR 008).
# Quem confere pelo /admin troca `verificado_por` pelo próprio nome, e o rótulo some.
ORIGENS_NAO_CONFERIDAS = frozenset({"curadoria_em_massa"})


class ApontamentoEticoResponse(BaseModel):
    id: int
    politico_id: int
    tipo: str
    descricao: str | None = None
    fonte_url: str | None = None
    data: date | None = None
    status: str = "em_andamento"
    verificado_por: str | None = None
    data_verificacao: date | None = None

    model_config = ConfigDict(from_attributes=True)

    @computed_field
    @property
    def conferido(self) -> bool:
        """Falso enquanto o registro veio de carga em massa e ninguém o conferiu na fonte."""
        return self.verificado_por not in ORIGENS_NAO_CONFERIDAS
