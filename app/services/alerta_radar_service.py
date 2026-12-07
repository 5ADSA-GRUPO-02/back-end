
from typing import Optional, List

from sqlalchemy.orm import Session
from sqlalchemy import func, case, Float, cast

from app.models.alerta import AlertaRadar
from app.models.hemocentro import Hemocentro


class AlertaRadarService:

    def __init__(self, db: Session):
        self.db = db

    def listar_alertas_compativeis(
        self,
        tipo_sanguineo: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ) -> List[dict]:

        # Validação do tipo sanguíneo
        tipos_validos = [
            "A+", "A-", "B+", "B-",
            "AB+", "AB-", "O+", "O-"
        ]

        if tipo_sanguineo not in tipos_validos:
            return []

        # Consulta dos alertas ativos e informações do hemocentro
        query = (
            self.db.query(
                AlertaRadar,

                Hemocentro.nome.label("nome_hemocentro"),
                Hemocentro.cidade.label("cidade"),
                Hemocentro.estado.label("estado"),
                Hemocentro.endereco.label("endereco"),
                Hemocentro.bairro.label("bairro"),
                Hemocentro.telefone.label("telefone"),
                Hemocentro.horario_funcionamento.label(
                    "horario_funcionamento"
                ),
                Hemocentro.tipo_atendimento.label("tipo_atendimento"),
                Hemocentro.latitude.label("latitude"),
                Hemocentro.longitude.label("longitude")
            )
            .join(
                Hemocentro,
                AlertaRadar.hemocentro_id == Hemocentro.id
            )
            .filter(
                AlertaRadar.status_alerta == "Ativo",
                AlertaRadar.tipo_sanguineo_alvo == tipo_sanguineo
            )
        )

        # Cálculo da distância quando o usuário fornece localização
        if latitude is not None and longitude is not None:

            distancia = 6371 * func.acos(
                func.least(
                    1.0,
                    func.greatest(
                        -1.0,
                        (
                            func.cos(func.radians(latitude))
                            * func.cos(
                                func.radians(Hemocentro.latitude)
                            )
                            * func.cos(
                                func.radians(
                                    Hemocentro.longitude - longitude
                                )
                            )
                            + func.sin(func.radians(latitude))
                            * func.sin(
                                func.radians(Hemocentro.latitude)
                            )
                        )
                    )
                )
            )

            query = query.add_columns(
                cast(distancia, Float).label("distancia_km")
            )

            # Aplica o raio individual de cada alerta
            query = query.filter(
                Hemocentro.latitude.isnot(None),
                Hemocentro.longitude.isnot(None),
                distancia <= AlertaRadar.raio_km
            )

            query = query.order_by(
                case(
                    (AlertaRadar.grau_urgencia == "Crítico", 1),
                    (AlertaRadar.grau_urgencia == "Alto", 2),
                    (AlertaRadar.grau_urgencia == "Médio", 3),
                    else_=4
                ),
                distancia.asc(),
                AlertaRadar.criado_em.desc()
            )

        else:
            # Sem localização: não aplica filtro geográfico
            query = query.add_columns(
                cast(None, Float).label("distancia_km")
            )

            query = query.order_by(
                case(
                    (AlertaRadar.grau_urgencia == "Crítico", 1),
                    (AlertaRadar.grau_urgencia == "Alto", 2),
                    (AlertaRadar.grau_urgencia == "Médio", 3),
                    else_=4
                ),
                AlertaRadar.criado_em.desc()
            )

        resultados = query.all()

        alertas = []

        for resultado in resultados:

            alerta = resultado[0]

            distancia_km = resultado.distancia_km

            alertas.append({
                # Identificação do alerta
                "id": alerta.id,
                "hemocentro_id": alerta.hemocentro_id,

                # Informações do hemocentro
                "nome_hemocentro": resultado.nome_hemocentro,
                "cidade": resultado.cidade,
                "estado": resultado.estado,
                "endereco": resultado.endereco,
                "bairro": resultado.bairro,
                "telefone": resultado.telefone,
                "horario_funcionamento": (
                    resultado.horario_funcionamento
                ),
                "tipo_atendimento": resultado.tipo_atendimento,

                # Localização
                "latitude": (
                    float(resultado.latitude)
                    if resultado.latitude is not None else None
                ),
                "longitude": (
                    float(resultado.longitude)
                    if resultado.longitude is not None else None
                ),
                "distancia_km": (
                    round(float(distancia_km), 2)
                    if distancia_km is not None else None
                ),

                # Informações do alerta
                "tipo_sanguineo_alvo": alerta.tipo_sanguineo_alvo,
                "grau_urgencia": alerta.grau_urgencia,
                "raio_km": alerta.raio_km,
                "mensagem": alerta.mensagem,
                "duracao": alerta.duracao,
                "criado_em": alerta.criado_em
            })

        return alertas
