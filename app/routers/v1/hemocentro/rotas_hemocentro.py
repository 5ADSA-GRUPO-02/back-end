from typing import List, Optional
from fastapi import APIRouter, Body, Depends, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import security_scheme, decodificar_token, obter_gestor_atual
from app.models.hemocentro import GestorHemocentro
from app.schemas.hemocentro import (
    HemocentroCreate, 
    HemocentroResponse, 
    HemocentroLogin, 
    HemocentroTokenResponse,
    GestorCreate,
    GestorResponse,
    DashboardResponse
)
from app.schemas.estoque import EstoqueEntrada, EstoqueResponse, EstoqueAjusteRapido
from app.schemas.agendamento import AgendamentoResponse
from app.schemas.campanha import CampanhaCreate, CampanhaResponse
from app.schemas.alerta import AlertaRadarCreate, AlertaRadarResponse
from app.schemas.doacao import (
    DoacaoCreate,
    DoacaoHemocentroResponse,
    DoacaoRejeicaoRequest,
    DoacaoResponse,
)
from app.services.doacao_service import DoacaoService
from app.services.hemocentro_service import HemocentroService
from app.services.agendamento_service import AgendamentoService
from fastapi import Depends
from sqlalchemy.orm import Session

from app.models.hemocentro import GestorHemocentro

router = APIRouter()

@router.post("/login", response_model=HemocentroTokenResponse, summary="Autenticar Gestor/Hemocentro e Gerar Token JWT")
def login_hemocentro(dados: HemocentroLogin, db: Session = Depends(get_db)):
    """Autentica o gestor do hemocentro via e-mail e senha, retornando o token de acesso Bearer JWT e dados institucionais."""
    try:
        print(f"\n[LOGIN HEMOCENTRO] Recebida tentativa de login para o e-mail: '{dados.email}'")
        service = HemocentroService(db)
        resultado = service.autenticar(dados.email, dados.senha)
        print(f"[LOGIN HEMOCENTRO SUCESSO] Gestor: {resultado['gestor'].email} | Hemocentro: {resultado['hemocentro'].nome if resultado.get('hemocentro') else 'N/A'}\n")
        return resultado
    except ValueError as e:
        print(f"[LOGIN HEMOCENTRO FALHA 401] E-mail: '{dados.email}' - Motivo: {str(e)}\n")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e))
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"[LOGIN HEMOCENTRO ERRO 500] E-mail: '{dados.email}' - Erro: {str(e)}\n")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erro interno: {str(e)}")

@router.post("/gestores", response_model=GestorResponse, status_code=status.HTTP_201_CREATED, summary="Cadastrar Gestor do Hemocentro")
def cadastrar_gestor(dados: GestorCreate, db: Session = Depends(get_db)):
    """Cadastra um novo gestor/administrador para a unidade do hemocentro."""
    try:
        service = HemocentroService(db)
        return service.cadastrar_gestor(dados)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Erro interno: {str(e)}")

@router.get("/me", response_model=HemocentroTokenResponse, summary="Obter dados da conta do Hemocentro autenticado")
def obter_meu_hemocentro(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
):
    """Retorna os dados do gestor e do hemocentro logado via Bearer Token."""
    if not auth or not auth.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token ausente ou inválido.")
    
    payload = decodificar_token(auth.credentials)
    gestor_id = payload.get("sub")
    if not gestor_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token inválido.")
    
    gestor = db.query(GestorHemocentro).filter(GestorHemocentro.id == int(gestor_id)).first()
    if not gestor:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Gestor não encontrado.")
    
    service = HemocentroService(db)
    hemocentro = service.buscar_por_id(gestor.hemocentro_id)
    return {
        "access_token": auth.credentials,
        "token_type": "bearer",
        "gestor": gestor,
        "hemocentro": hemocentro
    }
# @router.get(
#     "/dashboard",
#     response_model=DashboardResponse,
#     summary="Dashboard do hemocentro do gestor autenticado"
# )
def obter_dashboard_geral(
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    service = HemocentroService(db)

    return service.obter_dashboard(
        gestor_logado.hemocentro_id
    )

@router.get("/unidades/{hemocentro_id}/dashboard", response_model=DashboardResponse, summary="Dashboard por Unidade")
def obter_dashboard_por_unidade(hemocentro_id: int, db: Session = Depends(get_db)):
    """Retorna dados agregados da tela inicial para a unidade solicitada."""
    service = HemocentroService(db)
    return service.obter_dashboard(hemocentro_id)



@router.post("/unidades", response_model=HemocentroResponse, status_code=status.HTTP_201_CREATED, summary="Cadastrar Hemocentro")
def cadastrar_hemocentro(dados: HemocentroCreate, db: Session = Depends(get_db)):
    """Cadastra um novo hemocentro no sistema e inicializa seus estoques de bolsas."""
    try:
        service = HemocentroService(db)
        return service.cadastrar_hemocentro(dados)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.get("/unidades", response_model=List[HemocentroResponse], summary="Listar todos os Hemocentros")
def listar_hemocentros(db: Session = Depends(get_db)):
    """Lista todos os hemocentros/bancos de sangue registrados."""
    service = HemocentroService(db)
    return service.listar_todos()

@router.get("/unidades/{hemocentro_id}", response_model=HemocentroResponse, summary="Obter detalhes do Hemocentro")
def obter_hemocentro(hemocentro_id: int, db: Session = Depends(get_db)):
    """Consulta detalhes cadastrais e operacionais de um hemocentro."""
    service = HemocentroService(db)
    hemocentro = service.buscar_por_id(hemocentro_id)
    if not hemocentro:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Hemocentro não encontrado.")
    return hemocentro

# --- Gestão de Estoque de Bolsas ---

@router.get(
    "/estoque",
    response_model=List[EstoqueResponse],
    summary="Consultar estoque do hemocentro autenticado"
)
def ver_estoque_autenticado(
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    service = HemocentroService(db)

    return service.obter_estoque(
        gestor_logado.hemocentro_id
    )
@router.get("/unidades/{hemocentro_id}/estoque", response_model=List[EstoqueResponse], summary="Consultar estoque de bolsas de sangue")
def ver_estoque_sangue(hemocentro_id: int, db: Session = Depends(get_db)):
    """Retorna os níveis de estoque e status (Crítico, Alerta, Normal, Estável) por tipo sanguíneo."""
    service = HemocentroService(db)
    return service.obter_estoque(hemocentro_id)

@router.patch("/estoque/{tipo_sanguineo}/ajuste")
def ajustar_estoque(
    tipo_sanguineo: str,
    dados: EstoqueAjusteRapido,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    service = HemocentroService(db)

    return service.ajustar_quantidade_estoque(
        gestor_logado.hemocentro_id,
        tipo_sanguineo,
        dados.delta
    )

@router.patch("/unidades/{hemocentro_id}/estoque/{tipo_sanguineo}/ajuste", response_model=EstoqueResponse, summary="Ajuste rápido de estoque por unidade")
def ajustar_estoque_por_unidade(
    hemocentro_id: int,
    tipo_sanguineo: str,
    dados: EstoqueAjusteRapido,
    db: Session = Depends(get_db)
):
    """Ajusta rapidamente a contagem de bolsas para a unidade indicada."""
    service = HemocentroService(db)
    return service.ajustar_quantidade_estoque(hemocentro_id, tipo_sanguineo, dados.delta)

@router.patch("/unidades/{hemocentro_id}/estoque/{tipo_sanguineo}", response_model=EstoqueResponse, summary="Entrada manual de bolsas no estoque")
def registrar_entrada_bolsa(
    hemocentro_id: int,
    tipo_sanguineo: str,
    dados: EstoqueEntrada,
    db: Session = Depends(get_db)
):
    """Adiciona bolsas ao estoque e recalcula automaticamente o status do estoque."""
    try:
        service = HemocentroService(db)
        return service.adicionar_bolsas_ao_estoque(hemocentro_id, tipo_sanguineo, dados.quantidade)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

# --- Agendamentos Recebidos ---

@router.get("/unidades/{hemocentro_id}/agendamentos", response_model=List[AgendamentoResponse], summary="Listar agendamentos recebidos")
def listar_agendamentos_recebidos(hemocentro_id: int, db: Session = Depends(get_db)):
    """Lista todos os agendamentos feitos por doadores para este hemocentro."""
    service = AgendamentoService(db)
    return service.listar_por_hemocentro(hemocentro_id)

# --- Campanhas ---

@router.get("/campanhas", response_model=List[CampanhaResponse], summary="Listar campanhas do hemocentro autenticado")
def listar_campanhas_autenticado(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
):
    """Lista as campanhas de conscientização e arrecadação do hemocentro logado."""
    service = HemocentroService(db)
    hemocentro_id = 1
    if auth and auth.credentials:
        try:
            payload = decodificar_token(auth.credentials)
            hid = payload.get("hemocentro_id")
            if hid:
                hemocentro_id = int(hid)
        except Exception:
            pass
    return service.listar_campanhas(hemocentro_id)

@router.get("/unidades/{hemocentro_id}/campanhas", response_model=List[CampanhaResponse], summary="Listar campanhas por unidade")
def listar_campanhas_por_unidade(hemocentro_id: int, db: Session = Depends(get_db)):
    """Lista todas as campanhas de uma unidade específica do hemocentro."""
    service = HemocentroService(db)
    return service.listar_campanhas(hemocentro_id)

@router.post("/campanhas", response_model=CampanhaResponse, status_code=status.HTTP_201_CREATED, summary="Criar campanha de arrecadação")
def criar_campanha(
    dados: CampanhaCreate,
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
):
    """Cria uma campanha de conscientização e doação para o hemocentro autenticado."""
    try:
        service = HemocentroService(db)
        hemocentro_id = None
        if auth and auth.credentials:
            try:
                payload = decodificar_token(auth.credentials)
                hid = payload.get("hemocentro_id")
                if hid:
                    hemocentro_id = int(hid)
            except Exception:
                pass
        return service.criar_campanha(dados, hemocentro_id_override=hemocentro_id)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

@router.patch("/campanhas/{campanha_id}/status", response_model=CampanhaResponse, summary="Alterar status da campanha")
def alterar_status_campanha(campanha_id: int, novo_status: str, db: Session = Depends(get_db)):
    """Altera o status da campanha (ex: Ativa <-> Finalizada)."""
    try:
        service = HemocentroService(db)
        return service.atualizar_status_campanha(campanha_id, novo_status)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


# --- Gestão e Validação de Doações ---

@router.get(
    "/doacoes",
    response_model=List[DoacaoHemocentroResponse],
    summary="Listar doações do hemocentro autenticado"
)
def listar_doacoes_hemocentro(
    status_filtro: Optional[str] = Query(default="Pendente", alias="status"),
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    """Lista doações vinculadas ao hemocentro do gestor autenticado (padrão: Pendente)."""
    service = DoacaoService(db)
    return service.listar_doacoes_hemocentro(
        hemocentro_id=gestor_logado.hemocentro_id,
        status_filtro=status_filtro
    )


@router.patch(
    "/doacoes/{doacao_id}/aprovar",
    response_model=DoacaoResponse,
    summary="Aprovar doação pendente"
)
def aprovar_doacao_pendente(
    doacao_id: int,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    """
    Aprova uma doação pendente do hemocentro autenticado:
    atualiza o status para Confirmada, atualiza ultima_doacao se mais recente e libera conquistas.
    """
    try:
        service = DoacaoService(db)
        return service.aprovar_doacao(
            doacao_id=doacao_id,
            hemocentro_id=gestor_logado.hemocentro_id
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


@router.patch(
    "/doacoes/{doacao_id}/rejeitar",
    response_model=DoacaoResponse,
    summary="Rejeitar doação pendente"
)
def rejeitar_doacao_pendente(
    doacao_id: int,
    dados: Optional[DoacaoRejeicaoRequest] = Body(default=None),
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    """Rejeita uma doação pendente do hemocentro autenticado mantendo o registro para consulta."""
    try:
        service = DoacaoService(db)
        motivo = dados.motivo if dados else None
        return service.rejeitar_doacao(
            doacao_id=doacao_id,
            hemocentro_id=gestor_logado.hemocentro_id,
            motivo=motivo
        )
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(e))


# --- Conclusão de Doação ---

@router.post("/doacoes/concluir", response_model=DoacaoResponse, status_code=status.HTTP_201_CREATED, summary="Registrar ou concluir doação realizada")
def registrar_doacao_concluida(
    dados: DoacaoCreate,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    """Registra ou aprova uma doação efetivada para o hemocentro do gestor autenticado."""
    if dados.hemocentro_id != gestor_logado.hemocentro_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Você não tem permissão para concluir doações em outro hemocentro."
        )
    try:
        service = HemocentroService(db)
        return service.registrar_doacao_concluida(dados)
    except LookupError as e:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(e))
    except PermissionError as e:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(e))
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))

    
@router.post(
    "/alertas-radar",
    response_model=AlertaRadarResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Emitir alerta do Radar Inteligente"
)
def emitir_alerta_radar(
    dados: AlertaRadarCreate,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    try:
        service = HemocentroService(db)

        return service.emitir_alerta_radar(
            dados=dados,
            hemocentro_id=gestor_logado.hemocentro_id
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get(
    "/alertas-radar",
    response_model=List[AlertaRadarResponse],
    summary="Listar alertas do hemocentro autenticado"
    )
def listar_alertas_radar(
        gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
        db: Session = Depends(get_db)
    ):
        service = HemocentroService(db)

        return service.listar_alertas_radar(
            gestor_logado.hemocentro_id
        )

@router.patch(
    "/alertas-radar/{alerta_id}/status",
    response_model=AlertaRadarResponse,
    summary="Atualizar status do alerta"
)
def alterar_status_alerta_radar(
    alerta_id: int,
    novo_status: str = Query(...),
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    try:
        service = HemocentroService(db)

        return service.atualizar_status_alerta_radar(
            alerta_id=alerta_id,
            hemocentro_id=gestor_logado.hemocentro_id,
            novo_status=novo_status
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/dashboard")
def obter_dashboard_geral(
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    service = HemocentroService(db)

    return service.obter_dashboard(
        gestor_logado.hemocentro_id
    )



@router.put(
    "/alertas-radar/{alerta_id}",
    response_model=AlertaRadarResponse,
    summary="Editar alerta do Radar Inteligente"
)
def editar_alerta_radar(
    alerta_id: int,
    dados: AlertaRadarCreate,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    try:
        service = HemocentroService(db)

        return service.editar_alerta_radar(
            alerta_id=alerta_id,
            hemocentro_id=gestor_logado.hemocentro_id,
            dados=dados
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
@router.put(
    "/campanhas/{campanha_id}",
    response_model=CampanhaResponse,
    summary="Editar campanha"
)
def editar_campanha(
    campanha_id: int,
    dados: CampanhaCreate,
    gestor_logado: GestorHemocentro = Depends(obter_gestor_atual),
    db: Session = Depends(get_db)
):
    try:
        service = HemocentroService(db)

        return service.editar_campanha(
            campanha_id=campanha_id,
            hemocentro_id=gestor_logado.hemocentro_id,
            dados=dados
        )

    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )