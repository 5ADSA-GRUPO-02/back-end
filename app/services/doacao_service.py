from datetime import date
from typing import List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.doacao import HistoricoDoacao
from app.models.doador import Doador
from app.models.hemocentro import Hemocentro
from app.schemas.doacao import DoacaoRegistroCreate
from app.services.conquista_service import ConquistaService
from app.models.estoque import EstoqueSangue


class DoacaoService:

    def __init__(self, db: Session):
        self.db = db

    def registrar_doacao(
        self,
        usuario_id: int,
        dados: DoacaoRegistroCreate
    ) -> HistoricoDoacao:

        try:
            # 1. Verificar se o doador existe
            doador = self.db.query(Doador).filter(
                Doador.id == usuario_id
            ).first()

            if not doador:
                raise ValueError("Doador não encontrado.")

            # 2. Verificar se o hemocentro existe
            hemocentro = self.db.query(Hemocentro).filter(
                Hemocentro.id == dados.hemocentro_id
            ).first()

            if not hemocentro:
                raise ValueError("Hemocentro não encontrado.")

            # 3. Validar a data
            if dados.data_doacao > date.today():
                raise ValueError(
                    "A data da doação não pode ser futura."
                )

            # 4. Evitar registros duplicados
            duplicada = self.db.query(HistoricoDoacao).filter(
                HistoricoDoacao.usuario_id == usuario_id,
                HistoricoDoacao.data_doacao == dados.data_doacao
            ).first()

            if duplicada:
                raise ValueError(
                    "Já existe um registro de doação para esta data."
                )

            # 5. Criar registro aguardando validação
            nova_doacao = HistoricoDoacao(
                usuario_id=usuario_id,
                hemocentro_id=dados.hemocentro_id,
                data_doacao=dados.data_doacao,
                quantidade_ml=dados.quantidade_ml,
                status="Pendente"
            )

            self.db.add(nova_doacao)
            self.db.commit()
            self.db.refresh(nova_doacao)

            return nova_doacao

        except Exception:
            self.db.rollback()
            raise

    def listar_doacoes_hemocentro(
        self,
        hemocentro_id: int,
        status_filtro: Optional[str] = "Pendente"
    ) -> List[dict]:
        query = (
            self.db.query(HistoricoDoacao, Doador)
            .join(Doador, HistoricoDoacao.usuario_id == Doador.id)
            .filter(HistoricoDoacao.hemocentro_id == hemocentro_id)
        )

        if status_filtro and status_filtro.strip().lower() not in ("todos", "todas"):
            query = query.filter(
                func.lower(HistoricoDoacao.status) == status_filtro.strip().lower()
            )

        registros = query.order_by(
            HistoricoDoacao.criado_em.desc(),
            HistoricoDoacao.id.desc()
        ).all()

        return [
            {
                "id": doacao.id,
                "usuario_id": doacao.usuario_id,
                "hemocentro_id": doacao.hemocentro_id,
                "nome_doador": doador.nome_completo,
                "tipo_sanguineo": doador.tipo_sanguineo,
                "data_doacao": doacao.data_doacao,
                "quantidade_ml": doacao.quantidade_ml,
                "status": doacao.status,
                "motivo_rejeicao": doacao.motivo_rejeicao,
                "criado_em": doacao.criado_em,
            }
            for doacao, doador in registros
        ]

    def aprovar_doacao(
        self,
        doacao_id: int,
        hemocentro_id: int
    ) -> HistoricoDoacao:
        try:
            doacao = (
                self.db.query(HistoricoDoacao)
                .filter(HistoricoDoacao.id == doacao_id)
                .with_for_update()
                .first()
            )

            if not doacao:
                raise LookupError("Doação não encontrada.")

            if doacao.hemocentro_id != hemocentro_id:
                raise PermissionError(
                    "Você não tem permissão para aprovar doações de outro hemocentro."
                )

            if (doacao.status or "").strip().lower() != "pendente":
                raise ValueError(
                    f"A doação já foi processada com status '{doacao.status}'."
                )

            doador = (
                self.db.query(Doador)
                .filter(Doador.id == doacao.usuario_id)
                .with_for_update()
                .first()
            )

            if not doador:
                raise LookupError("Doador associado à doação não encontrado.")

            linhas_afetadas = (
                self.db.query(HistoricoDoacao)
                .filter(
                    HistoricoDoacao.id == doacao_id,
                    func.lower(HistoricoDoacao.status) == "pendente",
                )
                .update(
                    {HistoricoDoacao.status: "Confirmada"},
                    synchronize_session="fetch",
                )
            )

            if linhas_afetadas != 1:
                raise ValueError(
                    "A doação já foi processada por outra requisição."
                )

            # Atualiza a última doação do usuário.
            if (
                not doador.ultima_doacao
                or doacao.data_doacao > doador.ultima_doacao
            ):
                doador.ultima_doacao = doacao.data_doacao

            # Entrada de exatamente uma bolsa no estoque.
            self.adicionar_bolsa_por_doacao(doacao, doador)

            # Atualiza as conquistas.
            ConquistaService(self.db).verificar_e_desbloquear(
                doacao.usuario_id
            )

            # Confirma tudo na mesma transação.
            self.db.commit()
            self.db.refresh(doacao)

            return doacao

        except Exception:
            self.db.rollback()
            raise
    def rejeitar_doacao(
        self,
        doacao_id: int,
        hemocentro_id: int,
        motivo: Optional[str] = None
    ) -> HistoricoDoacao:
        try:
            doacao = (
                self.db.query(HistoricoDoacao)
                .filter(HistoricoDoacao.id == doacao_id)
                .with_for_update()
                .first()
            )

            if not doacao:
                raise LookupError("Doação não encontrada.")

            if doacao.hemocentro_id != hemocentro_id:
                raise PermissionError(
                    "Você não tem permissão para rejeitar doações de outro hemocentro."
                )

            if (doacao.status or "").strip().lower() != "pendente":
                raise ValueError(
                    f"A doação já foi processada com status '{doacao.status}'."
                )

            valores_atualizacao = {
                HistoricoDoacao.status: "Rejeitada"
            }

            if motivo and motivo.strip():
                valores_atualizacao[
                    HistoricoDoacao.motivo_rejeicao
                ] = motivo.strip()

            linhas_afetadas = (
                self.db.query(HistoricoDoacao)
                .filter(
                    HistoricoDoacao.id == doacao_id,
                    func.lower(HistoricoDoacao.status) == "pendente",
                )
                .update(
                    valores_atualizacao,
                    synchronize_session="fetch"
                )
            )

            if linhas_afetadas != 1:
                raise ValueError(
                    "A doação já foi processada por outra requisição."
                )

            self.db.commit()
            self.db.refresh(doacao)

            return doacao

        except Exception:
            self.db.rollback()
            raise
    def adicionar_bolsa_por_doacao(
            self,
            doacao: HistoricoDoacao,
            doador: Doador
        ) -> EstoqueSangue:
            """
            Adiciona uma bolsa ao estoque quando uma doação é confirmada.
            Não realiza commit: a transação fica sob responsabilidade
            do método que está confirmando a doação.
            """

            tipo_sanguineo = (doador.tipo_sanguineo or "").strip().upper()

            tipos_validos = {
                "A+", "A-", "B+", "B-",
                "AB+", "AB-", "O+", "O-"
            }

            if tipo_sanguineo not in tipos_validos:
                raise ValueError(
                    "Tipo sanguíneo inválido ou não confirmado. "
                    "Não foi possível adicionar a bolsa ao estoque."
                )

            estoque = (
                self.db.query(EstoqueSangue)
                .filter(
                    EstoqueSangue.hemocentro_id == doacao.hemocentro_id,
                    EstoqueSangue.tipo_sanguineo == tipo_sanguineo
                )
                .with_for_update()
                .first()
            )

            if not estoque:
                raise ValueError(
                    f"Estoque do tipo sanguíneo {tipo_sanguineo} "
                    f"não cadastrado neste hemocentro."
                )

            estoque.adicionar_bolsas(1)

            return estoque