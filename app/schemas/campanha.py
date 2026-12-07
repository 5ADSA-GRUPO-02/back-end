import re
from datetime import date, datetime
from typing import Optional, Any
from pydantic import BaseModel, ConfigDict, field_validator

def normalizar_data(valor: Any) -> date:
    if isinstance(valor, date):
        return valor
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, str):
        v = valor.strip()
        # Formato ISO YYYY-MM-DD
        if re.match(r"^\d{4}-\d{2}-\d{2}$", v):
            try:
                return datetime.strptime(v, "%Y-%m-%d").date()
            except ValueError:
                pass
        # Formato brasileiro DD/MM/YYYY
        if re.match(r"^\d{2}/\d{2}/\d{4}$", v):
            try:
                return datetime.strptime(v, "%d/%m/%Y").date()
            except ValueError:
                pass
        # Apenas dígitos (ex: 17112026 -> DDMMYYYY)
        digitos = re.sub(r"\D", "", v)
        if len(digitos) == 8:
            try:
                dia = int(digitos[:2])
                mes = int(digitos[2:4])
                ano = int(digitos[4:])
                return date(ano, mes, dia)
            except ValueError:
                pass
    try:
        return datetime.fromisoformat(str(valor)).date()
    except Exception:
        return date.today()

class CampanhaBase(BaseModel):
    hemocentro_id: Optional[int] = None
    nome_campanha: str
    descricao: Optional[str] = None
    imagem_banner_url: Optional[str] = None
    tipos_sanguineos_foco: Optional[str] = None
    data_inicio: Any
    data_fim: Any
    horario_funcionamento: Optional[str] = None
    meta_doacoes: int

    @field_validator("data_inicio", "data_fim", mode="before")
    @classmethod
    def validar_e_converter_datas(cls, v: Any) -> date:
        return normalizar_data(v)


class CampanhaCreate(CampanhaBase):
    pass

class CampanhaResponse(CampanhaBase):
    id: int
    total_arrecadado: int
    status: str
    criado_em: datetime

    model_config = ConfigDict(from_attributes=True)

class CampanhaDoadorResponse(BaseModel):
    """
    Dados de uma campanha destinados à exibição no aplicativo do doador.
    """
    id: int
    hemocentro_id: int

    nome_campanha: str
    descricao: Optional[str] = None
    imagem_banner_url: Optional[str] = None
    tipos_sanguineos_foco: Optional[str] = None

    data_inicio: date
    data_fim: date

    horario_funcionamento: Optional[str] = None

    meta_doacoes: int
    total_arrecadado: int
    total_participantes: int = 0

    status: str
    criado_em: datetime

    nome_hemocentro: str
    cidade: Optional[str] = None
    estado: Optional[str] = None
    endereco: Optional[str] = None
    bairro: Optional[str] = None
    telefone: Optional[str] = None

    minha_participacao: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)
