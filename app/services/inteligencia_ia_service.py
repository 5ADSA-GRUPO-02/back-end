
import json

from openai import OpenAI
from app.core.config import settings


class InteligenciaIAService:

    def __init__(self):
        if not settings.AZURE_AI_BASE_URL:
            raise ValueError("AZURE_AI_BASE_URL não configurado.")

        if not settings.AZURE_AI_API_KEY:
            raise ValueError("Chave da API do Azure não configurada.")

        if not settings.AZURE_AI_MODEL:
            raise ValueError("Modelo do Azure não configurado.")

        self.client = OpenAI(
            base_url=settings.AZURE_AI_BASE_URL,
            api_key=settings.AZURE_AI_API_KEY,
            timeout=30.0
        )

    def gerar_insights(self, indicadores: dict):

        dados = json.dumps(
            indicadores,
            ensure_ascii=False,
            default=str
        )

        instrucoes = """
Você é o analista de inteligência de dados do HemoConnect.

Sua função é interpretar indicadores agregados de toda a rede
HemoConnect e produzir exatamente 3 insights para os doadores.

Os três assuntos obrigatórios são:

1. impacto_coletivo:
Explique o impacto coletivo das doações confirmadas e o volume
de sangue registrado na rede.

2. estoque:
Identifique os tipos sanguíneos com menor cobertura de estoque
em relação à capacidade recomendada.

3. tendencia:
Interprete a evolução mensal das doações nos últimos 12 meses.

REGRAS OBRIGATÓRIAS:

- Utilize exclusivamente os dados recebidos.
- Não invente números, percentuais ou acontecimentos.
- Não confunda bolsas cadastradas com bolsas liberadas para transfusão.
- Não afirme que um tipo sanguíneo é difícil de repor.
- Não faça recomendações médicas ou decisões de aptidão.
- Use linguagem simples, positiva, educativa e motivadora.
- Não crie estatísticas que não estejam nos dados.
- Se não houver dados suficientes, informe essa limitação.
- Não repita o mesmo assunto nos três insights.
- Não inclua informações pessoais de doadores.

Retorne exclusivamente um JSON válido, sem Markdown,
sem introdução e sem texto fora do JSON.

Formato obrigatório:

{
  "insights": [
    {
      "categoria": "impacto_coletivo",
      "titulo": "Título curto",
      "descricao": "Explicação do indicador."
    },
    {
      "categoria": "estoque",
      "titulo": "Título curto",
      "descricao": "Explicação do indicador."
    },
    {
      "categoria": "tendencia",
      "titulo": "Título curto",
      "descricao": "Explicação do indicador."
    }
  ]
}
"""

        resposta = self.client.responses.create(
            model=settings.AZURE_AI_MODEL,
            instructions=instrucoes,
            input=f"Indicadores consolidados da rede HemoConnect:\n{dados}"
        )

        conteudo = resposta.output_text.strip()

        resultado = json.loads(conteudo)

        insights = resultado.get("insights")

        if not isinstance(insights, list) or len(insights) != 3:
            raise ValueError(
                "O Azure AI não retornou exatamente três insights."
            )

        categorias_esperadas = {
            "impacto_coletivo",
            "estoque",
            "tendencia"
        }

        categorias_recebidas = {
            item.get("categoria") for item in insights
            if isinstance(item, dict)
        }

        if categorias_recebidas != categorias_esperadas:
            raise ValueError(
                "As categorias retornadas pela IA são inválidas."
            )

        for item in insights:
            if not item.get("titulo") or not item.get("descricao"):
                raise ValueError(
                    "Um dos insights retornados está incompleto."
                )

        resumo = indicadores["resumo"]
        graficos = indicadores["graficos"]

        menor_cobertura = [
            item for item in graficos["estoque_por_tipo"]
            if item["cobertura_percentual"] is not None
        ]

        menor_cobertura.sort(
            key=lambda item: item["cobertura_percentual"]
        )

        estoque_referencia = (
            f'{menor_cobertura[0]["tipo_sanguineo"]}: '
            f'{menor_cobertura[0]["cobertura_percentual"]}% de cobertura'
            if menor_cobertura
            else "Sem capacidade recomendada definida"
        )

        total_doacoes = resumo["total_doacoes"]
        volume_litros = resumo["volume_total_litros"]

        referencias = {
            "impacto_coletivo": {
                "indicador": (
                    f"{total_doacoes} doações confirmadas; "
                    f"{volume_litros} litros registrados"
                ),
                "periodo": "Acumulado do histórico"
            },
            "estoque": {
                "indicador": estoque_referencia,
                "periodo": "Estoque cadastrado atualmente"
            },
            "tendencia": {
                "indicador": "Evolução mensal das doações",
                "periodo": "Últimos 12 meses"
            }
        }

        insights_final = []

        for item in insights:
            referencia = referencias[item["categoria"]]

            insights_final.append({
                "titulo": item["titulo"],
                "descricao": item["descricao"],
                "indicador": referencia["indicador"],
                "periodo": referencia["periodo"]
            })

        return insights_final
