
from sqlalchemy.orm import Session
from sqlalchemy import func, Float, cast

from app.models.hemocentro import Hemocentro


class GeolocalizacaoService:

    def __init__(self, db: Session):
        self.db = db

    def buscar_hemocentros_proximos(
        self,
        latitude: float,
        longitude: float,
        raio_km: float = 20
    ):

        # Fórmula de Haversine
        distancia = 6371 * func.acos(
            func.least(
                1.0,
                func.greatest(
                    -1.0,
                    (
                        func.cos(func.radians(latitude))
                        * func.cos(func.radians(Hemocentro.latitude))
                        * func.cos(
                            func.radians(Hemocentro.longitude - longitude)
                        )
                        + func.sin(func.radians(latitude))
                        * func.sin(func.radians(Hemocentro.latitude))
                    )
                )
            )
        )

        resultados = (
            self.db.query(
                Hemocentro.id,
                Hemocentro.nome,
                Hemocentro.endereco,
                Hemocentro.bairro,
                Hemocentro.cidade,
                Hemocentro.estado,
                Hemocentro.telefone,
                Hemocentro.latitude,
                Hemocentro.longitude,
                cast(distancia, Float).label("distancia_km")
            )
            .filter(
                Hemocentro.latitude.isnot(None),
                Hemocentro.longitude.isnot(None),
                distancia <= raio_km
            )
            .order_by(distancia.asc())
            .all()
        )

        hemocentros = []

        for item in resultados:
            hemocentros.append({
                "id": item.id,
                "nome": item.nome,
                "endereco": item.endereco,
                "bairro": item.bairro,
                "cidade": item.cidade,
                "estado": item.estado,
                "telefone": item.telefone,
                "latitude": float(item.latitude),
                "longitude": float(item.longitude),
                "distancia_km": round(float(item.distancia_km), 2)
            })

        return {
            "total": len(hemocentros),
            "raio_km": raio_km,
            "hemocentros": hemocentros
        }
