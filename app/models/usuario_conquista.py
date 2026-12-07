from datetime import datetime
from sqlalchemy import ForeignKey, DateTime, func, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity

class UsuarioConquista(BaseEntity):
    __tablename__ = "usuario_conquistas"

    __table_args__ = (
        UniqueConstraint(
            "usuario_id",
            "conquista_id",
            name="uq_usuario_conquista"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"),
        nullable=False
    )

    conquista_id: Mapped[int] = mapped_column(
        ForeignKey("conquistas.id", ondelete="CASCADE"),
        nullable=False
    )

    data_conquista: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.now()
    )