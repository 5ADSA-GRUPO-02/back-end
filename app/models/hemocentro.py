from typing import Optional
from sqlalchemy import String, Text, Boolean, Numeric
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity, TimestampMixin

class Hemocentro(BaseEntity, TimestampMixin):
    """
    Entidade Hemocentro (tabela 'hemocentros' do banco de dados).
    """
    __tablename__ = "hemocentros"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    cnes_codigo: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    nome: Mapped[str] = mapped_column(String(150), nullable=False)
    cnpj: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email_institucional: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    telefone: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    responsavel: Mapped[str] = mapped_column(String(150), nullable=False)
    registro_institucional: Mapped[str] = mapped_column(String(100), nullable=False)
    
    # Endereço e Localização
    endereco: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bairro: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    cidade: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    estado: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)
    cep: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Numeric(10, 7), nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Numeric(10, 7), nullable=True)

    # Infraestrutura e Operação
    esfera_administrativa: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    possui_centro_cirurgico: Mapped[bool] = mapped_column(Boolean, default=False)
    atendimento_hospitalar: Mapped[bool] = mapped_column(Boolean, default=False)
    horario_funcionamento: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    tipo_atendimento: Mapped[str] = mapped_column(String(100), default="Com agendamento")
    avaliacao: Mapped[float] = mapped_column(Numeric(2, 1), default=5.0)

    def obter_endereco_formatado(self) -> str:
        partes = [p for p in [self.endereco, self.bairro, f"{self.cidade}/{self.estado}" if self.cidade and self.estado else None, self.cep] if p]
        return ", ".join(partes) if partes else "Endereço não informado"


class GestorHemocentro(BaseEntity, TimestampMixin):
    """
    Entidade de Gestores e Funcionários do Hemocentro (tabela 'gestores_hemocentro').
    """
    __tablename__ = "gestores_hemocentro"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    hemocentro_id: Mapped[int] = mapped_column(nullable=False)
    nome_completo: Mapped[str] = mapped_column(String(150), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    senha: Mapped[str] = mapped_column(String(255), nullable=False)
    cargo: Mapped[str] = mapped_column(String(100), default="Administrador")
