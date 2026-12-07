
import os
import shutil
import tempfile

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.services.audio_service import transcrever_audio


router = APIRouter(prefix="/audio", tags=["Áudio"])


@router.post("", summary="Transcrever áudio para texto")
def transcrever_audio_endpoint(audio: UploadFile = File(...)):

    nome_arquivo = (audio.filename or "").lower()

    if not nome_arquivo.endswith(".wav"):
        raise HTTPException(
            status_code=400,
            detail="Por enquanto, envie um arquivo de áudio WAV."
        )

    caminho_temporario = None

    try:
        with tempfile.NamedTemporaryFile(
            suffix=".wav",
            delete=False
        ) as arquivo_temporario:
            caminho_temporario = arquivo_temporario.name
            shutil.copyfileobj(audio.file, arquivo_temporario)

        resultado = transcrever_audio(caminho_temporario)

        if not resultado["texto"].strip():
            raise HTTPException(
                status_code=422,
                detail="Nenhuma fala foi identificada no áudio."
            )

        return {
            "sucesso": True,
            "transcricao": resultado["texto"],
            "idioma": resultado["idioma"],
            "provedor": resultado["provedor"]
        }

    except ValueError as erro:
        raise HTTPException(status_code=422, detail=str(erro))

    except HTTPException:
        raise

    except Exception as erro:
        print(f"[Audio] Erro na transcrição: {erro}")
        raise HTTPException(
            status_code=500,
            detail="Não foi possível transcrever o áudio."
        )

    finally:
        audio.file.close()

        if caminho_temporario and os.path.exists(caminho_temporario):
            try:
                os.remove(caminho_temporario)
            except PermissionError as erro:
                print(
                    f"[Audio] Não foi possível excluir o temporário: {erro}"
                )
