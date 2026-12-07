from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.config import settings
from app.core.database import engine
from app.models.base import BaseEntity
from app.routers.v1.doador import rotas_doador
from app.routers.v1.hemocentro import rotas_hemocentro
from app.routers.v1.ia import chat as rotas_chat
from app.routers.v1.ia import ocr as rotas_ocr
from app.routers.v1.doador import geolocalizacao
from app.routers.v1.ia import audio as rotas_audio
from app.routers.v1.doador import conquista as rotas_conquista


try:
    BaseEntity.metadata.create_all(bind=engine)
    if engine.dialect.name == "postgresql":
        with engine.begin() as conn:
            conn.execute(text("ALTER TABLE historico_doacoes ADD COLUMN IF NOT EXISTS motivo_rejeicao TEXT;"))
    print("Conexao com o banco de dados estabelecida com sucesso!")
except Exception as erro:
    print(f"Aviso: Nao foi possivel conectar ao banco de dados no momento ({erro}).")
    print("Certifique-se de que o container PostgreSQL esta ativo (ex: docker compose up -d no diretorio database).")

tags_metadata = [
    {
        "name": "Portal do Doador",
        "description": "Endpoints consumidos pelo aplicativo móvel / web do doador (cadastro, aptidão, agendamentos, campanhas e histórico).",
    },
    {
        "name": "Portal do Hemocentro",
        "description": "Endpoints consumidos pelo painel administrativo da instituição (unidades, estoque de sangue, radar inteligente e registro de coletas).",
    },
    {
        "name": "Inteligência Artificial (HemoIA & OCR)",
        "description": "Endpoints do assistente conversacional HemoIA e extração inteligente de dados de comprovantes de doação.",
    },
    {
        "name": "Status",
        "description": "Monitoramento de saúde do backend.",
    },
]

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="API do HemoConnect estruturada em POO com separação de domínios para os portais do Doador, Hemocentro e Módulos de IA (HemoIA e OCR).",
    openapi_tags=tags_metadata,
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    rotas_doador.router,
    prefix=f"{settings.API_V1_PREFIX}/doador",
    tags=["Portal do Doador"]
)

app.include_router(
    rotas_hemocentro.router,
    prefix=f"{settings.API_V1_PREFIX}/hemocentro",
    tags=["Portal do Hemocentro"]
)

app.include_router(
    rotas_chat.router,
    prefix=f"{settings.API_V1_PREFIX}/ia",
    tags=["Inteligência Artificial (HemoIA & OCR)"]
)

app.include_router(
    rotas_ocr.router,
    prefix=f"{settings.API_V1_PREFIX}/ia",
    tags=["Inteligência Artificial (HemoIA & OCR)"]
)

app.include_router(geolocalizacao.router, prefix=f"{settings.API_V1_PREFIX}/doador", tags=["Geolocalização"])

app.include_router(
    rotas_audio.router,
    prefix=f"{settings.API_V1_PREFIX}/ia"
)

app.include_router(
    rotas_conquista.router,
    prefix=settings.API_V1_PREFIX,
    tags=["Conquistas"]
)

@app.get("/health", tags=["Status"])
def health_check():
    """Verifica se o backend está online e operante."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.PROJECT_VERSION
    }
