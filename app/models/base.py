from datetime import datetime
from sqlalchemy import DateTime
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

class BaseEntity(DeclarativeBase):
    """Classe base compartilhada por todas as entidades ORM do HemoConnect."""
    pass

class TimestampMixin:
    """Mixin POO para auditoria temporal comum a múltiplas entidades."""
    criado_em: Mapped[datetime] = mapped_column(
        DateTime, 
        default=datetime.utcnow, 
        nullable=False
    )
