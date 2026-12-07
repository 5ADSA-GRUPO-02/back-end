
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ConquistaResponse(BaseModel):
    id: int
    titulo: str
    descricao: Optional[str] = None
    icone_url: Optional[str] = None

    criterio_tipo: Optional[str] = None
    criterio_valor: Optional[int] = None

    desbloqueada: bool
    data_conquista: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
