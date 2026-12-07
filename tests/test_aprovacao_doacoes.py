from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
import os
import sys
import tempfile
import unittest

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Garante que 'app' seja importável a partir de back-end/
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.core.database import get_db
from app.core.security import criar_token_acesso, gerar_hash_senha
from app.models.base import BaseEntity
from app.models.conquista import Conquista
from app.models.doacao import HistoricoDoacao
from app.models.doador import Doador
from app.models.estoque import EstoqueSangue
from app.models.hemocentro import GestorHemocentro, Hemocentro
from app.models.usuario_conquista import UsuarioConquista
from app.routers.v1.doador import rotas_doador
from app.routers.v1.hemocentro import rotas_hemocentro


class TestFluxoAprovacaoDoacoes(unittest.TestCase):
    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.engine = create_engine(
            f"sqlite:///{self.db_path}",
            connect_args={"check_same_thread": False},
        )
        BaseEntity.metadata.create_all(bind=self.engine)
        self.SessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=self.engine
        )

        self.app = FastAPI()
        self.app.include_router(rotas_doador.router, prefix="/api/v1/doador")
        self.app.include_router(rotas_hemocentro.router, prefix="/api/v1/hemocentro")

        def override_get_db():
            db = self.SessionLocal()
            try:
                yield db
            finally:
                db.close()

        self.app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(self.app)

        self._seed_dados()

    def tearDown(self):
        self.engine.dispose()
        os.close(self.db_fd)
        if os.path.exists(self.db_path):
            os.remove(self.db_path)

    def _seed_dados(self):
        db = self.SessionLocal()
        try:
            self.hemo1 = Hemocentro(
                nome="Hemocentro Central",
                cnpj="11.111.111/0001-11",
                email_institucional="hemo1@teste.com",
                responsavel="Resp 1",
                registro_institucional="REG-1",
            )
            self.hemo2 = Hemocentro(
                nome="Hemocentro Sul",
                cnpj="22.222.222/0001-22",
                email_institucional="hemo2@teste.com",
                responsavel="Resp 2",
                registro_institucional="REG-2",
            )
            db.add_all([self.hemo1, self.hemo2])
            db.flush()

            self.gestor1 = GestorHemocentro(
                hemocentro_id=self.hemo1.id,
                nome_completo="Gestor 1",
                email="gestor1@teste.com",
                senha=gerar_hash_senha("123456"),
                cargo="Administrador",
            )
            self.gestor2 = GestorHemocentro(
                hemocentro_id=self.hemo2.id,
                nome_completo="Gestor 2",
                email="gestor2@teste.com",
                senha=gerar_hash_senha("123456"),
                cargo="Administrador",
            )
            db.add_all([self.gestor1, self.gestor2])

            self.doador = Doador(
                nome_completo="Maria Doadora",
                data_nascimento=date(1995, 5, 10),
                cpf="123.456.789-00",
                telefone="11999999999",
                email="maria@teste.com",
                senha=gerar_hash_senha("123456"),
                tipo_sanguineo="O+",
                peso=65.0,
                genero_biologico="Feminino",
                ultima_doacao=None,
            )
            db.add(self.doador)
            db.flush()

            self.estoque1 = EstoqueSangue(
                hemocentro_id=self.hemo1.id,
                tipo_sanguineo="O+",
                quantidade_bolsas=10,
                capacidade_recomendada=100,
                status_estoque="Crítico",
            )
            db.add(self.estoque1)

            self.conquista1 = Conquista(
                titulo="Primeira Doação",
                descricao="Realizou 1 doação confirmada",
                criterio_tipo="total_doacoes",
                criterio_valor=1,
            )
            self.conquista2 = Conquista(
                titulo="Doador Fiel",
                descricao="Realizou 2 doações confirmadas",
                criterio_tipo="total_doacoes",
                criterio_valor=2,
            )
            db.add_all([self.conquista1, self.conquista2])
            db.commit()

            self.hemo1_id = self.hemo1.id
            self.hemo2_id = self.hemo2.id
            self.doador_id = self.doador.id
            self.estoque1_id = self.estoque1.id
            self.conquista1_id = self.conquista1.id

            self.token_doador = criar_token_acesso(
                {"sub": str(self.doador_id), "email": self.doador.email}
            )
            self.token_gestor1 = criar_token_acesso(
                {
                    "sub": str(self.gestor1.id),
                    "email": self.gestor1.email,
                    "tipo": "gestor",
                    "hemocentro_id": self.hemo1_id,
                }
            )
            self.token_gestor2 = criar_token_acesso(
                {
                    "sub": str(self.gestor2.id),
                    "email": self.gestor2.email,
                    "tipo": "gestor",
                    "hemocentro_id": self.hemo2_id,
                }
            )
        finally:
            db.close()

    def _headers(self, token):
        return {"Authorization": f"Bearer {token}"}

    def test_01_a_09_fluxo_completo_registro_listagem_aprovacao_e_rejeicao(self):
        data_recente = date.today() - timedelta(days=5)
        data_antiga = date.today() - timedelta(days=120)

        # 1. Doador registra doação Pendente
        resp_reg = self.client.post(
            "/api/v1/doador/doacoes/registrar",
            json={
                "hemocentro_id": self.hemo1.id,
                "data_doacao": data_recente.isoformat(),
                "quantidade_ml": 450,
            },
            headers=self._headers(self.token_doador),
        )
        self.assertEqual(resp_reg.status_code, 201)
        doacao1 = resp_reg.json()
        self.assertEqual(doacao1["status"], "Pendente")

        # Registra também uma doação em outro hemocentro para testar isolamento
        resp_reg_h2 = self.client.post(
            "/api/v1/doador/doacoes/registrar",
            json={
                "hemocentro_id": self.hemo2.id,
                "data_doacao": (date.today() - timedelta(days=30)).isoformat(),
                "quantidade_ml": 450,
            },
            headers=self._headers(self.token_doador),
        )
        self.assertEqual(resp_reg_h2.status_code, 201)
        doacao_h2 = resp_reg_h2.json()

        # 2. Gestor 1 lista pendências somente do próprio hemocentro
        resp_list = self.client.get(
            "/api/v1/hemocentro/doacoes",
            headers=self._headers(self.token_gestor1),
        )
        self.assertEqual(resp_list.status_code, 200)
        lista = resp_list.json()
        self.assertEqual(len(lista), 1)
        self.assertEqual(lista[0]["id"], doacao1["id"])
        self.assertEqual(lista[0]["nome_doador"], "Maria Doadora")
        self.assertEqual(lista[0]["tipo_sanguineo"], "O+")

        # Doador não pode acessar endpoint do gestor
        resp_forbidden = self.client.get(
            "/api/v1/hemocentro/doacoes",
            headers=self._headers(self.token_doador),
        )
        self.assertEqual(resp_forbidden.status_code, 403)

        # 7. Gestor 2 não consegue aprovar doação do Hemocentro 1
        resp_outro = self.client.patch(
            f"/api/v1/hemocentro/doacoes/{doacao1['id']}/aprovar",
            headers=self._headers(self.token_gestor2),
        )
        self.assertEqual(resp_outro.status_code, 403)

        # 3, 4, 5. Gestor 1 aprova a doação pendente
        resp_aprov = self.client.patch(
            f"/api/v1/hemocentro/doacoes/{doacao1['id']}/aprovar",
            headers=self._headers(self.token_gestor1),
        )
        self.assertEqual(resp_aprov.status_code, 200)
        self.assertEqual(resp_aprov.json()["status"], "Confirmada")

        db = self.SessionLocal()
        try:
            doador_db = db.query(Doador).filter(Doador.id == self.doador_id).first()
            self.assertEqual(doador_db.ultima_doacao, data_recente)

            estoque_db = db.query(EstoqueSangue).filter(EstoqueSangue.id == self.estoque1_id).first()
            self.assertEqual(estoque_db.quantidade_bolsas, 10)  # Não altera estoque nesta etapa

            conquistas_db = db.query(UsuarioConquista).filter(UsuarioConquista.usuario_id == self.doador_id).all()
            self.assertEqual(len(conquistas_db), 1)
            self.assertEqual(conquistas_db[0].conquista_id, self.conquista1_id)

            total_registros = db.query(HistoricoDoacao).filter(HistoricoDoacao.hemocentro_id == self.hemo1_id).count()
            self.assertEqual(total_registros, 1)  # Não criou segundo registro
        finally:
            db.close()

        # 8. Doação já Confirmada não pode ser aprovada novamente
        resp_reaprov = self.client.patch(
            f"/api/v1/hemocentro/doacoes/{doacao1['id']}/aprovar",
            headers=self._headers(self.token_gestor1),
        )
        self.assertEqual(resp_reaprov.status_code, 409)

        # 6. Doação antiga aprovada não sobrescreve ultima_doacao mais recente
        resp_antiga = self.client.post(
            "/api/v1/doador/doacoes/registrar",
            json={
                "hemocentro_id": self.hemo1.id,
                "data_doacao": data_antiga.isoformat(),
                "quantidade_ml": 450,
            },
            headers=self._headers(self.token_doador),
        )
        self.assertEqual(resp_antiga.status_code, 201)
        doacao_antiga_id = resp_antiga.json()["id"]

        resp_aprov_antiga = self.client.patch(
            f"/api/v1/hemocentro/doacoes/{doacao_antiga_id}/aprovar",
            headers=self._headers(self.token_gestor1),
        )
        self.assertEqual(resp_aprov_antiga.status_code, 200)

        db = self.SessionLocal()
        try:
            doador_db = db.query(Doador).filter(Doador.id == self.doador_id).first()
            self.assertEqual(doador_db.ultima_doacao, data_recente)
            conquistas_db = db.query(UsuarioConquista).filter(UsuarioConquista.usuario_id == self.doador_id).all()
            self.assertEqual(len(conquistas_db), 2)
        finally:
            db.close()

        # 9. Doação Rejeitada não libera conquistas, não atualiza ultima_doacao nem estoque
        resp_rej = self.client.patch(
            f"/api/v1/hemocentro/doacoes/{doacao_h2['id']}/rejeitar",
            json={"motivo": "Comprovante ilegível"},
            headers=self._headers(self.token_gestor2),
        )
        self.assertEqual(resp_rej.status_code, 200)
        self.assertEqual(resp_rej.json()["status"], "Rejeitada")
        self.assertEqual(resp_rej.json()["motivo_rejeicao"], "Comprovante ilegível")

    def test_10_requisicoes_simultaneas_nao_processam_duas_vezes(self):
        data_doacao = (date.today() - timedelta(days=2)).isoformat()
        resp_reg = self.client.post(
            "/api/v1/doador/doacoes/registrar",
            json={
                "hemocentro_id": self.hemo1.id,
                "data_doacao": data_doacao,
                "quantidade_ml": 450,
            },
            headers=self._headers(self.token_doador),
        )
        self.assertEqual(resp_reg.status_code, 201)
        doacao_id = resp_reg.json()["id"]

        def aprovar():
            return self.client.patch(
                f"/api/v1/hemocentro/doacoes/{doacao_id}/aprovar",
                headers=self._headers(self.token_gestor1),
            )

        with ThreadPoolExecutor(max_workers=2) as pool:
            f1 = pool.submit(aprovar)
            f2 = pool.submit(aprovar)
            codes = sorted([f1.result().status_code, f2.result().status_code])

        self.assertEqual(codes, [200, 409])
