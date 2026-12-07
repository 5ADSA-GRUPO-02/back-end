from sqlalchemy import String, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity

class Conquista(BaseEntity):
    __tablename__ = "conquistas"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(100), nullable=False)
    descricao: Mapped[str | None] = mapped_column(Text, nullable=True)
    icone_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    criterio_tipo: Mapped[str | None] = mapped_column(String(50), nullable=True)
    criterio_valor: Mapped[int | None] = mapped_column(Integer, nullable=True)