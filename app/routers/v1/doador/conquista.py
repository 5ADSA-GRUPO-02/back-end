
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import obter_doador_atual

from app.models.doador import Doador

from app.schemas.conquista import ConquistaResponse
from app.services.conquista_service import ConquistaService


router = APIRouter(
    prefix="/conquistas",
    tags=["Conquistas"]
)


@router.get(
    "/minhas",
    response_model=List[ConquistaResponse],
    summary="Listar conquistas do doador autenticado"
)
def listar_minhas_conquistas(
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    """
    Retorna todas as conquistas disponíveis,
    indicando quais o doador já desbloqueou.
    """

    service = ConquistaService(db)

    try:
        resultado = service.listar_conquistas_usuario(
            usuario_id=doador_logado.id
        )

        db.commit()

        return resultado

    except Exception as e:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Erro ao consultar conquistas: {str(e)}"
        )
