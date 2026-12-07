from datetime import date
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, Date, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity, TimestampMixin


class HistoricoDoacao(BaseEntity, TimestampMixin):
    """
    Entidade de Histórico de Doações (tabela 'historico_doacoes').
    """
    __tablename__ = "historico_doacoes"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    hemocentro_id: Mapped[int] = mapped_column(ForeignKey("hemocentros.id", ondelete="CASCADE"), nullable=False)
    data_doacao: Mapped[date] = mapped_column(Date, nullable=False)
    quantidade_ml: Mapped[int] = mapped_column(Integer, default=450)
    status: Mapped[str] = mapped_column(String(50), default="Confirmada")
    motivo_rejeicao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
