from fastapi import APIRouter, File, HTTPException, UploadFile
from app.services.ocr_service import analisar_comprovante_ocr

router = APIRouter(prefix="/ocr", tags=["OCR Comprovante"])


@router.post("/comprovante", summary="Analisar comprovante ou carteirinha de doação via OCR multimodal")
async def ocr_comprovante_endpoint(arquivo: UploadFile = File(...)):
    if not arquivo.content_type or not (
        arquivo.content_type.startswith("image/") or arquivo.content_type == "application/octet-stream"
    ):
        raise HTTPException(status_code=400, detail="Envie uma imagem válida (JPG, PNG ou WEBP).")
    
    conteudo = await arquivo.read()
    if not conteudo:
        raise HTTPException(status_code=400, detail="O arquivo enviado está vazio.")
        
    mime_type = arquivo.content_type if arquivo.content_type.startswith("image/") else "image/jpeg"
    try:
        return analisar_comprovante_ocr(conteudo, mime_type=mime_type)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao processar imagem via OCR: {str(e)}")
