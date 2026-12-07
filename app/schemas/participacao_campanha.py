
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ParticipacaoCampanhaResponse(BaseModel):
    id: int
    campanha_id: int
    usuario_id: int
    status: str
    data_confirmacao: datetime
    atualizado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class ParticipacaoCampanhaStatusUpdate(BaseModel):
    status: str


class ParticipacaoCampanhaCreateResponse(BaseModel):
    mensagem: str
    participacao: ParticipacaoCampanhaResponse
