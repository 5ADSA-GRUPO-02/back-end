import os
from pathlib import Path
from pydantic import BaseModel
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent.parent / ".env"
load_dotenv(dotenv_path=ENV_PATH)

class Settings(BaseModel):
    PROJECT_NAME: str = "HemoConnect API"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_PREFIX: str = "/api/v1"

    POSTGRES_USER: str = os.getenv("POSTGRES_USER")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD")
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST")
    POSTGRES_PORT: str = os.getenv("POSTGRES_PORT")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB")

    JWT_SECRET: str = os.getenv("JWT_SECRET", "hemoconnect_super_secreta_chave_jwt_2026_segura")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7

        # Azure AI Foundry
    # AZURE_AI_PROJECT_ENDPOINT: str = os.getenv(
    #     "AZURE_AI_PROJECT_ENDPOINT", ""
    # )

    # AZURE_AI_MODEL: str = os.getenv(
    #     "AZURE_AI_MODEL", ""
    # )
    #     # Azure AI Foundry - Inteligência
    # AZURE_AI_BASE_URL: str = os.getenv(
    #     "AZURE_AI_BASE_URL", ""
    # )

    # AZURE_AI_API_KEY: str = os.getenv(
    #     "AZURE_AI_API_KEY",
    #     os.getenv("AZURE_OPENAI_API_KEY", "")
    # )
    
        # Azure AI Foundry - configurações existentes
    AZURE_AI_PROJECT_ENDPOINT: str = os.getenv(
        "AZURE_AI_PROJECT_ENDPOINT", ""
    )

    # Azure AI Foundry - Inteligência HemoConnect
    AZURE_AI_BASE_URL: str = os.getenv(
        "AZURE_AI_BASE_URL", ""
    )

    AZURE_AI_API_KEY: str = os.getenv(
        "AZURE_AI_API_KEY",
        os.getenv("AZURE_OPENAI_API_KEY", "")
    )

    AZURE_AI_MODEL: str = os.getenv(
        "AZURE_AI_MODEL",
        os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini")
    )

    @property
    def DATABASE_URL(self) -> str:
        url_direta = os.getenv("DATABASE_URL")
        if url_direta:
            return url_direta

        return (
            f"postgresql+psycopg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}@"
            f"{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

settings = Settings()
