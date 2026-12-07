
from pydantic import BaseModel, Field
from typing import List


class GeolocalizacaoRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    raio_km: float = Field(default=20, gt=0, le=500)


class HemocentroProximoResponse(BaseModel):
    id: int
    nome: str
    endereco: str | None = None
    bairro: str | None = None
    cidade: str | None = None
    estado: str | None = None
    telefone: str | None = None
    latitude: float
    longitude: float
    distancia_km: float


class HemocentrosProximosResponse(BaseModel):
    total: int
    raio_km: float
    hemocentros: List[HemocentroProximoResponse]
