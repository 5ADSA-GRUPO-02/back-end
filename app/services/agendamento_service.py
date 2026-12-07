from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.agendamento import Agendamento
from app.models.doador import Doador
from app.models.hemocentro import Hemocentro
from app.schemas.agendamento import AgendamentoCreate

class AgendamentoService:
    """
    Serviço que orquestra agendamentos entre Doador e Hemocentro.
    """
    def __init__(self, db: Session):
        self.db = db

    def criar_agendamento(self, dados: AgendamentoCreate) -> Agendamento:
        doador = self.db.query(Doador).filter(Doador.id == dados.usuario_id).first()
        if not doador:
            raise ValueError(f"Doador com ID {dados.usuario_id} não encontrado.")

        apto, motivo = doador.esta_apto_a_doar()
        if not apto:
            raise ValueError(f"Não é possível agendar doação: {motivo}")

        hemocentro = self.db.query(Hemocentro).filter(Hemocentro.id == dados.hemocentro_id).first()
        if not hemocentro:
            raise ValueError(f"Hemocentro com ID {dados.hemocentro_id} não encontrado.")

        novo_agendamento = Agendamento(
            usuario_id=dados.usuario_id,
            hemocentro_id=dados.hemocentro_id,
            data_hora=dados.data_hora,
            status="Confirmado"
        )
        self.db.add(novo_agendamento)
        self.db.commit()
        self.db.refresh(novo_agendamento)
        return novo_agendamento

    def listar_por_doador(self, doador_id: int) -> List[Agendamento]:
        return self.db.query(Agendamento).filter(Agendamento.usuario_id == doador_id).all()

    def listar_por_hemocentro(self, hemocentro_id: int) -> List[Agendamento]:
        return self.db.query(Agendamento).filter(Agendamento.hemocentro_id == hemocentro_id).all()

    def cancelar_agendamento(self, agendamento_id: int, motivo: str = "") -> Agendamento:
        agendamento = self.db.query(Agendamento).filter(Agendamento.id == agendamento_id).first()
        if not agendamento:
            raise ValueError(f"Agendamento com ID {agendamento_id} não encontrado.")
        
        agendamento.cancelar(motivo)
        self.db.commit()
        self.db.refresh(agendamento)
        return agendamento
