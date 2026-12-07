from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

class DoadorBase(BaseModel):
    nome_completo: str
    nome_social: Optional[str] = None
    data_nascimento: date
    cpf: str
    telefone: str
    email: str
    tipo_sanguineo: Optional[str] = "N/A"
    genero_biologico: Optional[str] = None
    peso: Optional[float] = None
    altura: Optional[float] = None
    cep: Optional[str] = None
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    complemento: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None

class DoadorCreate(DoadorBase):
    senha: str
    aceite_termos: bool = True
    aceite_privacidade: bool = True
    receber_alertas_sangue: Optional[bool] = True
    receber_lembretes: Optional[bool] = True

class DoadorLogin(BaseModel):
    email: str
    senha: str

class DoadorResponse(DoadorBase):
    id: int
    ultima_doacao: Optional[date] = None
    receber_alertas_sangue: bool
    receber_lembretes: bool
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    doador: DoadorResponse

class AptidaoResponse(BaseModel):
    doador_id: int
    nome_completo: str
    tipo_sanguineo: str
    apto: bool
    mensagem: str
    dias_para_proxima_doacao: int
