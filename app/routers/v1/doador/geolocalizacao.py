
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db

from app.schemas.geolocalizacao import (
    GeolocalizacaoRequest,
    HemocentrosProximosResponse
)

from app.services.geolocalizacao_service import GeolocalizacaoService


router = APIRouter(
    prefix="/geolocalizacao",
    tags=["Geolocalização"]
)


@router.get(
    "/hemocentros-proximos",
    response_model=HemocentrosProximosResponse,
    summary="Buscar hemocentros próximos da localização do usuário"
)
def buscar_hemocentros_proximos(
    latitude: float,
    longitude: float,
    raio_km: float = 20,
    db: Session = Depends(get_db)
):
    """
    Busca hemocentros próximos utilizando latitude e longitude.

    Parâmetros:
    - latitude: Latitude atual do usuário.
    - longitude: Longitude atual do usuário.
    - raio_km: Distância máxima da busca em quilômetros.
    """

    if not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latitude inválida."
        )

    if not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Longitude inválida."
        )

    if not 0 < raio_km <= 500:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="O raio deve ser maior que zero e menor ou igual a 500 km."
        )

    try:
        service = GeolocalizacaoService(db)

        return service.buscar_hemocentros_proximos(
            latitude=latitude,
            longitude=longitude,
            raio_km=raio_km
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro ao buscar hemocentros próximos."
        )
