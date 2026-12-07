import os
from openai import AzureOpenAI, OpenAI

SYSTEM_PROMPT = (
    "Você é o assistente virtual do HemoConnect, focado em doação de sangue, "
    "pré-triagem informativa, requisitos para doar e localização de hemocentros. "
    "Responda de forma clara, acolhedora e objetiva em português."
)


def _get_azure_client() -> AzureOpenAI | None:
    endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
    api_key = os.getenv("AZURE_OPENAI_API_KEY")
    if not endpoint or not api_key:
        return None
    return AzureOpenAI(
        azure_endpoint=endpoint,
        api_key=api_key,
        api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-10-21"),
        timeout=20.0,
    )


def _get_ollama_client() -> OpenAI:
    return OpenAI(
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        api_key="ollama",
        timeout=30.0,
    )


def responder_chatbot(mensagem: str, historico: list[dict] | None = None) -> dict:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if historico:
        messages.extend(historico)
    messages.append({"role": "user", "content": mensagem})

    # 1. Principal: Azure OpenAI (gpt-4.1-mini)
    azure_client = _get_azure_client()
    if azure_client:
        try:
            deployment = os.getenv("AZURE_OPENAI_DEPLOYMENT", "gpt-4.1-mini")
            resp = azure_client.chat.completions.create(
                model=deployment,
                messages=messages,
                temperature=0.4,
            )
            return {
                "resposta": resp.choices[0].message.content,
                "provedor": "azure",
                "modelo": deployment,
            }
        except Exception as e:
            print(f"[Chatbot] Falha no Azure, acionando fallback Ollama: {e}")

    # 2. Fallback: Ollama local (qwen2.5:3b)
    ollama_client = _get_ollama_client()
    ollama_model = os.getenv("OLLAMA_CHAT_MODEL", "qwen2.5:3b")
    resp = ollama_client.chat.completions.create(
        model=ollama_model,
        messages=messages,
        temperature=0.4,
    )
    return {
        "resposta": resp.choices[0].message.content,
        "provedor": "ollama",
        "modelo": ollama_model,
    }