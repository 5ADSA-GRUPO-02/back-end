
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.conquista import Conquista
from app.models.usuario_conquista import UsuarioConquista
from app.models.doacao import HistoricoDoacao



class ConquistaService:

    def __init__(self, db: Session):
        self.db = db

    def contar_doacoes_confirmadas(self, usuario_id: int) -> int:
        """
        Conta somente as doações confirmadas do usuário.
        """

        total = (
            self.db.query(func.count(HistoricoDoacao.id))
            .filter(
                HistoricoDoacao.usuario_id == usuario_id,
                func.lower(HistoricoDoacao.status) == "confirmada"
            )
            .scalar()
        )

        return total or 0

    def verificar_e_desbloquear(self, usuario_id: int):
        """
        Verifica os critérios e registra novas conquistas.
        """

        total_doacoes = self.contar_doacoes_confirmadas(usuario_id)

        conquistas = (
            self.db.query(Conquista)
            .all()
        )

        novas_conquistas = []

        for conquista in conquistas:

            # Por enquanto, trabalhamos com o critério de quantidade de doações.
            if conquista.criterio_tipo != "total_doacoes":
                continue

            if conquista.criterio_valor is None:
                continue

            # Verifica se o usuário já possui essa conquista.
            existente = (
                self.db.query(UsuarioConquista)
                .filter(
                    UsuarioConquista.usuario_id == usuario_id,
                    UsuarioConquista.conquista_id == conquista.id
                )
                .first()
            )

            # Já desbloqueada: não registra novamente.
            if existente:
                continue

            # Verifica se atingiu o critério.
            if total_doacoes >= conquista.criterio_valor:

                registro = UsuarioConquista(
                    usuario_id=usuario_id,
                    conquista_id=conquista.id
                )

                self.db.add(registro)
                novas_conquistas.append(conquista.titulo)

        # Envia os novos registros ao banco, sem finalizar a transação.
        self.db.flush()

        return novas_conquistas

    def listar_conquistas_usuario(self, usuario_id: int):
        """
        Retorna todas as conquistas disponíveis,
        indicando quais foram desbloqueadas.
        """

        # Atualiza as conquistas antes de montar a resposta.
        self.verificar_e_desbloquear(usuario_id)

        conquistas = (
            self.db.query(Conquista)
            .order_by(Conquista.id.asc())
            .all()
        )

        registros = (
            self.db.query(UsuarioConquista)
            .filter(
                UsuarioConquista.usuario_id == usuario_id
            )
            .all()
        )

        # Cria um dicionário para facilitar a consulta.
        conquistas_usuario = {
            registro.conquista_id: registro.data_conquista
            for registro in registros
        }

        resultado = []

        for conquista in conquistas:

            data_conquista = conquistas_usuario.get(conquista.id)

            resultado.append({
                "id": conquista.id,
                "titulo": conquista.titulo,
                "descricao": conquista.descricao,
                "icone_url": conquista.icone_url,
                "criterio_tipo": conquista.criterio_tipo,
                "criterio_valor": conquista.criterio_valor,
                "desbloqueada": data_conquista is not None,
                "data_conquista": data_conquista
            })

        return resultado
