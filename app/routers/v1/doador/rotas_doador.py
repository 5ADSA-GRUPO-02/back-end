from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.doador import (
    DoadorCreate, 
    DoadorLogin, 
    DoadorResponse, 
    TokenResponse, 
    AptidaoResponse
)
from app.schemas.agendamento import AgendamentoCreate, AgendamentoResponse
from app.schemas.doacao import DoacaoResponse, DoacaoRegistroCreate
from app.schemas.campanha import CampanhaResponse
from app.schemas.alerta import AlertaRadarResponse
from app.schemas.hemocentro import HemocentroResponse
from app.services.doador_service import DoadorService
from app.services.agendamento_service import AgendamentoService
from app.services.hemocentro_service import HemocentroService
from app.core.security import obter_doador_atual
from app.models.doador import Doador
from app.models.alerta import AlertaRadar
from app.models.hemocentro import Hemocentro
from typing import List, Optional
from app.schemas.alerta import (
    AlertaRadarResponse,
    AlertaRadarDoadorResponse
)
from app.services.campanha_service import CampanhaService
from app.schemas.campanha import CampanhaDoadorResponse

from app.services.alerta_radar_service import AlertaRadarService


from app.services.doacao_service import DoacaoService

from app.services.inteligencia_service import InteligenciaService
from app.services.inteligencia_ia_service import InteligenciaIAService

router = APIRouter()

@router.post("/login", response_model=TokenResponse, summary="Autenticar Doador e Gerar Token JWT")
def login_doador(dados: DoadorLogin, db: Session = Depends(get_db)):
    """Autentica o doador via e-mail e senha, retornando o token de acesso Bearer JWT."""
    try:
        service = DoadorService(db)
        return service.autenticar_doador(dados.email, dados.senha)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erro interno: {str(e)}")

@router.get("/me", response_model=DoadorResponse, summary="Obter dados do Doador autenticado (Rota Privada)")
def obter_meu_perfil(doador_logado: Doador = Depends(obter_doador_atual)):
    """Retorna os dados cadastrais do doador logado através do token Bearer."""
    return doador_logado

@router.post("/cadastro", response_model=DoadorResponse, status_code=status.HTTP_201_CREATED, summary="Cadastrar novo Doador")
def cadastrar_doador(dados: DoadorCreate, db: Session = Depends(get_db)):
    """Realiza o cadastro do doador com seus dados pessoais, biométricos e endereço."""
    try:
        service = DoadorService(db)
        return service.cadastrar_doador(dados)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erro interno no servidor: {str(e)}")

@router.get("/ultimo", response_model=DoadorResponse, summary="Obter último Doador cadastrado")
def obter_ultimo_doador(db: Session = Depends(get_db)):
    """Retorna o doador mais recentemente cadastrado."""
    service = DoadorService(db)
    doadores = service.listar_todos()
    if not doadores:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nenhum doador cadastrado.")
    return doadores[-1]

@router.get("/perfil/{doador_id}", response_model=DoadorResponse, summary="Obter dados do perfil do Doador")
def obter_perfil(doador_id: int, db: Session = Depends(get_db)):
    """Consulta dados cadastrais do doador pelo ID."""
    service = DoadorService(db)
    doador = service.buscar_por_id(doador_id)
    if not doador:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Doador não encontrado.")
    return doador

@router.get("/aptidao/{doador_id}", response_model=AptidaoResponse, summary="Checar status de aptidão para doação")
def verificar_aptidao(doador_id: int, db: Session = Depends(get_db)):
    """
    Executa a regra de negócio POO para checar se o doador está apto:
    - Intervalo mínimo de doação (homens 60 dias, mulheres 90 dias)
    - Peso mínimo de 50 kg
    - Faixa etária permitida (16 a 69 anos)
    """
    try:
        service = DoadorService(db)
        return service.verificar_aptidao(doador_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))

@router.post("/agendamentos", response_model=AgendamentoResponse, status_code=status.HTTP_201_CREATED, summary="Agendar doação em um Hemocentro")
def criar_agendamento(dados: AgendamentoCreate, db: Session = Depends(get_db)):
    """Cria um agendamento prévio garantindo a validação de aptidão do doador."""
    try:
        service = AgendamentoService(db)
        return service.criar_agendamento(dados)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/agendamentos/{doador_id}", response_model=List[AgendamentoResponse], summary="Listar agendamentos do Doador")
def listar_meus_agendamentos(doador_id: int, db: Session = Depends(get_db)):
    """Retorna os agendamentos já realizados pelo doador."""
    service = AgendamentoService(db)
    return service.listar_por_doador(doador_id)

@router.get("/historico-doacoes/{doador_id}", response_model=List[DoacaoResponse], summary="Histórico de doações realizadas")
def listar_historico_doacoes(doador_id: int, db: Session = Depends(get_db)):
    """Consulta todas as doações já efetivadas pelo doador."""
    service = DoadorService(db)
    return service.obter_historico_doacoes(doador_id)

@router.get(
    "/campanhas-ativas",
    response_model=List[CampanhaDoadorResponse],
    summary="Listar campanhas compatíveis com o doador autenticado"
)
def listar_campanhas(
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    service = CampanhaService(db)

    return service.listar_campanhas_para_doador(
        usuario_id=doador_logado.id,
        tipo_sanguineo=doador_logado.tipo_sanguineo
    )

@router.post(
    "/campanhas/{campanha_id}/participar",
    status_code=status.HTTP_200_OK,
    summary="Confirmar participação em campanha"
)
def confirmar_participacao_campanha(
    campanha_id: int,
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    service = CampanhaService(db)

    try:
        participacao = service.confirmar_participacao(
            campanha_id=campanha_id,
            usuario_id=doador_logado.id,
            tipo_sanguineo=doador_logado.tipo_sanguineo
        )

        return {
            "mensagem": "Participação confirmada com sucesso!",
            "participacao": participacao
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete(
    "/campanhas/{campanha_id}/participar",
    status_code=status.HTTP_200_OK,
    summary="Cancelar participação em campanha"
)
def cancelar_participacao_campanha(
    campanha_id: int,
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    service = CampanhaService(db)

    try:
        participacao = service.cancelar_participacao(
            campanha_id=campanha_id,
            usuario_id=doador_logado.id
        )

        return {
            "mensagem": "Participação cancelada com sucesso!",
            "participacao": participacao
        }

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get(
    "/alertas-radar",
    response_model=List[AlertaRadarDoadorResponse],
    summary="Listar alertas compatíveis com o doador autenticado"
)
def listar_alertas_ativos(
    latitude: Optional[float] = None,
    longitude: Optional[float] = None,
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    """
    Retorna alertas ativos compatíveis com o tipo sanguíneo
    do doador autenticado.

    A localização é opcional:
    - Com coordenadas: aplica o raio de cada alerta.
    - Sem coordenadas: retorna todos os alertas compatíveis.
    """

    if (latitude is None) != (longitude is None):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Informe latitude e longitude juntas."
        )

    if latitude is not None and not -90 <= latitude <= 90:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Latitude inválida."
        )

    if longitude is not None and not -180 <= longitude <= 180:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Longitude inválida."
        )

    service = AlertaRadarService(db)

    return service.listar_alertas_compativeis(
        tipo_sanguineo=doador_logado.tipo_sanguineo,
        latitude=latitude,
        longitude=longitude
    )


@router.get("/hemocentros", response_model=List[HemocentroResponse], summary="Listar hemocentros disponíveis para agendamento")
def listar_hemocentros_para_agendamento(db: Session = Depends(get_db)):
    """Lista todos os hemocentros disponíveis para que o doador possa agendar uma doação."""
    hemocentros = db.query(Hemocentro).all()
    return hemocentros


@router.post(
    "/doacoes/registrar",
    response_model=DoacaoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar doação através do comprovante OCR"
)
def registrar_doacao(
    dados: DoacaoRegistroCreate,
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    service = DoacaoService(db)

    try:
        return service.registrar_doacao(
            usuario_id=doador_logado.id,
            dados=dados
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Erro interno ao registrar a doação."
        )


@router.get(
    "/insights",
    summary="Consultar inteligência e indicadores de toda a rede HemoConnect"
)
def obter_insights_rede(
    doador_logado: Doador = Depends(obter_doador_atual),
    db: Session = Depends(get_db)
):
    """
    Retorna indicadores consolidados de toda a rede HemoConnect,
    gráficos e três insights gerados pelo Azure AI.
    """

    try:
        # 1. Calcula os indicadores reais no PostgreSQL
        indicadores_service = InteligenciaService(db)
        indicadores = indicadores_service.obter_indicadores()

        # 2. Gera os três insights com Azure AI
        ia_service = InteligenciaIAService()
        insights = ia_service.gerar_insights(indicadores)

        # 3. Retorna os dados para o aplicativo
        return {
            "resumo": indicadores["resumo"],
            "graficos": indicadores["graficos"],
            "insights": insights
        }

    except Exception:
        import logging

        logging.exception(
            "Erro ao gerar inteligência da rede HemoConnect."
        )

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Não foi possível gerar os indicadores de inteligência."
        )
