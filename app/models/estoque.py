from datetime import datetime
from sqlalchemy import String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import BaseEntity

class EstoqueSangue(BaseEntity):
    """
    Entidade para controle das bolsas de sangue de cada Hemocentro.
    """
    __tablename__ = "estoque_sangue"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hemocentro_id: Mapped[int] = mapped_column(ForeignKey("hemocentros.id", ondelete="CASCADE"), nullable=False)
    tipo_sanguineo: Mapped[str] = mapped_column(String(5), nullable=False)
    quantidade_bolsas: Mapped[int] = mapped_column(Integer, default=0)
    capacidade_recomendada: Mapped[int] = mapped_column(Integer, default=100)
    status_estoque: Mapped[str] = mapped_column(String(30), default="Normal")
    ultima_atualizacao: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def atualizar_status(self) -> str:
        """Calcula o nível com base na capacidade recomendada."""
        if self.capacidade_recomendada <= 0:
            self.status_estoque = "Normal"
            return self.status_estoque

        porcentagem = (self.quantidade_bolsas / self.capacidade_recomendada) * 100
        if porcentagem <= 20:
            self.status_estoque = "Crítico"
        elif porcentagem <= 50:
            self.status_estoque = "Alerta"
        elif porcentagem <= 90:
            self.status_estoque = "Normal"
        else:
            self.status_estoque = "Estável"
        return self.status_estoque

    def adicionar_bolsas(self, quantidade: int):
        if quantidade <= 0:
            raise ValueError("A quantidade adicionada deve ser positiva.")
        self.quantidade_bolsas += quantidade
        self.atualizar_status()

    def remover_bolsas(self, quantidade: int):
        if quantidade <= 0:
            raise ValueError("A quantidade retirada deve ser positiva.")
        if quantidade > self.quantidade_bolsas:
            raise ValueError(f"Estoque insuficiente. Disponível: {self.quantidade_bolsas}")
        self.quantidade_bolsas -= quantidade
        self.atualizar_status()
