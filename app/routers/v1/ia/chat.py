from typing import List, Optional, Dict
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from app.services.chatbot_service import responder_chatbot

router = APIRouter(prefix="/chat", tags=["Chatbot"])


class ChatRequest(BaseModel):
    mensagem: str = Field(..., min_length=1, max_length=1000)
    historico: Optional[List[Dict[str, str]]] = Field(
        default=None,
        description="Histórico prévio de mensagens [{'role': 'user'|'assistant', 'content': '...'}]"
    )


@router.post("", summary="Enviar mensagem para o assistente virtual HemoIA")
def chat_endpoint(payload: ChatRequest):
    if not payload.mensagem.strip():
        raise HTTPException(status_code=400, detail="Mensagem vazia.")
    return responder_chatbot(payload.mensagem.strip(), payload.historico)
