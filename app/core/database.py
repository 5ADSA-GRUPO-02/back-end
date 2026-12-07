from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import settings

engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def get_db():
    """
    Injeção de dependência do FastAPI para fornecer a sessão com o banco de dados PostgreSQL.
    Fecha a conexão automaticamente ao fim de cada requisição.
    """
    db: Session = SessionLocal()
    try:
        yield db
    finally:
        db.close()
