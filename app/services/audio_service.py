
import os
import gc

import azure.cognitiveservices.speech as speechsdk


def transcrever_audio(caminho_audio: str) -> dict:
    endpoint = os.getenv("AZURE_SPEECH_ENDPOINT")
    chave = os.getenv("AZURE_SPEECH_KEY")

    if not endpoint or not chave:
        raise RuntimeError(
            "As configurações do Azure Speech não foram encontradas no .env."
        )

    audio_config = None
    recognizer = None

    try:
        speech_config = speechsdk.SpeechConfig(
            subscription=chave,
            endpoint=endpoint
        )

        speech_config.speech_recognition_language = "pt-BR"

        audio_config = speechsdk.audio.AudioConfig(
            filename=caminho_audio
        )

        recognizer = speechsdk.SpeechRecognizer(
            speech_config=speech_config,
            audio_config=audio_config
        )

        resultado = recognizer.recognize_once_async().get()

        if resultado.reason == speechsdk.ResultReason.RecognizedSpeech:
            return {
                "texto": resultado.text,
                "idioma": "pt-BR",
                "provedor": "azure_speech"
            }

        if resultado.reason == speechsdk.ResultReason.NoMatch:
            raise ValueError(
                "Não foi possível identificar uma fala no áudio."
            )

        if resultado.reason == speechsdk.ResultReason.Canceled:
            detalhes = resultado.cancellation_details

            raise RuntimeError(
                f"Falha no Azure Speech: "
                f"{detalhes.error_details or detalhes.reason}"
            )

        raise RuntimeError(
            "O Azure Speech retornou um resultado inesperado."
        )

    finally:
        # Libera as referências aos objetos do SDK.
        recognizer = None
        audio_config = None
        gc.collect()
