from sqlalchemy import String, Text, Integer, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity, TimestampMixin

class AlertaRadar(BaseEntity, TimestampMixin):
    """
    Entidade de Alertas de Sangue / Radar Inteligente (tabela 'alertas_radar').
    """
    __tablename__ = "alertas_radar"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hemocentro_id: Mapped[int] = mapped_column(ForeignKey("hemocentros.id", ondelete="CASCADE"), nullable=False)
    tipo_sanguineo_alvo: Mapped[str] = mapped_column(String(5), nullable=False)
    grau_urgencia: Mapped[str] = mapped_column(String(30), nullable=False)
    raio_km: Mapped[int] = mapped_column(Integer, nullable=False)
    mensagem: Mapped[str] = mapped_column(Text, nullable=False)
    duracao: Mapped[str] = mapped_column(String(50), nullable=False)
    total_destinatarios: Mapped[int] = mapped_column(Integer, default=0)
    total_agendamentos_gerados: Mapped[int] = mapped_column(Integer, default=0)
    total_doacoes_efetivadas: Mapped[int] = mapped_column(Integer, default=0)
    status_alerta: Mapped[str] = mapped_column(String(30), default="Ativo")
