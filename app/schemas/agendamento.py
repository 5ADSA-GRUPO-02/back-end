from datetime import datetime
from pydantic import BaseModel, ConfigDict

class AgendamentoBase(BaseModel):
    usuario_id: int
    hemocentro_id: int
    data_hora: datetime

class AgendamentoCreate(AgendamentoBase):
    pass

class AgendamentoResponse(AgendamentoBase):
    id: int
    status: str
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
