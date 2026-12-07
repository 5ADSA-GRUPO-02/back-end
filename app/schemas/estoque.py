from datetime import datetime
from pydantic import BaseModel, ConfigDict

class EstoqueBase(BaseModel):
    hemocentro_id: int
    tipo_sanguineo: str
    quantidade_bolsas: int = 0
    capacidade_recomendada: int = 100

class EstoqueEntrada(BaseModel):
    quantidade: int

class EstoqueAjusteRapido(BaseModel):
    delta: int


class EstoqueResponse(EstoqueBase):
    id: int
    status_estoque: str
    ultima_atualizacao: datetime

    model_config = ConfigDict(from_attributes=True)
