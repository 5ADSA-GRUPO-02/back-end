from datetime import date
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.doacao import HistoricoDoacao
from app.models.estoque import EstoqueSangue
from app.models.hemocentro import Hemocentro
from app.models.doador import Doador


class InteligenciaService:

    def __init__(self, db: Session):
        self.db = db

    @staticmethod
    def _inicio_mes(data: date) -> date:
        return data.replace(day=1)

    @staticmethod
    def _somar_meses(data: date, quantidade: int) -> date:
        indice = data.year * 12 + data.month - 1 + quantidade
        ano = indice // 12
        mes = indice % 12 + 1
        return date(ano, mes, 1)

    def obter_resumo(self):
        resultado = (
            self.db.query(
                func.count(HistoricoDoacao.id),
                func.coalesce(
                    func.sum(HistoricoDoacao.quantidade_ml), 0
                )
            )
            .filter(
                func.lower(func.trim(HistoricoDoacao.status))
                == "confirmada"
            )
            .one()
        )

        total_doacoes = int(resultado[0] or 0)
        volume_total_ml = int(resultado[1] or 0)

        total_hemocentros = self.db.query(
            func.count(Hemocentro.id)
        ).scalar() or 0

        return {
            "total_doacoes": total_doacoes,
            "volume_total_ml": volume_total_ml,
            "volume_total_litros": round(volume_total_ml / 1000, 2),
            "total_hemocentros": int(total_hemocentros)
        }

    def obter_evolucao_mensal(self):
        hoje = date.today()
        primeiro_mes = self._somar_meses(
            self._inicio_mes(hoje), -11
        )
        proximo_mes = self._somar_meses(
            self._inicio_mes(hoje), 1
        )

        mes_agrupado = func.date_trunc(
            "month", HistoricoDoacao.data_doacao
        )

        resultados = (
            self.db.query(
                mes_agrupado.label("mes"),
                func.count(HistoricoDoacao.id).label("total")
            )
            .filter(
                func.lower(func.trim(HistoricoDoacao.status))
                == "confirmada",
                HistoricoDoacao.data_doacao >= primeiro_mes,
                HistoricoDoacao.data_doacao < proximo_mes
            )
            .group_by(mes_agrupado)
            .order_by(mes_agrupado)
            .all()
        )

        valores_por_mes = {
            resultado.mes.date(): int(resultado.total)
            for resultado in resultados
        }

        evolucao = []
        for i in range(12):
            mes = self._somar_meses(primeiro_mes, i)
            evolucao.append({
                "mes": mes.strftime("%m/%Y"),
                "total_doacoes": valores_por_mes.get(mes, 0)
            })

        return evolucao

    def obter_doacoes_por_tipo(self):
        resultados = (
            self.db.query(
                Doador.tipo_sanguineo,
                func.count(HistoricoDoacao.id).label("total"),
                func.coalesce(
                    func.sum(HistoricoDoacao.quantidade_ml), 0
                ).label("volume_ml")
            )
            .join(
                Doador,
                Doador.id == HistoricoDoacao.usuario_id
            )
            .filter(
                func.lower(func.trim(HistoricoDoacao.status))
                == "confirmada"
            )
            .group_by(Doador.tipo_sanguineo)
            .all()
        )

        dados = []

        for resultado in resultados:
            tipo = (resultado.tipo_sanguineo or "").strip()

            if not tipo or tipo.upper() == "N/A":
                tipo = "Não informado"

            dados.append({
                "tipo_sanguineo": tipo,
                "total_doacoes": int(resultado.total),
                "volume_ml": int(resultado.volume_ml or 0)
            })

        return dados

    def obter_estoque_por_tipo(self):
        resultados = (
            self.db.query(
                EstoqueSangue.tipo_sanguineo,
                func.coalesce(
                    func.sum(EstoqueSangue.quantidade_bolsas), 0
                ).label("total_bolsas"),
                func.coalesce(
                    func.sum(EstoqueSangue.capacidade_recomendada), 0
                ).label("capacidade_total")
            )
            .group_by(EstoqueSangue.tipo_sanguineo)
            .order_by(EstoqueSangue.tipo_sanguineo)
            .all()
        )

        dados = []

        for resultado in resultados:
            bolsas = int(resultado.total_bolsas or 0)
            capacidade = int(resultado.capacidade_total or 0)

            cobertura = (
                round((bolsas / capacidade) * 100, 2)
                if capacidade > 0
                else None
            )

            dados.append({
                "tipo_sanguineo": resultado.tipo_sanguineo,
                "total_bolsas": bolsas,
                "capacidade_recomendada": capacidade,
                "cobertura_percentual": cobertura
            })

        return dados

    def obter_indicadores(self):
        return {
            "resumo": self.obter_resumo(),
            "graficos": {
                "evolucao_mensal": self.obter_evolucao_mensal(),
                "doacoes_por_tipo": self.obter_doacoes_por_tipo(),
                "estoque_por_tipo": self.obter_estoque_por_tipo()
            }
        }
