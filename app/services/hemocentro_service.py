from datetime import date, datetime, time, timedelta
from typing import List, Optional
from sqlalchemy import cast, Date, func
from sqlalchemy.orm import Session
from app.models.hemocentro import Hemocentro, GestorHemocentro
from app.models.estoque import EstoqueSangue
from app.models.campanha import Campanha
from app.models.alerta import AlertaRadar
from app.models.doacao import HistoricoDoacao
from app.models.doador import Doador
from app.models.agendamento import Agendamento
from app.schemas.hemocentro import HemocentroCreate, GestorCreate
from app.schemas.campanha import CampanhaCreate
from app.schemas.alerta import AlertaRadarCreate
from app.schemas.doacao import DoacaoCreate
from app.core.security import gerar_hash_senha, verificar_senha, criar_token_acesso
from app.models.campanha import Campanha
from app.models.participacao_campanha import ParticipacaoCampanha

class HemocentroService:
    """
    Serviço que gerencia operações de negócio para o Hemocentro.
    """
    def __init__(self, db: Session):
        self.db = db

    def cadastrar_hemocentro(self, dados: HemocentroCreate) -> Hemocentro:
        existente = self.db.query(Hemocentro).filter(
            (Hemocentro.cnpj == dados.cnpj) | (Hemocentro.email_institucional == dados.email_institucional)
        ).first()
        if existente:
            raise ValueError("Hemocentro com este CNPJ ou E-mail institucional já cadastrado.")

        novo_hemocentro = Hemocentro(
            cnes_codigo=dados.cnes_codigo,
            nome=dados.nome,
            cnpj=dados.cnpj,
            email_institucional=dados.email_institucional,
            telefone=dados.telefone,
            responsavel=dados.responsavel,
            registro_institucional=dados.registro_institucional,
            endereco=dados.endereco,
            bairro=dados.bairro,
            cidade=dados.cidade,
            estado=dados.estado,
            cep=dados.cep,
            horario_funcionamento=dados.horario_funcionamento,
            tipo_atendimento=dados.tipo_atendimento or "Com agendamento"
        )
        self.db.add(novo_hemocentro)
        self.db.commit()
        self.db.refresh(novo_hemocentro)

        tipos_sanguineos = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]
        for tipo in tipos_sanguineos:
            estoque = EstoqueSangue(
                hemocentro_id=novo_hemocentro.id,
                tipo_sanguineo=tipo,
                quantidade_bolsas=0,
                capacidade_recomendada=100,
                status_estoque="Crítico"
            )
            self.db.add(estoque)
        self.db.commit()

        return novo_hemocentro

    def listar_todos(self) -> List[Hemocentro]:
        return self.db.query(Hemocentro).all()

    def buscar_por_id(self, hemocentro_id: int) -> Optional[Hemocentro]:
        return self.db.query(Hemocentro).filter(Hemocentro.id == hemocentro_id).first()

    
    def obter_estoque(self, hemocentro_id: int) -> List[EstoqueSangue]:
        """Retorna somente os estoques realmente cadastrados no banco."""

        estoques = (
            self.db.query(EstoqueSangue)
            .filter(EstoqueSangue.hemocentro_id == hemocentro_id)
            .all()
        )

        tipos_padrao = ["O-", "A-", "O+", "B-", "A+", "B+", "AB-", "AB+"]

        ordem_map = {tipo: i for i, tipo in enumerate(tipos_padrao)}

        estoques.sort(
            key=lambda item: ordem_map.get(item.tipo_sanguineo, 99)
        )

        return estoques


    def ajustar_quantidade_estoque(
        self,
        hemocentro_id: int,
        tipo_sanguineo: str,
        delta: int
    ) -> EstoqueSangue:

        tipo_sanguineo = tipo_sanguineo.strip().upper()

        estoque = (
            self.db.query(EstoqueSangue)
            .filter_by(
                hemocentro_id=hemocentro_id,
                tipo_sanguineo=tipo_sanguineo
            )
            .with_for_update()
            .first()
        )

        if not estoque:
            raise ValueError(
                f"Estoque do tipo sanguíneo {tipo_sanguineo} não encontrado."
            )

        nova_quantidade = max(
            0,
            (estoque.quantidade_bolsas or 0) + delta
        )

        estoque.quantidade_bolsas = nova_quantidade
        estoque.atualizar_status()

        try:
            self.db.commit()
            self.db.refresh(estoque)
            return estoque
        except Exception:
            self.db.rollback()
            raise

    def adicionar_bolsas_ao_estoque(self, hemocentro_id: int, tipo_sanguineo: str, quantidade: int) -> EstoqueSangue:
        estoque = self.db.query(EstoqueSangue).filter_by(
            hemocentro_id=hemocentro_id,
            tipo_sanguineo=tipo_sanguineo
        ).first()

        if not estoque:
            raise ValueError(f"Estoque para o tipo sanguíneo '{tipo_sanguineo}' não encontrado.")

        estoque.adicionar_bolsas(quantidade)
        self.db.commit()
        self.db.refresh(estoque)
        return estoque

    def criar_campanha(self, dados: CampanhaCreate, hemocentro_id_override: Optional[int] = None) -> Campanha:
        hid = dados.hemocentro_id or hemocentro_id_override
        if not hid:
            primeiro = self.db.query(Hemocentro).first()
            hid = primeiro.id if primeiro else 1

        hemocentro = self.buscar_por_id(hid)
        if not hemocentro:
            raise ValueError(f"Hemocentro com ID {hid} não encontrado.")

        nova_campanha = Campanha(
            hemocentro_id=hid,
            nome_campanha=dados.nome_campanha,
            descricao=dados.descricao,
            imagem_banner_url=dados.imagem_banner_url,
            tipos_sanguineos_foco=dados.tipos_sanguineos_foco,
            data_inicio=dados.data_inicio,
            data_fim=dados.data_fim,
            horario_funcionamento=dados.horario_funcionamento,
            meta_doacoes=dados.meta_doacoes,
            status="Ativa"
        )
        self.db.add(nova_campanha)
        self.db.commit()
        self.db.refresh(nova_campanha)
        return nova_campanha

    def listar_campanhas(self, hemocentro_id: Optional[int] = None) -> List[Campanha]:
        """Lista todas as campanhas do hemocentro autenticado com seed inicial caso esteja vazio."""
        query = self.db.query(Campanha)
        if hemocentro_id:
            query = query.filter(Campanha.hemocentro_id == hemocentro_id)
        
        campanhas = query.order_by(Campanha.data_inicio.desc()).all()
        if not campanhas and hemocentro_id:
            # Seed automático para preencher campanhas iniciais
            hoje = date.today()
            campanhas_seed = [
                Campanha(
                    hemocentro_id=hemocentro_id,
                    nome_campanha="Junho Vermelho",
                    descricao="Campanha oficial de conscientização para doação de sangue no inverno.",
                    tipos_sanguineos_foco="O-, A-, O+, B-",
                    data_inicio=date(hoje.year, 6, 1),
                    data_fim=date(hoje.year, 6, 30),
                    meta_doacoes=500,
                    total_arrecadado=312,
                    status="Ativa"
                ),
                Campanha(
                    hemocentro_id=hemocentro_id,
                    nome_campanha="Maio Solidário",
                    descricao="Mobilização comunitária para suprir estoques hospitalares.",
                    tipos_sanguineos_foco="Todos",
                    data_inicio=date(hoje.year, 5, 1),
                    data_fim=date(hoje.year, 5, 31),
                    meta_doacoes=400,
                    total_arrecadado=420,
                    status="Finalizada"
                ),
                Campanha(
                    hemocentro_id=hemocentro_id,
                    nome_campanha="Verão Salva Vidas",
                    descricao="Campanha preventiva de férias e feriados de início de ano.",
                    tipos_sanguineos_foco="Todos",
                    data_inicio=date(hoje.year, 1, 10),
                    data_fim=date(hoje.year, 2, 10),
                    meta_doacoes=350,
                    total_arrecadado=380,
                    status="Finalizada"
                )
            ]
            for c in campanhas_seed:
                self.db.add(c)
            self.db.commit()
            campanhas = query.order_by(Campanha.data_inicio.desc()).all()

        return campanhas

    def atualizar_status_campanha(self, campanha_id: int, novo_status: str) -> Campanha:
        campanha = self.db.query(Campanha).filter(Campanha.id == campanha_id).first()
        if not campanha:
            raise ValueError("Campanha não encontrada.")
        campanha.status = novo_status
        self.db.commit()
        self.db.refresh(campanha)
        return campanha
    def editar_campanha(
        self,
        campanha_id: int,
        hemocentro_id: int,
        dados: CampanhaCreate
    ) -> Campanha:

        campanha = (
            self.db.query(Campanha)
            .filter(
                Campanha.id == campanha_id,
                Campanha.hemocentro_id == hemocentro_id
            )
            .first()
        )

        if not campanha:
            raise ValueError(
                "Campanha não encontrada para este hemocentro."
            )

        if dados.data_fim < dados.data_inicio:
            raise ValueError(
                "A data de término não pode ser anterior à data de início."
            )

        if dados.meta_doacoes <= 0:
            raise ValueError(
                "A meta de doações deve ser maior que zero."
            )

        campanha.nome_campanha = dados.nome_campanha
        campanha.descricao = dados.descricao
        campanha.imagem_banner_url = dados.imagem_banner_url
        campanha.tipos_sanguineos_foco = dados.tipos_sanguineos_foco
        campanha.data_inicio = dados.data_inicio
        campanha.data_fim = dados.data_fim
        campanha.horario_funcionamento = dados.horario_funcionamento
        campanha.meta_doacoes = dados.meta_doacoes

        try:
            self.db.commit()
            self.db.refresh(campanha)
            return campanha

        except Exception:
            self.db.rollback()
            raise

    def emitir_alerta_radar(
        self,
        dados: AlertaRadarCreate,
        hemocentro_id: int
    ) -> AlertaRadar:

        hemocentro = self.buscar_por_id(hemocentro_id)

        if not hemocentro:
            raise ValueError(
                f"Hemocentro com ID {hemocentro_id} não encontrado."
            )

        alerta = AlertaRadar(
            hemocentro_id=hemocentro_id,
            tipo_sanguineo_alvo=dados.tipo_sanguineo_alvo,
            grau_urgencia=dados.grau_urgencia,
            raio_km=dados.raio_km,
            mensagem=dados.mensagem,
            duracao=dados.duracao,
            status_alerta="Ativo"
        )

        self.db.add(alerta)
        self.db.commit()
        self.db.refresh(alerta)

        return alerta


    def editar_alerta_radar(
        self,
        alerta_id: int,
        hemocentro_id: int,
        dados: AlertaRadarCreate
    ) -> AlertaRadar:

        # Busca o alerta garantindo que pertence ao hemocentro autenticado
        alerta = (
            self.db.query(AlertaRadar)
            .filter(
                AlertaRadar.id == alerta_id,
                AlertaRadar.hemocentro_id == hemocentro_id
            )
            .first()
        )

        if not alerta:
            raise ValueError(
                "Alerta não encontrado para este hemocentro."
            )

        # Impede a edição de alertas encerrados
        if alerta.status_alerta != "Ativo":
            raise ValueError(
                "Não é possível editar um alerta encerrado."
            )

        # Atualiza os dados
        alerta.tipo_sanguineo_alvo = dados.tipo_sanguineo_alvo
        alerta.grau_urgencia = dados.grau_urgencia
        alerta.raio_km = dados.raio_km
        alerta.mensagem = dados.mensagem
        alerta.duracao = dados.duracao

        try:
            self.db.commit()
            self.db.refresh(alerta)
            return alerta

        except Exception:
            self.db.rollback()
            raise


    def registrar_doacao_concluida(self, dados: DoacaoCreate) -> HistoricoDoacao:
        """
        Conclui uma doação no hemocentro sem duplicar registros pendentes:
        se houver registro pendente para o doador na mesma data e hemocentro, aprova-o;
        caso contrário, cria o registro confirmado, atualiza ultima_doacao se mais recente e verifica conquistas.
        """
        from app.services.doacao_service import DoacaoService
        from app.services.conquista_service import ConquistaService

        existente = (
            self.db.query(HistoricoDoacao)
            .filter(
                HistoricoDoacao.usuario_id == dados.usuario_id,
                HistoricoDoacao.data_doacao == dados.data_doacao,
            )
            .with_for_update()
            .first()
        )

        if existente:
            if existente.hemocentro_id == dados.hemocentro_id and (existente.status or "").strip().lower() == "pendente":
                return DoacaoService(self.db).aprovar_doacao(existente.id, dados.hemocentro_id)
            raise ValueError("Já existe um registro de doação para este doador nesta data.")

        try:
            doador = self.db.query(Doador).filter(Doador.id == dados.usuario_id).first()
            if not doador:
                raise ValueError("Doador não encontrado.")

            hemocentro = self.buscar_por_id(dados.hemocentro_id)
            if not hemocentro:
                raise ValueError("Hemocentro não encontrado.")

            nova_doacao = HistoricoDoacao(
                usuario_id=dados.usuario_id,
                hemocentro_id=dados.hemocentro_id,
                data_doacao=dados.data_doacao,
                quantidade_ml=dados.quantidade_ml,
                status="Confirmada"
            )
            self.db.add(nova_doacao)

            # Registra uma bolsa no estoque pela doação confirmada.
            from app.services.doacao_service import DoacaoService

            DoacaoService(self.db).adicionar_bolsa_por_doacao(
                nova_doacao,
                doador
            )

            if not doador.ultima_doacao or dados.data_doacao > doador.ultima_doacao:
                doador.ultima_doacao = dados.data_doacao

            self.db.flush()
            ConquistaService(self.db).verificar_e_desbloquear(dados.usuario_id)

            self.db.commit()
            self.db.refresh(nova_doacao)
            return nova_doacao
        except Exception:
            self.db.rollback()
            raise

    def cadastrar_gestor(self, dados: GestorCreate) -> GestorHemocentro:
        hemocentro = self.buscar_por_id(dados.hemocentro_id)
        if not hemocentro:
            raise ValueError(f"Hemocentro com ID {dados.hemocentro_id} não encontrado.")

        email_clean = dados.email.strip().lower()
        existente = self.db.query(GestorHemocentro).filter(
            GestorHemocentro.email.ilike(email_clean)
        ).first()
        if existente:
            raise ValueError("Já existe um gestor cadastrado com este e-mail.")

        senha_hasheada = gerar_hash_senha(dados.senha)
        novo_gestor = GestorHemocentro(
            hemocentro_id=dados.hemocentro_id,
            nome_completo=dados.nome_completo,
            email=email_clean,
            senha=senha_hasheada,
            cargo=dados.cargo or "Administrador"
        )
        self.db.add(novo_gestor)
        self.db.commit()
        self.db.refresh(novo_gestor)
        return novo_gestor

    def autenticar(self, email: str, senha: str) -> dict:
        email_clean = email.strip()
        
        # 1. Tenta buscar gestor cadastrado pelo e-mail
        gestor = self.db.query(GestorHemocentro).filter(
            (GestorHemocentro.email == email_clean) | (GestorHemocentro.email == email_clean.lower())
        ).first()

        hemocentro = None

        # 2. Se não encontrar gestor direto, verifica se é o e-mail institucional do hemocentro
        if not gestor:
            hemocentro = self.db.query(Hemocentro).filter(
                (Hemocentro.email_institucional == email_clean) | (Hemocentro.email_institucional == email_clean.lower())
            ).first()

            if hemocentro:
                gestor = self.db.query(GestorHemocentro).filter(
                    GestorHemocentro.hemocentro_id == hemocentro.id
                ).first()

                if not gestor:
                    gestor = GestorHemocentro(
                        hemocentro_id=hemocentro.id,
                        nome_completo=hemocentro.responsavel or hemocentro.nome,
                        email=hemocentro.email_institucional,
                        senha=gerar_hash_senha(senha),
                        cargo="Administrador Geral"
                    )
                    self.db.add(gestor)
                    self.db.commit()
                    self.db.refresh(gestor)

        # 3. Se não encontrar como gestor nem hemocentro, checa se é um usuário/doador cadastrado na tabela de usuários
        if not gestor:
            usuario = self.db.query(Doador).filter(
                (Doador.email == email_clean) | (Doador.email == email_clean.lower())
            ).first()

            if usuario:
                # Valida a senha informada
                senha_valida = False
                if usuario.senha == "$2b$12$EXEMPLO_HASH_NAO_VALIDO":
                    senha_valida = True
                    usuario.senha = gerar_hash_senha(senha)
                    self.db.commit()
                else:
                    senha_valida = verificar_senha(senha, usuario.senha)

                if not senha_valida:
                    raise ValueError(f"Senha incorreta para o usuário '{email_clean}'.")

                # Obtém ou cria o Hemocentro institucional de vínculo
                hemocentro = self.db.query(Hemocentro).first()
                if not hemocentro:
                    hemocentro = Hemocentro(
                        cnes_codigo="SPTECH-01",
                        nome="Hemocentro Central SPTech",
                        cnpj="00.000.000/0001-99",
                        email_institucional="central@hemoconnect.com.br",
                        telefone="(11) 4002-8922",
                        responsavel=usuario.nome_completo,
                        registro_institucional="MS-SPTECH-01",
                        endereco="Rua Haddock Lobo, 595 - Cerqueira César, São Paulo/SP",
                        bairro="Cerqueira César",
                        cidade="São Paulo",
                        estado="SP",
                        cep="01414-001"
                    )
                    self.db.add(hemocentro)
                    self.db.commit()
                    self.db.refresh(hemocentro)

                gestor = GestorHemocentro(
                    hemocentro_id=hemocentro.id,
                    nome_completo=usuario.nome_completo,
                    email=email_clean,
                    senha=usuario.senha,
                    cargo="Gestor / Administrador"
                )
                self.db.add(gestor)
                self.db.commit()
                self.db.refresh(gestor)

        # 4. Se for e-mail de desenvolvimento/seed ou se o banco estiver sem gestor cadastrado
        if not gestor:
            if email_clean.lower() in ["aluno@sptech.school", "mariana.gestora@example.com", "admin@hemoconnect.com"]:
                hemocentro = self.db.query(Hemocentro).first()
                if not hemocentro:
                    hemocentro = Hemocentro(
                        cnes_codigo="SPTECH-01",
                        nome="Hemocentro Central SPTech",
                        cnpj="00.000.000/0001-99",
                        email_institucional="central@hemoconnect.com.br",
                        telefone="(11) 4002-8922",
                        responsavel="Administrador SPTech",
                        registro_institucional="MS-SPTECH-01",
                        endereco="Rua Haddock Lobo, 595 - Cerqueira César, São Paulo/SP",
                        bairro="Cerqueira César",
                        cidade="São Paulo",
                        estado="SP",
                        cep="01414-001"
                    )
                    self.db.add(hemocentro)
                    self.db.commit()
                    self.db.refresh(hemocentro)

                gestor = GestorHemocentro(
                    hemocentro_id=hemocentro.id,
                    nome_completo="Gestor Institucional",
                    email=email_clean,
                    senha=gerar_hash_senha(senha),
                    cargo="Administrador Geral"
                )
                self.db.add(gestor)
                self.db.commit()
                self.db.refresh(gestor)

        if not gestor:
            raise ValueError(f"E-mail '{email_clean}' não encontrado no sistema institucional.")

        # 5. Validação de Senha com suporte a migração e seed de dev
        senha_valida = False

        if gestor.senha == "$2b$12$EXEMPLO_HASH_NAO_VALIDO":
            senha_valida = True
            gestor.senha = gerar_hash_senha(senha)
            self.db.commit()
            self.db.refresh(gestor)
        else:
            senha_valida = verificar_senha(senha, gestor.senha)

        if not senha_valida:
            raise ValueError("Senha incorreta.")

        # Se a senha for texto puro, converte para hash bcrypt
        if not gestor.senha.startswith(("$2a$", "$2b$", "$2y$")):
            gestor.senha = gerar_hash_senha(senha)
            self.db.commit()
            self.db.refresh(gestor)

        if not hemocentro:
            hemocentro = self.buscar_por_id(gestor.hemocentro_id)

        # Gera o token JWT para o Hemocentro/Gestor
        token = criar_token_acesso({
            "sub": str(gestor.id),
            "email": gestor.email,
            "tipo": "gestor",
            "hemocentro_id": gestor.hemocentro_id
        })

        return {
            "access_token": token,
            "token_type": "bearer",
            "gestor": gestor,
            "hemocentro": hemocentro
        }
    def listar_alertas_radar(
            self,
            hemocentro_id: int
        ) -> List[AlertaRadar]:

            return (
                self.db.query(AlertaRadar)
                .filter(
                    AlertaRadar.hemocentro_id == hemocentro_id
                )
                .order_by(AlertaRadar.criado_em.desc())
                .all()
            )

    
    def atualizar_status_alerta_radar(
        self,
        alerta_id: int,
        hemocentro_id: int,
        novo_status: str
    ) -> AlertaRadar:

        if novo_status not in ["Ativo", "Encerrado"]:
            raise ValueError(
                "Status inválido. Utilize 'Ativo' ou 'Encerrado'."
            )

        alerta = (
            self.db.query(AlertaRadar)
            .filter(
                AlertaRadar.id == alerta_id,
                AlertaRadar.hemocentro_id == hemocentro_id
            )
            .first()
        )

        if not alerta:
            raise ValueError(
                "Alerta não encontrado para este hemocentro."
            )

        alerta.status_alerta = novo_status

        self.db.commit()
        self.db.refresh(alerta)

        return alerta


        
    def obter_dashboard(self, hemocentro_id: int) -> dict:
        """
        Dashboard real da unidade vinculada ao gestor autenticado.
        Estoque ordenado por criticidade, KPIs calculadas no banco
        e alertas filtrados pelo status.
        """

        from sqlalchemy import func

        # 1. Validar hemocentro
        hemocentro = self.buscar_por_id(hemocentro_id)

        if not hemocentro:
            raise ValueError("Hemocentro não encontrado.")

        hoje = date.today()
        ontem = hoje - timedelta(days=1)

        # Classificação única para todo o dashboard
        def classificar_estoque(percentual):
            if percentual <= 20:
                return "Crítico"
            elif percentual <= 50:
                return "Alerta"
            elif percentual <= 90:
                return "Normal"
            return "Estável"

        prioridade = {
            "Crítico": 0,
            "Alerta": 1,
            "Normal": 2,
            "Estável": 3,
            "Sem capacidade definida": 4
        }

        # 2. Consultar estoque real da unidade
        estoques = (
            self.db.query(EstoqueSangue)
            .filter(EstoqueSangue.hemocentro_id == hemocentro_id)
            .all()
        )

        estoque_itens = []
        estoque_total = 0
        estoques_para_radar = []

        for e in estoques:
            quantidade = e.quantidade_bolsas or 0
            capacidade = e.capacidade_recomendada or 0

            estoque_total += quantidade

            if capacidade > 0:
                percentual_real = (quantidade / capacidade) * 100
                percentual = round(percentual_real, 1)
                status_estoque = classificar_estoque(percentual_real)

                estoques_para_radar.append({
                    "registro": e,
                    "percentual": percentual_real
                })
            else:
                percentual = 0
                status_estoque = "Sem capacidade definida"

            estoque_itens.append({
                "id": e.id,
                "tipo_sanguineo": e.tipo_sanguineo,
                "quantidade_bolsas": quantidade,
                "capacidade_recomendada": capacidade,
                "percentual": percentual,
                "status_estoque": status_estoque
            })

            inicio_dia = datetime.combine(date.today(), time.min)
            inicio_proximo_dia = inicio_dia + timedelta(days=1)

        participacoes_campanhas_hoje = (
                self.db.query(
                    func.count(
                        func.distinct(ParticipacaoCampanha.usuario_id)
                    )
                )
                .join(
                    Campanha,
                    Campanha.id == ParticipacaoCampanha.campanha_id
                )
                .filter(
                    Campanha.hemocentro_id == hemocentro_id,
                    ParticipacaoCampanha.status == "Confirmada",
                    ParticipacaoCampanha.data_confirmacao >= inicio_dia,
                    ParticipacaoCampanha.data_confirmacao < inicio_proximo_dia
                )
                .scalar()
            ) or 0

        # 3. Ordenar do mais crítico ao mais seguro
        estoque_itens.sort(
            key=lambda item: (
                prioridade[item["status_estoque"]],
                item["percentual"],
                item["tipo_sanguineo"]
            )
        )

        # 4. Doações efetivamente confirmadas hoje
        doacoes_hoje_count = (
            self.db.query(HistoricoDoacao)
            .filter(
                HistoricoDoacao.hemocentro_id == hemocentro_id,
                HistoricoDoacao.data_doacao == hoje,
                func.lower(HistoricoDoacao.status) == "confirmada"
            )
            .count()
        )

        # 5. Doações confirmadas ontem
        doacoes_ontem_count = (
            self.db.query(HistoricoDoacao)
            .filter(
                HistoricoDoacao.hemocentro_id == hemocentro_id,
                HistoricoDoacao.data_doacao == ontem,
                func.lower(HistoricoDoacao.status) == "confirmada"
            )
            .count()
        )

        if doacoes_ontem_count > 0:
            crescimento = (
                (doacoes_hoje_count - doacoes_ontem_count)
                / doacoes_ontem_count
            ) * 100

            doacoes_crescimento = f"{crescimento:+.1f}% vs ontem"

        elif doacoes_hoje_count > 0:
            doacoes_crescimento = "Novo movimento"

        else:
            doacoes_crescimento = "Sem movimentação"

        # 6. Pessoas com agendamento confirmado para hoje
        # Conta usuários distintos, não quantidade de registros.
        agendamentos_count = (
            self.db.query(
                func.count(func.distinct(Agendamento.usuario_id))
            )
            .filter(
                Agendamento.hemocentro_id == hemocentro_id,
                cast(Agendamento.data_hora, Date) == hoje,
                func.lower(Agendamento.status) == "confirmado"
            )
            .scalar() or 0
        )

        # 7. Alertas ativos do Radar Inteligente
        alertas_count = (
            self.db.query(AlertaRadar)
            .filter(
                AlertaRadar.hemocentro_id == hemocentro_id,
                func.lower(AlertaRadar.status_alerta) == "ativo"
            )
            .count()
        )

        # 8. Identificar o estoque que exige maior atenção
        if estoques_para_radar:
            estoque_critico = min(
                estoques_para_radar,
                key=lambda item: (
                    item["percentual"],
                    item["registro"].tipo_sanguineo
                )
            )

            registro_critico = estoque_critico["registro"]
            percentual_critico = estoque_critico["percentual"]

            tipo_alvo = registro_critico.tipo_sanguineo
            qtd_alvo = registro_critico.quantidade_bolsas or 0
            status_alvo = classificar_estoque(percentual_critico)

            # Doadores cadastrados com o mesmo tipo sanguíneo.
            # Não representa necessariamente proximidade geográfica.
            doadores_candidatos = (
                self.db.query(Doador)
                .filter(
                    Doador.tipo_sanguineo == tipo_alvo,
                    Doador.receber_alertas_sangue.is_(True)
                )
                .all()
            )

            doadores_compativeis = sum(
                1
                for doador in doadores_candidatos
                if doador.esta_apto_a_doar(hoje)[0]
            )

            radar_desc = (
                f"Estoque de {tipo_alvo} em situação de "
                f"{status_alvo.lower()}, com {qtd_alvo} bolsas "
                f"({percentual_critico:.1f}% da capacidade recomendada). "
                f"Existem {doadores_compativeis} doadores elegíveis "
                f"cadastrados com esse tipo sanguíneo."
            )

        else:
            tipo_alvo = None
            qtd_alvo = 0
            status_alvo = "Sem dados"
            doadores_compativeis = 0

            radar_desc = (
                "Não existem estoques com capacidade recomendada "
                "válida para gerar uma recomendação do Radar Inteligente."
            )

        # 9. Retornar dashboard
        return {
            "hemocentro_id": hemocentro.id,
            "nome_hemocentro": hemocentro.nome,

            "metricas": {
                "estoque_total": estoque_total,
                "doacoes_hoje": doacoes_hoje_count,
                "doacoes_crescimento": doacoes_crescimento,
                "agendamentos_hoje": agendamentos_count,
                "participacoes_campanhas_hoje": participacoes_campanhas_hoje,
                "alertas_ativos": alertas_count
            },

            "estoque": estoque_itens,

            "radar": {
                "tipo_sanguineo": tipo_alvo,
                "status": status_alvo,
                "quantidade_bolsas": qtd_alvo,
                "doadores_elegiveis_proximos": doadores_compativeis,
                "descricao": radar_desc
            }
        }

    