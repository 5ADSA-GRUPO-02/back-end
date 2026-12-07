
from datetime import datetime
from typing import Optional

from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseEntity, TimestampMixin


class Agendamento(BaseEntity, TimestampMixin):
    """
    Entidade Agendamento, conecta um Doador a um Hemocentro
    e opcionalmente a uma campanha.
    """
    __tablename__ = "agendamentos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False
    )

    hemocentro_id: Mapped[int] = mapped_column(
        ForeignKey("hemocentros.id", ondelete="CASCADE"),
        nullable=False
    )

    campanha_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("campanhas.id", ondelete="SET NULL"),
        nullable=True
    )

    data_hora: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="Confirmado"
    )

    def cancelar(self, motivo: str = ""):
        if self.status in ["Cancelado", "Concluído"]:
            raise ValueError(
                f"Não é possível cancelar um agendamento com status '{self.status}'."
            )

        self.status = "Cancelado"

    def concluir(self):
        if self.status != "Confirmado":
            raise ValueError(
                "Apenas agendamentos confirmados podem ser concluídos."
            )

        self.status = "Concluído"
