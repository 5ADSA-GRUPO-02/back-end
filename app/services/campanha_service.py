from datetime import date, datetime
from sqlalchemy.orm import Session
from sqlalchemy import func, and_

from app.models.campanha import Campanha
from app.models.hemocentro import Hemocentro
from app.models.participacao_campanha import ParticipacaoCampanha


class CampanhaService:

    def __init__(self, db: Session):
        self.db = db

    # ---------------------------------------------------------
    # COMPATIBILIDADE SANGUÍNEA
    # ---------------------------------------------------------

    @staticmethod
    def campanha_compativel(campanha_tipos, tipo_doador):
        """
        Verifica se o tipo sanguíneo do doador é compatível
        com os tipos definidos na campanha.

        Campanha sem tipos definidos é aberta para todos.
        """

        if not campanha_tipos or not campanha_tipos.strip():
            return True

        if not tipo_doador:
            return False

        tipos = [
            tipo.strip().upper()
            for tipo in campanha_tipos.split(",")
            if tipo.strip()
        ]

        return tipo_doador.strip().upper() in tipos

    # ---------------------------------------------------------
    # LISTAR CAMPANHAS PARA O DOADOR
    # ---------------------------------------------------------

    def listar_campanhas_para_doador(
        self,
        usuario_id: int,
        tipo_sanguineo: str
    ):

        hoje = date.today()

        # Subconsulta para contar participantes confirmados
        subquery_participantes = (
            self.db.query(
                ParticipacaoCampanha.campanha_id,
                func.count(ParticipacaoCampanha.id).label(
                    "total_participantes"
                )
            )
            .filter(
                ParticipacaoCampanha.status == "Confirmada"
            )
            .group_by(ParticipacaoCampanha.campanha_id)
            .subquery()
        )

        # Consulta principal
        resultados = (
            self.db.query(
                Campanha,
                Hemocentro,
                func.coalesce(
                    subquery_participantes.c.total_participantes,
                    0
                ).label("total_participantes"),
                ParticipacaoCampanha.status.label("minha_participacao")
            )
            .join(
                Hemocentro,
                Campanha.hemocentro_id == Hemocentro.id
            )
            .outerjoin(
                subquery_participantes,
                Campanha.id == subquery_participantes.c.campanha_id
            )
            .outerjoin(
                ParticipacaoCampanha,
                and_(
                    Campanha.id == ParticipacaoCampanha.campanha_id,
                    ParticipacaoCampanha.usuario_id == usuario_id
                )
            )
            .filter(
                Campanha.status.in_([
                    "Ativa",
                    "Em andamento",
                    "Programada"
                ]),
                Campanha.data_fim >= hoje,
            )
            .order_by(Campanha.data_inicio.asc())
            .all()
        )

        campanhas = []

        for campanha, hemocentro, total, minha_participacao in resultados:

            # Verifica compatibilidade sanguínea
            if not self.campanha_compativel(
                campanha.tipos_sanguineos_foco,
                tipo_sanguineo
            ):
                continue

            campanhas.append({
                "id": campanha.id,
                "hemocentro_id": campanha.hemocentro_id,
                "nome_campanha": campanha.nome_campanha,
                "descricao": campanha.descricao,
                "imagem_banner_url": campanha.imagem_banner_url,
                "tipos_sanguineos_foco": campanha.tipos_sanguineos_foco,
                "data_inicio": campanha.data_inicio,
                "data_fim": campanha.data_fim,
                "horario_funcionamento": campanha.horario_funcionamento,
                "meta_doacoes": campanha.meta_doacoes,
                "total_arrecadado": campanha.total_arrecadado or 0,
                "total_participantes": total,
                "status": campanha.status,
                "criado_em": campanha.criado_em,

                # Dados do hemocentro
                "nome_hemocentro": hemocentro.nome,
                "cidade": hemocentro.cidade,
                "estado": hemocentro.estado,
                "endereco": hemocentro.endereco,
                "bairro": hemocentro.bairro,
                "telefone": hemocentro.telefone,

                # Participação do usuário logado
                "minha_participacao": minha_participacao
            })

        return campanhas

    # ---------------------------------------------------------
    # CONFIRMAR PARTICIPAÇÃO
    # ---------------------------------------------------------

    def confirmar_participacao(
        self,
        campanha_id: int,
        usuario_id: int,
        tipo_sanguineo: str
    ):

        hoje = date.today()

        campanha = (
            self.db.query(Campanha)
            .filter(Campanha.id == campanha_id)
            .first()
        )

        if not campanha:
            raise ValueError("Campanha não encontrada.")

        if campanha.status not in [
            "Ativa",
            "Em andamento",
            "Programada"
        ]:
            raise ValueError("Esta campanha não está disponível.")

        if campanha.data_fim < hoje:
            raise ValueError("Esta campanha já foi encerrada.")

        if not self.campanha_compativel(
            campanha.tipos_sanguineos_foco,
            tipo_sanguineo
        ):
            raise ValueError(
                "Seu tipo sanguíneo não é compatível com esta campanha."
            )

        participacao = (
            self.db.query(ParticipacaoCampanha)
            .filter(
                ParticipacaoCampanha.campanha_id == campanha_id,
                ParticipacaoCampanha.usuario_id == usuario_id
            )
            .first()
        )

        # Se já existe uma participação, atualiza seu status
        if participacao:

            if participacao.status == "Confirmada":
                return participacao

            participacao.status = "Confirmada"
            participacao.data_confirmacao = datetime.now()
            participacao.atualizado_em = datetime.now()

        else:
            participacao = ParticipacaoCampanha(
                campanha_id=campanha_id,
                usuario_id=usuario_id,
                status="Confirmada"
            )

            self.db.add(participacao)

        try:
            self.db.commit()
            self.db.refresh(participacao)
            return participacao

        except Exception:
            self.db.rollback()
            raise

    # ---------------------------------------------------------
    # CANCELAR PARTICIPAÇÃO
    # ---------------------------------------------------------

    def cancelar_participacao(
        self,
        campanha_id: int,
        usuario_id: int
    ):

        participacao = (
            self.db.query(ParticipacaoCampanha)
            .filter(
                ParticipacaoCampanha.campanha_id == campanha_id,
                ParticipacaoCampanha.usuario_id == usuario_id
            )
            .first()
        )

        if not participacao:
            raise ValueError(
                "Você ainda não possui participação nesta campanha."
            )

        if participacao.status == "Cancelada":
            raise ValueError(
                "Sua participação já foi cancelada."
            )

        participacao.status = "Cancelada"
        participacao.atualizado_em = datetime.now()

        self.db.commit()
        self.db.refresh(participacao)

        return participacao
