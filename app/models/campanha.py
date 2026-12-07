from datetime import date
from typing import Optional
from sqlalchemy import String, Text, Integer, ForeignKey, Date
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity, TimestampMixin

class Campanha(BaseEntity, TimestampMixin):
    """
    Entidade de Campanhas de Doação (tabela 'campanhas').
    """
    __tablename__ = "campanhas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hemocentro_id: Mapped[int] = mapped_column(ForeignKey("hemocentros.id", ondelete="CASCADE"), nullable=False)
    nome_campanha: Mapped[str] = mapped_column(String(150), nullable=False)
    descricao: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    imagem_banner_url: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    tipos_sanguineos_foco: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    data_inicio: Mapped[date] = mapped_column(Date, nullable=False)
    data_fim: Mapped[date] = mapped_column(Date, nullable=False)
    horario_funcionamento: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    meta_doacoes: Mapped[int] = mapped_column(Integer, nullable=False)
    total_arrecadado: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(30), default="Ativa")
