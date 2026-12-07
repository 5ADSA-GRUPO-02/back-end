from typing import Optional
from datetime import datetime
from pydantic import BaseModel, ConfigDict

class HemocentroBase(BaseModel):
    cnes_codigo: Optional[str] = None
    nome: str
    cnpj: str
    email_institucional: str
    telefone: Optional[str] = None
    responsavel: str
    registro_institucional: str
    endereco: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    cep: Optional[str] = None
    horario_funcionamento: Optional[str] = None
    tipo_atendimento: Optional[str] = "Com agendamento"

class HemocentroCreate(HemocentroBase):
    pass

class HemocentroResponse(HemocentroBase):
    id: int
    avaliacao: float
    endereco_completo: Optional[str] = None
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)


class HemocentroLogin(BaseModel):
    email: str
    senha: str


class GestorCreate(BaseModel):
    hemocentro_id: int
    nome_completo: str
    email: str
    senha: str
    cargo: Optional[str] = "Administrador"


class GestorResponse(BaseModel):
    id: int
    hemocentro_id: int
    nome_completo: str
    email: str
    cargo: str
    criado_em: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class HemocentroTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    gestor: Optional[GestorResponse] = None
    hemocentro: Optional[HemocentroResponse] = None


class DashboardItemEstoque(BaseModel):
    id: int
    tipo_sanguineo: str
    quantidade_bolsas: int
    capacidade_recomendada: int
    percentual: int
    status_estoque: str


class MetricasDashboard(BaseModel):
    estoque_total: int
    doacoes_hoje: int
    doacoes_crescimento: str = "Sem movimentação"
    agendamentos_hoje: int
    alertas_ativos: int


class RadarSugestao(BaseModel):
    tipo_sanguineo: Optional[str] = None
    status: str
    quantidade_bolsas: int
    doadores_elegiveis_proximos: int
    descricao: str


class DashboardResponse(BaseModel):
    hemocentro_id: int
    nome_hemocentro: str
    metricas: MetricasDashboard
    estoque: list[DashboardItemEstoque]
    radar: RadarSugestao


class MetricasDashboard(BaseModel):
    estoque_total: int
    doacoes_hoje: int
    doacoes_crescimento: str = "Sem movimentação"
    agendamentos_hoje: int
    participacoes_campanhas_hoje: int = 0
    alertas_ativos: int