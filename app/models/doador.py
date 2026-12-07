from datetime import date, datetime, timedelta
from typing import Optional, Tuple
from sqlalchemy import String, Date, Numeric, Boolean, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from app.models.base import BaseEntity, TimestampMixin


class Doador(BaseEntity, TimestampMixin):
    """
    Entidade Doador (tabela 'usuarios' do banco de dados).
    Representa o usuário do aplicativo/portal do Doador.
    """
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nome_completo: Mapped[str] = mapped_column(String(150), nullable=False)
    nome_social: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    data_nascimento: Mapped[date] = mapped_column(Date, nullable=False)
    cpf: Mapped[str] = mapped_column(String(14), unique=True, nullable=False)
    telefone: Mapped[str] = mapped_column(String(20), nullable=False)
    email: Mapped[str] = mapped_column(String(150), unique=True, nullable=False)
    senha: Mapped[str] = mapped_column(String(255), nullable=False)
    google_id: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)

    # Dados biométricos
    tipo_sanguineo: Mapped[str] = mapped_column(String(5), default="N/A")
    peso: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)
    altura: Mapped[Optional[float]] = mapped_column(Numeric(3, 2), nullable=True)
    genero_biologico: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    ultima_doacao: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    # Endereço
    cep: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    logradouro: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    numero: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    complemento: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    bairro: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    cidade: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    estado: Mapped[Optional[str]] = mapped_column(String(2), nullable=True)

    # Notificações e Preferências
    receber_alertas_sangue: Mapped[bool] = mapped_column(Boolean, default=True)
    receber_lembretes: Mapped[bool] = mapped_column(Boolean, default=True)
    receber_campanhas: Mapped[bool] = mapped_column(Boolean, default=False)
    receber_conquistas: Mapped[bool] = mapped_column(Boolean, default=True)

    # Termos e Auditoria
    aceite_termos: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    aceite_privacidade: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    data_aceite: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


    def calcular_idade(self, data_referencia: Optional[date] = None) -> int:
        hoje = data_referencia or date.today()
        idade = hoje.year - self.data_nascimento.year
        if (hoje.month, hoje.day) < (self.data_nascimento.month, self.data_nascimento.day):
            idade -= 1
        return idade

    def dias_para_proxima_doacao(self, data_referencia: Optional[date] = None) -> int:
        if not self.ultima_doacao:
            return 0
        hoje = data_referencia or date.today()
        intervalo = 60 if self.genero_biologico == "Masculino" else 90
        proxima_data = self.ultima_doacao + timedelta(days=intervalo)
        dias_restantes = (proxima_data - hoje).days
        return max(0, dias_restantes)

    def esta_apto_a_doar(self, data_referencia: Optional[date] = None) -> Tuple[bool, str]:
        hoje = data_referencia or date.today()
        idade = self.calcular_idade(hoje)

        if idade < 16:
            return False, f"Idade mínima para doação é 16 anos (idade atual: {idade} anos)."
        if idade > 69:
            return False, f"Idade máxima para doação é 69 anos (idade atual: {idade} anos)."

        if self.peso is not None and float(self.peso) < 50.0:
            return False, f"Peso mínimo exigido é 50 kg (peso atual: {self.peso} kg)."

        dias_restantes = self.dias_para_proxima_doacao(hoje)
        if dias_restantes > 0:
            return False, f"Aguarde mais {dias_restantes} dias para respeitar o intervalo mínimo de doação."

        return True, "Doador apto para realizar agendamento e doação!"
