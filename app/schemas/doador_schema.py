from pydantic import BaseModel, EmailStr, Field
from datetime import date
from typing import Optional

class DoadorCreate(BaseModel):
    nome_completo: str = Field(..., max_length=150)
    nome_social: Optional[str] = Field(None, max_length=150)
    data_nascimento: date
    cpf: str = Field(..., regex=r'^\d{3}\.\d{3}\.\d{3}\-\d{2}$')
    telefone: str
    email: EmailStr
    senha: str = Field(..., min_length=8)
    tipo_sanguineo: Optional[str] = "N/A"
    peso: Optional[float] = None
    altura: Optional[float] = None
    genero_biologico: Optional[str] = None
    cep: str
    logradouro: Optional[str] = None
    numero: Optional[str] = None
    complemento: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    receber_alertas_sangue: Optional[bool] = True
    receber_lembretes: Optional[bool] = True
    receber_campanhas: Optional[bool] = False
    receber_conquistas: Optional[bool] = True
    aceite_termos: bool
    aceite_privacidade: bool
