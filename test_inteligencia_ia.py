
from pprint import pprint

from app.core.database import SessionLocal
from app.services.inteligencia_service import InteligenciaService
from app.services.inteligencia_ia_service import InteligenciaIAService


def testar():
    db = SessionLocal()

    try:
        print("\nConsultando indicadores do PostgreSQL...")

        indicadores_service = InteligenciaService(db)
        indicadores = indicadores_service.obter_indicadores()

        print("\nEnviando indicadores para o Azure AI...")

        ia_service = InteligenciaIAService()
        insights = ia_service.gerar_insights(indicadores)

        print("\n========== INSIGHTS HEMOCONNECT ==========")
        pprint(insights)

        print("\nTotal de insights:", len(insights))
        print("\nTESTE CONCLUÍDO COM SUCESSO!")

    except Exception as erro:
        print("\nERRO NO TESTE:")
        print(f"{type(erro).__name__}: {erro}")
        raise

    finally:
        db.close()


if __name__ == "__main__":
    testar()
