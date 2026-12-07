
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class AlertaRadarBase(BaseModel):
    tipo_sanguineo_alvo: str
    grau_urgencia: str
    raio_km: int
    mensagem: str
    duracao: str


class AlertaRadarCreate(AlertaRadarBase):
    pass


class AlertaRadarResponse(AlertaRadarBase):
    id: int
    hemocentro_id: int
    total_destinatarios: int
    total_agendamentos_gerados: int
    total_doacoes_efetivadas: int
    status_alerta: str
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class AlertaRadarDoadorResponse(BaseModel):
    id: int
    hemocentro_id: int

    # Hemocentro
    nome_hemocentro: str
    cidade: Optional[str] = None
    estado: Optional[str] = None
    endereco: Optional[str] = None
    bairro: Optional[str] = None
    telefone: Optional[str] = None
    horario_funcionamento: Optional[str] = None
    tipo_atendimento: Optional[str] = None

    # Localização
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    distancia_km: Optional[float] = None

    # Alerta
    tipo_sanguineo_alvo: str
    grau_urgencia: str
    raio_km: int
    mensagem: str
    duracao: str
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)
