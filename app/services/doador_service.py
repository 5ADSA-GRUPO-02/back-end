from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.doador import Doador
from app.models.doacao import HistoricoDoacao
from app.models.campanha import Campanha
from app.schemas.doador import DoadorCreate, AptidaoResponse
from app.core.security import gerar_hash_senha, verificar_senha, criar_token_acesso

class DoadorService:
    """
    Serviço que gerencia operações de negócio para o Doador.
    """
    def __init__(self, db: Session):
        self.db = db

    def cadastrar_doador(self, dados: DoadorCreate) -> Doador:
        existente = self.db.query(Doador).filter(
            (Doador.cpf == dados.cpf) | (Doador.email == dados.email)
        ).first()
        if existente:
            raise ValueError("Já existe um doador cadastrado com este CPF ou e-mail.")

        # Criptografa a senha com bcrypt
        senha_hasheada = gerar_hash_senha(dados.senha)

        novo_doador = Doador(
            nome_completo=dados.nome_completo,
            nome_social=dados.nome_social,
            cpf=dados.cpf,
            email=dados.email,
            senha=senha_hasheada,
            telefone=dados.telefone,
            data_nascimento=dados.data_nascimento,
            tipo_sanguineo=dados.tipo_sanguineo or "N/A",
            genero_biologico=dados.genero_biologico,
            peso=dados.peso,
            altura=dados.altura,
            cep=dados.cep,
            logradouro=dados.logradouro,
            numero=dados.numero,
            complemento=dados.complemento,
            bairro=dados.bairro,
            cidade=dados.cidade,
            estado=dados.estado,
            receber_alertas_sangue=dados.receber_alertas_sangue if dados.receber_alertas_sangue is not None else True,
            receber_lembretes=dados.receber_lembretes if dados.receber_lembretes is not None else True,
            receber_campanhas=getattr(dados, "receber_campanhas", False) if getattr(dados, "receber_campanhas", None) is not None else False,
            receber_conquistas=getattr(dados, "receber_conquistas", True) if getattr(dados, "receber_conquistas", None) is not None else True,
            aceite_termos=dados.aceite_termos,
            aceite_privacidade=dados.aceite_privacidade
        )
        self.db.add(novo_doador)
        self.db.commit()
        self.db.refresh(novo_doador)
        return novo_doador

    criar_doador = cadastrar_doador

    def autenticar_doador(self, email: str, senha: str) -> dict:
        email_clean = email.strip()
        doador = self.db.query(Doador).filter(
            (Doador.email == email_clean) | (Doador.email == email_clean.lower())
        ).first()
        if not doador:
            raise ValueError("E-mail não cadastrado.")
            
        if not verificar_senha(senha, doador.senha):
            raise ValueError("Senha incorreta.")
            
        # Se a senha armazenada ainda era texto puro, migra para bcrypt automaticamente
        if not doador.senha.startswith(("$2a$", "$2b$", "$2y$")):
            doador.senha = gerar_hash_senha(senha)
            self.db.commit()
            self.db.refresh(doador)

        # Gera o token de acesso JWT
        token = criar_token_acesso({"sub": str(doador.id), "email": doador.email})

        return {
            "access_token": token,
            "token_type": "bearer",
            "doador": doador
        }

    def buscar_por_id(self, doador_id: int) -> Optional[Doador]:
        return self.db.query(Doador).filter(Doador.id == doador_id).first()

    def listar_todos(self) -> List[Doador]:
        return self.db.query(Doador).all()

    def verificar_aptidao(self, doador_id: int) -> AptidaoResponse:
        doador = self.buscar_por_id(doador_id)
        if not doador:
            raise ValueError(f"Doador com ID {doador_id} não encontrado.")

        apto, motivo = doador.esta_apto_a_doar()
        dias_restantes = doador.dias_para_proxima_doacao()

        return AptidaoResponse(
            doador_id=doador.id,
            nome_completo=doador.nome_completo,
            tipo_sanguineo=doador.tipo_sanguineo,
            apto=apto,
            mensagem=motivo,
            dias_para_proxima_doacao=dias_restantes
        )

    def obter_historico_doacoes(self, doador_id: int) -> List[HistoricoDoacao]:
        return self.db.query(HistoricoDoacao).filter(HistoricoDoacao.usuario_id == doador_id).order_by(HistoricoDoacao.data_doacao.desc()).all()

    def listar_campanhas_ativas(self) -> List[Campanha]:
        return self.db.query(Campanha).filter(
            Campanha.status.in_(["Ativa", "Em andamento", "Programada"])
        ).order_by(Campanha.data_inicio.asc()).all()
