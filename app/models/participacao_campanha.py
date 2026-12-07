
from datetime import datetime

from sqlalchemy import String, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseEntity


class ParticipacaoCampanha(BaseEntity):
    """
    Registra a participação de um doador em uma campanha.
    """

    __tablename__ = "participacoes_campanhas"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True
    )

    campanha_id: Mapped[int] = mapped_column(
        ForeignKey("campanhas.id", ondelete="CASCADE"),
        nullable=False
    )

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="Confirmada",
        nullable=False
    )

    data_confirmacao: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        nullable=False
    )

    atualizado_em: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        nullable=False
    )
