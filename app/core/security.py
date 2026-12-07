from datetime import datetime, timedelta
from typing import Optional, Any
import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import get_db
from app.models.doador import Doador
from app.models.hemocentro import GestorHemocentro


# Esquema de autenticação Bearer para OpenAPI / Swagger
security_scheme = HTTPBearer(auto_error=False)

def gerar_hash_senha(senha_pura: str) -> str:
    """Gera hash seguro com bcrypt e salt aleatório."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(senha_pura.encode("utf-8"), salt).decode("utf-8")

def verificar_senha(senha_pura: str, senha_armazenada: str) -> bool:
    """
    Verifica se a senha pura confere com o hash bcrypt.
    Possui retrocompatibilidade com senhas em texto puro legadas.
    """
    if not senha_armazenada:
        return False
    
    # Se for um hash bcrypt válido ($2a$, $2b$ ou $2y$)
    if senha_armazenada.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(
                senha_pura.encode("utf-8"), 
                senha_armazenada.encode("utf-8")
            )
        except Exception:
            return False
            
    # Fallback para senhas salvas em texto puro antes da migração
    return senha_pura == senha_armazenada

def criar_token_acesso(dados: dict, delta_expiracao: Optional[timedelta] = None) -> str:
    """Cria um token JWT assinado com expiração."""
    payload = dados.copy()
    if delta_expiracao:
        expira = datetime.utcnow() + delta_expiracao
    else:
        expira = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    
    payload.update({"exp": expira, "iat": datetime.utcnow()})
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def decodificar_token(token: str) -> dict:
    """Decodifica e valida assinatura e expiração do JWT."""
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expirado. Por favor, faça login novamente.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except (jwt.InvalidTokenError, Exception):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        )

def obter_doador_atual(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> Doador:
    """
    Dependência de rota para validar o Bearer token e retornar o doador autenticado.
    """
    if not auth or not auth.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação ausente ou inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    payload = decodificar_token(auth.credentials)
    doador_id = payload.get("sub")
    if not doador_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sem identificador de usuário válido.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    doador = db.query(Doador).filter(Doador.id == int(doador_id)).first()
    if not doador:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Doador associado ao token não encontrado.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    return doador


def obter_gestor_atual(
    auth: Optional[HTTPAuthorizationCredentials] = Depends(security_scheme),
    db: Session = Depends(get_db)
) -> GestorHemocentro:
    """
    Dependência de rota para validar o Bearer token e retornar o gestor autenticado.
    Garante que o token pertença a um gestor e que o hemocentro seja obtido do cadastro.
    """
    if not auth or not auth.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de autenticação ausente ou inválido.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decodificar_token(auth.credentials)

    if payload.get("tipo") != "gestor":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso restrito a gestores de hemocentro.",
        )

    gestor_id = payload.get("sub")
    if not gestor_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token sem identificador de gestor válido.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        gestor_id_int = int(gestor_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Identificador de gestor inválido no token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    gestor = db.query(GestorHemocentro).filter(GestorHemocentro.id == gestor_id_int).first()
    if not gestor:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Gestor associado ao token não encontrado.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_hemocentro_id = payload.get("hemocentro_id")
    if token_hemocentro_id is not None and int(token_hemocentro_id) != gestor.hemocentro_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vínculo de hemocentro inválido no token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return gestor
