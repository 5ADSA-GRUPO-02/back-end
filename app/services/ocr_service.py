import base64
import json
import os
from openai import AzureOpenAI, OpenAI

OCR_PROMPT = (
    "Analise esta imagem de comprovante ou carteira de doação de sangue. "
    "Extraia os dados e retorne APENAS um JSON válido com as chaves: "
    "comprovante_valido (boolean), nome_doador (string ou null), "
    "data_doacao (string YYYY-MM-DD ou null), hemocentro (string ou null), "
    "tipo_sanguineo (string ou null)."
)


def _parse_json(texto: str) -> dict:
    limpo = texto.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(limpo)


def analisar_comprovante_ocr(image_bytes: bytes, mime_type: str = "image/jpeg") -> dict:
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    image_url = f"data:{mime_type};base64,{b64}"

    messages = [
        {
            "role": "user",
            "content": [
                {"type": "text", "text": OCR_PROMPT},
                {"type": "image_url", "image_url": {"url": image_url}},
            ],
        }
    ]

    # 1. Principal: Azure OpenAI (gpt-4.1-mini)
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if endpoint and api_key:
        try:
            azure_client = AzureOpenAI(
                azure_endpoint=endpoint,
                api_key=api_key,
                api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
                timeout=30.0,
            )
            deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini")
            resp = azure_client.chat.completions.create(
                model=deployment,
                messages=messages,
                response_format={"type": "json_object"},
                temperature=0.0,
            )
            dados = _parse_json(resp.choices[0].message.content)
            return {"dados": dados, "provedor": "azure", "modelo": deployment}
        except Exception as e:
            print(f"[OCR] Falha no Azure, acionando fallback Ollama: {e}")

    # 2. Fallback: Ollama local (minicpm-v)
    ollama_client = OpenAI(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        api_key="ollama",
        timeout=60.0,
    )
    ollama_model = os.getenv("OLLAMA_OCR_MODEL", "minicpm-v")
    resp = ollama_client.chat.completions.create(
        model=ollama_model,
        messages=messages,
        temperature=0.0,
    )
    dados = _parse_json(resp.choices[0].message.content)
    return {"dados": dados, "provedor": "ollama", "modelo": ollama_model}