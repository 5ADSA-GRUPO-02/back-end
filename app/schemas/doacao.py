from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, Field


class DoacaoBase(BaseModel):
    usuario_id: int
    hemocentro_id: int
    data_doacao: date
    quantidade_ml: int = 450


class DoacaoCreate(DoacaoBase):
    pass


class DoacaoRegistroCreate(BaseModel):
    hemocentro_id: int
    data_doacao: date
    quantidade_ml: int = Field(default=450, ge=1, le=1000)


class DoacaoRejeicaoRequest(BaseModel):
    motivo: Optional[str] = Field(default=None, max_length=500)


class DoacaoResponse(DoacaoBase):
    id: int
    status: str
    motivo_rejeicao: Optional[str] = None
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class DoacaoHemocentroResponse(BaseModel):
    id: int
    usuario_id: int
    hemocentro_id: int
    nome_doador: str
    tipo_sanguineo: str
    data_doacao: date
    quantidade_ml: int
    status: str
    motivo_rejeicao: Optional[str] = None
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
