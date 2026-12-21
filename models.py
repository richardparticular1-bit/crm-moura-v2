"""Modelos do banco do CRM — versão 2.3 (+ identidade da clínica e marca da plataforma)"""
from datetime import datetime
from sqlalchemy import Boolean, DateTime, Integer, String, Text, ForeignKey, UniqueConstraint, CheckConstraint, Index, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Profissional(Base):
    __tablename__ = "profissionais"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150))
    cro: Mapped[str] = mapped_column(String(30), default="")
    especialidade: Mapped[str] = mapped_column(String(100), default="")
    telefone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    cor: Mapped[str] = mapped_column(String(20), default="#0ea5e9")  # cor na agenda
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Paciente(Base):
    __tablename__ = "patients"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(150))
    phone: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(120), default="")
    birth: Mapped[str | None] = mapped_column(String(10), nullable=True)
    lastVisit: Mapped[str | None] = mapped_column(String(10), nullable=True)
    numProntuario: Mapped[str] = mapped_column(String(30), default="")
    notes: Mapped[str] = mapped_column(Text, default="")
    reactivateSentAt: Mapped[str | None] = mapped_column(String(10), nullable=True)
    birthdaySentYear: Mapped[str | None] = mapped_column(String(4), nullable=True)  # ano do último envio de aniversário
    # ── identificação civil (v2.7) ──
    rg: Mapped[str] = mapped_column(String(30), default="")
    orgaoExpedidor: Mapped[str] = mapped_column(String(20), default="")
    cpf: Mapped[str] = mapped_column(String(20), default="")
    naturalidade: Mapped[str] = mapped_column(String(100), default="")
    nacionalidade: Mapped[str] = mapped_column(String(60), default="")
    estadoCivil: Mapped[str] = mapped_column(String(30), default="")
    profissao: Mapped[str] = mapped_column(String(100), default="")
    localTrabalho: Mapped[str] = mapped_column(String(150), default="")
    enderecoResidencial: Mapped[str] = mapped_column(String(250), default="")
    indicadoPor: Mapped[str] = mapped_column(String(150), default="")
    # ── responsável legal (paciente menor) ──
    respNome: Mapped[str] = mapped_column(String(150), default="")
    respRg: Mapped[str] = mapped_column(String(30), default="")
    respCpf: Mapped[str] = mapped_column(String(20), default="")
    respTelefone: Mapped[str] = mapped_column(String(30), default="")
    respEmail: Mapped[str] = mapped_column(String(120), default="")
    # ── alertas clínicos ──
    alergias: Mapped[str] = mapped_column(Text, default="")
    medicacoes: Mapped[str] = mapped_column(Text, default="")
    condicoesSistemicas: Mapped[str] = mapped_column(Text, default="")  # ex: "Diabetes, Hipertensão"
    # ── foto ──
    fotoPath: Mapped[str | None] = mapped_column(String(300), nullable=True)
    # Token opaco e imprevisível pro portal público do paciente (não é o id
    # interno — o id é previsível/sequencial e nunca deve abrir uma página
    # sem login). Gerado sob demanda na primeira vez que a carteirinha é
    # emitida; None até lá.
    tokenPortal: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Consulta(Base):
    __tablename__ = "appointments"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    numProntuario: Mapped[str] = mapped_column(String(30), default="")
    numOrcamento: Mapped[str] = mapped_column(String(30), default="")
    date: Mapped[str] = mapped_column(String(10))
    time: Mapped[str] = mapped_column(String(5))
    duracaoMinutos: Mapped[int] = mapped_column(Integer, default=60)
    procedure: Mapped[str] = mapped_column(String(120), default="Avaliação")
    status: Mapped[str] = mapped_column(String(20), default="agendado")
    confirmSent: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class ListaEspera(Base):
    __tablename__ = "lista_espera"
    __table_args__ = (UniqueConstraint("clinicaId", "patientId", name="uq_espera_clinica_paciente"),)
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    patientId: Mapped[str] = mapped_column(String(20), ForeignKey("patients.id"))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    procedure: Mapped[str] = mapped_column(String(120), default="Avaliação")
    preferencia: Mapped[str] = mapped_column(String(200), default="")
    notes: Mapped[str] = mapped_column(String(1000), default="")
    duracaoMinutos: Mapped[int] = mapped_column(Integer, default=60)
    contatado: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Pesquisa(Base):
    __tablename__ = "surveys"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    appointmentId: Mapped[str] = mapped_column(String(20))
    patientId: Mapped[str] = mapped_column(String(20))
    sentAt: Mapped[str | None] = mapped_column(String(10), nullable=True)
    score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reviewSent: Mapped[bool] = mapped_column(Boolean, default=False)
    reviewSentAt: Mapped[str | None] = mapped_column(String(10), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Tarefa(Base):
    __tablename__ = "tarefas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    titulo: Mapped[str] = mapped_column(String(200))
    descricao: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(30), default="pendente")   # pendente | em_andamento | concluida
    prioridade: Mapped[str] = mapped_column(String(20), default="normal")  # baixa | normal | alta
    responsavelId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    patientId: Mapped[str | None] = mapped_column(String(20), nullable=True)
    dataVencimento: Mapped[str | None] = mapped_column(String(10), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class MensagemChat(Base):
    __tablename__ = "chat_mensagens"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))
    canal: Mapped[str] = mapped_column(String(60), default="geral")
    conteudo: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class CadastroHistorico(Base):
    __tablename__ = "cadastros_historicos"
    __table_args__ = (
        UniqueConstraint("clinica_id", "origem_chave", name="uq_historicos_origem"),
        CheckConstraint("estado IN ('provisorio', 'confirmado', 'cancelado')", name="ck_historicos_estado"),
        Index("uq_historicos_prontuario_aberto", "clinica_id", "prontuario_normalizado", unique=True,
              postgresql_where=text("estado = 'provisorio'"), sqlite_where=text("estado = 'provisorio'")),
    )

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    clinica_id: Mapped[int] = mapped_column(ForeignKey("clinicas.id"))
    origem_chave: Mapped[str] = mapped_column(String(32))
    nome: Mapped[str] = mapped_column(String(150))
    prontuario: Mapped[str] = mapped_column(String(30))
    prontuario_normalizado: Mapped[str] = mapped_column(String(30))
    estado: Mapped[str] = mapped_column(String(16), default="provisorio")
    criado_por: Mapped[int] = mapped_column(Integer)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    revisado_por: Mapped[int | None] = mapped_column(Integer, nullable=True)
    revisado_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    paciente_id: Mapped[str | None] = mapped_column(ForeignKey("patients.id", ondelete="SET NULL"), nullable=True)


class EvidenciaHistorica(Base):
    __tablename__ = "evidencias_historicas"
    __table_args__ = (
        UniqueConstraint("historico_id", "campo", "valor", "fonte_sha256", "pagina", "origem", name="uq_evidencia_historica"),
        CheckConstraint("estado IN ('historico_legivel', 'candidato_duvidoso', 'confirmado_pelo_paciente')", name="ck_evidencia_estado"),
    )
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    historico_id: Mapped[str] = mapped_column(ForeignKey("cadastros_historicos.id", ondelete="CASCADE"), index=True)
    campo: Mapped[str] = mapped_column(String(30))
    valor: Mapped[str] = mapped_column(String(500))
    fonte_sha256: Mapped[str] = mapped_column(String(64))
    pagina: Mapped[int] = mapped_column(Integer)
    estado: Mapped[str] = mapped_column(String(30))
    origem: Mapped[str] = mapped_column(String(16), default="ocr")
    confirmado_por: Mapped[int | None] = mapped_column(Integer, nullable=True)
    confirmado_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class Clinica(Base):
    """Tenant do sistema multi-clínica. Cada clínica enxerga apenas seus próprios dados."""
    __tablename__ = "clinicas"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(60), default="")
    plano: Mapped[str] = mapped_column(String(30), default="trial")
    ativa: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    # ── identidade e dados legais do consultório (v2.3) — usados no cabeçalho do
    # app, na anamnese impressa e em qualquer documento que precise identificar
    # legalmente a clínica. logoPath aponta pro Supabase Storage (mesmo padrão
    # de fotoPath em Paciente); os demais são texto livre preenchido no cadastro
    # ou em Ajustes > Perfil do Consultório.
    logoPath: Mapped[str | None] = mapped_column(String(300), nullable=True)
    responsavelTecnico: Mapped[str] = mapped_column(String(150), default="")  # dentista responsável técnico
    croResponsavel: Mapped[str] = mapped_column(String(30), default="")       # CRO do responsável técnico
    croUf: Mapped[str] = mapped_column(String(4), default="")                 # UF do CRO — ex: "PR", exibido como CRO/PR
    cnpj: Mapped[str] = mapped_column(String(20), default="")
    enderecoCompleto: Mapped[str] = mapped_column(String(300), default="")
    telefoneWhatsapp: Mapped[str] = mapped_column(String(30), default="")
    email: Mapped[str] = mapped_column(String(120), default="")              # e-mail institucional da clínica
    cidade: Mapped[str] = mapped_column(String(60), default="")   # usado no payload do Pix (campo "merchant city")
    chavePix: Mapped[str] = mapped_column(String(140), default="")  # CPF/CNPJ/e-mail/telefone/chave aleatória
    tipoChavePix: Mapped[str] = mapped_column(String(20), default="")  # cpf | cnpj | email | telefone | aleatoria
    # Token opaco (256 bits) pro QR/página pública do consultório — mesmo
    # princípio do tokenPortal do paciente: nunca usar o id sequencial pra
    # isso, pra ninguém conseguir "passear" trocando o número na URL.
    tokenInfo: Mapped[str | None] = mapped_column(String(64), unique=True, nullable=True)


class FeedbackSAC(Base):
    """Feedback/suporte enviado por um usuário de clínica pro dono da
    plataforma — bug, sugestão, dúvida ou outro. Resposta é opcional e
    fica registrada aqui mesmo (não manda e-mail/WhatsApp automático,
    decisão do Richard: ele confere dentro do próprio app quando quiser)."""
    __tablename__ = "feedback_sac"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    usuarioId: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"))
    categoria: Mapped[str] = mapped_column(String(20))  # bug | sugestao | duvida | outro
    titulo: Mapped[str] = mapped_column(String(150))
    mensagem: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="aberto")  # aberto | respondido | fechado
    resposta: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    respondidoEm: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)


class PlanoSaaS(Base):
    """Plano de assinatura da PLATAFORMA — o que cada clínica paga pra usar o
    OdontoDesk. Não confundir com o financeiro de dentro da clínica
    (Lancamento), que é o que o PACIENTE paga pra clínica. Configurado só
    pelo superadmin, na tela de Clínicas."""
    __tablename__ = "planos_saas"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    nome: Mapped[str] = mapped_column(String(60))
    valor: Mapped[int] = mapped_column(Integer, default=0)  # centavos, mensal
    limitePacientes: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None = ilimitado
    limiteProfissionais: Mapped[int | None] = mapped_column(Integer, nullable=True)  # None = ilimitado
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class AssinaturaClinica(Base):
    """Assinatura da PLATAFORMA de uma clínica — vincula a um PlanoSaaS e
    acompanha o pagamento recorrente via Mercado Pago. bloqueadaManualmente
    é a ÚNICA forma de suspender o acesso: atraso de pagamento só gera aviso
    (pra clínica e pro superadmin), nunca bloqueio automático — quem decide
    bloquear é sempre uma pessoa, na tela de Clínicas."""
    __tablename__ = "assinaturas_clinica"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"), primary_key=True)
    planoId: Mapped[str | None] = mapped_column(String(20), ForeignKey("planos_saas.id"), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="trial")  # trial | ativa | atrasada | cancelada
    mpPreapprovalId: Mapped[str | None] = mapped_column(String(80), nullable=True)  # id da assinatura no Mercado Pago
    proximoVencimento: Mapped[str | None] = mapped_column(String(10), nullable=True)
    bloqueadaManualmente: Mapped[bool] = mapped_column(Boolean, default=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Plataforma(Base):
    """Marca neutra da plataforma (ex: OdontoDesk), exibida na tela de login
    ANTES do usuário se autenticar — quando o sistema ainda não sabe de qual
    clínica se trata. Linha única, id sempre 1. Editável só por superadmin."""
    __tablename__ = "plataforma"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    nome: Mapped[str] = mapped_column(String(150), default="OdontoDesk")
    logoPath: Mapped[str | None] = mapped_column(String(300), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Config(Base):
    __tablename__ = "settings"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"), primary_key=True)
    key: Mapped[str] = mapped_column(String(60), primary_key=True)
    value: Mapped[str] = mapped_column(Text, default="")


class PushSubscription(Base):
    __tablename__ = "push_subscriptions"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    endpoint: Mapped[str] = mapped_column(Text, unique=True)
    p256dh: Mapped[str] = mapped_column(String(255))
    auth: Mapped[str] = mapped_column(String(255))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    label: Mapped[str] = mapped_column(String(100), default="")  # ex: "Celular de Richard"
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class NotificacaoEnviada(Base):
    """Registra que já notificamos uma consulta em determinado lead time, para não duplicar envios."""
    __tablename__ = "notificacoes_enviadas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    appointmentId: Mapped[str] = mapped_column(String(20))
    tipo: Mapped[str] = mapped_column(String(30))  # ex: "lembrete_60min", "lembrete_dia"
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Lancamento(Base):
    """Módulo financeiro: cada linha é uma cobrança (à vista ou uma parcela).
    IMPORTANTE: valor é armazenado em CENTAVOS (inteiro) para evitar erros de
    arredondamento de ponto flutuante. R$ 150,00 => 15000."""
    __tablename__ = "lancamentos"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    appointmentId: Mapped[str | None] = mapped_column(String(20), nullable=True)  # consulta de origem, se houver
    descricao: Mapped[str] = mapped_column(String(200), default="")
    valor: Mapped[int] = mapped_column(Integer, default=0)  # CENTAVOS
    vencimento: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    pagoEm: Mapped[str | None] = mapped_column(String(10), nullable=True)  # null = em aberto
    formaPagamento: Mapped[str] = mapped_column(String(30), default="")  # dinheiro | pix | cartao_credito | cartao_debito | boleto | outro
    numOrcamento: Mapped[str] = mapped_column(String(30), default="")
    observacoes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class Evolucao(Base):
    """Prontuário digital: evolução clínica IMUTÁVEL.
    Registro legal — não existe endpoint de edição nem exclusão.
    Erros são corrigidos com uma nova evolução de retificação."""
    __tablename__ = "evolucoes"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))  # autor legal, obrigatório
    denteRegiao: Mapped[str] = mapped_column(String(60), default="")   # ex: "2MID", "arco superior"
    procedimento: Mapped[str] = mapped_column(String(120), default="")
    conteudo: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Orcamento(Base):
    """Plano de tratamento orçado. Total = soma dos itens.
    Fluxo de status: rascunho -> apresentado -> aprovado | recusado."""
    __tablename__ = "orcamentos"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    data: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    status: Mapped[str] = mapped_column(String(20), default="rascunho")  # rascunho | apresentado | aprovado | recusado
    observacoes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, onupdate=datetime.now)


class OrcamentoItem(Base):
    __tablename__ = "orcamento_itens"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    orcamentoId: Mapped[str] = mapped_column(String(20), ForeignKey("orcamentos.id"))
    procedimento: Mapped[str] = mapped_column(String(150))
    denteRegiao: Mapped[str] = mapped_column(String(60), default="")
    quantidade: Mapped[int] = mapped_column(Integer, default=1)
    valor: Mapped[int] = mapped_column(Integer, default=0)  # CENTAVOS, unitário


class Usuario(Base):
    """Usuário do sistema. Senha SEMPRE armazenada como hash bcrypt.
    Login pode ser por e-mail OU por username — a conta que se cadastra
    sozinha (signup público) sempre usa e-mail de verdade, porque precisa
    confirmar por e-mail; membros de equipe adicionados por um admin já
    logado (Gerenciar equipe) podem usar só um nome de usuário simples,
    sem precisar de um e-mail de verdade."""
    __tablename__ = "usuarios"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nome: Mapped[str] = mapped_column(String(150))
    email: Mapped[str | None] = mapped_column(String(120), unique=True, nullable=True)
    username: Mapped[str | None] = mapped_column(String(60), unique=True, nullable=True)
    senhaHash: Mapped[str] = mapped_column(String(100))
    profissionalId: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    isSuperAdmin: Mapped[bool] = mapped_column(Boolean, default=False)  # acesso multi-clínica (plataforma)
    isClinicaAdmin: Mapped[bool] = mapped_column(Boolean, default=False)
    emailVerificado: Mapped[bool] = mapped_column(Boolean, default=True)  # False só para cadastros públicos (Fase 4)
    emailVerifyToken: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Sessao(Base):
    """Sessão de login: token opaco com validade. Logout = excluir a linha."""
    __tablename__ = "sessoes"
    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    usuarioId: Mapped[int] = mapped_column(Integer, ForeignKey("usuarios.id"))
    expiresAt: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class Anexo(Base):
    """Arquivo anexado ao prontuário do paciente (radiografia, documento,
    consentimento assinado, foto). O binário vive no Supabase Storage
    (bucket privado); aqui fica só o metadado + caminho."""
    __tablename__ = "anexos"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    categoria: Mapped[str] = mapped_column(String(30), default="documento")  # radiografia | documento | consentimento | foto | outro
    nome: Mapped[str] = mapped_column(String(200))          # nome original do arquivo
    mimeType: Mapped[str] = mapped_column(String(100))
    tamanho: Mapped[int] = mapped_column(Integer, default=0)  # bytes
    storagePath: Mapped[str] = mapped_column(String(300))   # caminho no bucket
    # Se este anexo é uma CÓPIA EDITADA (recorte, marcação, ajuste) de outro
    # anexo já existente, origemId aponta pro original. O original nunca é
    # sobrescrito — toda edição nasce como um anexo novo e independente,
    # preservando o arquivo-fonte intacto para fins legais/diagnósticos.
    origemId: Mapped[str | None] = mapped_column(String(20), ForeignKey("anexos.id"), nullable=True)
    # Campos opcionais usados só por categorias específicas de imagem clínica:
    # - categoria="elemento": dente (e opcionalmente face) identificam de qual
    #   dente/face é a foto — mesmo vocabulário do odontograma (face="dente"
    #   quando a foto é do dente inteiro, não de uma face específica).
    # - categoria="periapical" / "facial": posicao identifica o slot fixo da
    #   grade (ex: "sup_canino_dir", "perfil_direito").
    dente: Mapped[str | None] = mapped_column(String(3), nullable=True)
    face: Mapped[str | None] = mapped_column(String(20), nullable=True)
    posicao: Mapped[str | None] = mapped_column(String(40), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class RetornoConfig(Base):
    """Retorno preventivo por paciente. meses=None usa o padrão da clínica.
    Tabela separada (em vez de coluna em patients) para nascer via create_all
    sem SQL manual no Supabase."""
    __tablename__ = "retorno_config"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    patientId: Mapped[str] = mapped_column(String(20), primary_key=True)
    meses: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sentAt: Mapped[str | None] = mapped_column(String(10), nullable=True)  # último convite de retorno enviado


class Despesa(Base):
    """Gasto do consultório (aluguel, material, laboratório, salário...).
    Comprovante opcional no Supabase Storage (mesma infra dos anexos)."""
    __tablename__ = "despesas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    categoria: Mapped[str] = mapped_column(String(30), default="outro")
    descricao: Mapped[str] = mapped_column(String(200), default="")
    valor: Mapped[int] = mapped_column(Integer, default=0)  # CENTAVOS
    data: Mapped[str] = mapped_column(String(10))  # YYYY-MM-DD
    comprovanteNome: Mapped[str | None] = mapped_column(String(200), nullable=True)
    comprovanteMime: Mapped[str | None] = mapped_column(String(100), nullable=True)
    comprovantePath: Mapped[str | None] = mapped_column(String(300), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class OdontogramaMarca(Base):
    """Odontograma: registro clínico IMUTÁVEL por dente/face (mesmo princípio das
    evoluções — corrigir é registrar uma marcação nova, não editar a antiga).
    face='dente' representa o dente inteiro (ausente, implante, coroa, canal...);
    demais valores de face são áreas específicas (oclusal/vestibular/lingual/mesial/distal)."""
    __tablename__ = "odontograma_marcas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))
    dente: Mapped[str] = mapped_column(String(3))   # "11".."48" (permanentes), "51".."85" (decíduos)
    face: Mapped[str] = mapped_column(String(20))   # oclusal | vestibular | lingual | mesial | distal | dente
    status: Mapped[str] = mapped_column(String(20))
    observacao: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ConsentimentoMidia(Base):
    """Consentimento do paciente para usos de mídia clínica (fotos/vídeos,
    radiografias, divulgação científica ou de marketing). Registro IMUTÁVEL,
    um por tipo de autorização — revogar não edita a linha anterior, cria uma
    nova com status='revogado'; o estado vigente de cada tipo é sempre a
    linha mais recente daquele tipo. Vale por prazo indeterminado até ser
    revogado; não expira sozinho."""
    __tablename__ = "consentimentos_midia"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    tipo: Mapped[str] = mapped_column(String(40))    # ver TIPOS_CONSENTIMENTO_MIDIA no main.py
    status: Mapped[str] = mapped_column(String(20))  # autorizado | revogado
    assinaturaPath: Mapped[str | None] = mapped_column(String(300), nullable=True)  # rubrica daquele evento, no Storage
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))  # quem colheu
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class ConsentimentoOrcamento(Base):
    """Prova de que o paciente concordou com um plano de tratamento e seu
    valor — rubrica do paciente E do profissional coletadas no momento da
    aprovação do orçamento. Registro IMUTÁVEL, um por aprovação; não existe
    edição nem reaprovação — um orçamento recusado e reapresentado gera um
    orçamento novo, com seu próprio consentimento."""
    __tablename__ = "consentimentos_orcamento"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    orcamentoId: Mapped[str] = mapped_column(String(20), ForeignKey("orcamentos.id"))
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))
    assinaturaPacientePath: Mapped[str] = mapped_column(String(300))
    assinaturaProfissionalPath: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class DocumentoEmitido(Base):
    """Documento emitido pro paciente — prescrição ou atestado — com timbre
    da clínica e assinatura do profissional. Guardado pra reimprimir depois;
    o conteúdo específico de cada tipo (itens da receita, motivo do
    atestado...) fica em JSON, já que os campos variam por tipo."""
    __tablename__ = "documentos_emitidos"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    profissionalId: Mapped[int] = mapped_column(Integer, ForeignKey("profissionais.id"))
    tipo: Mapped[str] = mapped_column(String(20))  # prescricao | atestado
    conteudo: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class AnamneseModelo(Base):
    """Modelo/template de anamnese (ex: Padrão, Infantil, Ortodôntica, Cirurgia
    e Implante) — cada clínica tem os próprios, e pode editar/criar mais no
    futuro. As perguntas clínicas ficam em AnamnesePergunta, em ordem."""
    __tablename__ = "anamnese_modelos"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)


class AnamnesePergunta(Base):
    """Uma pergunta clínica de um modelo de anamnese. Sempre respondida como
    Sim/Não/Não sei + campo de texto opcional ("informações adicionais"),
    igual ao padrão do Codental — por isso não há coluna de "tipo"."""
    __tablename__ = "anamnese_perguntas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    modeloId: Mapped[str] = mapped_column(String(20), ForeignKey("anamnese_modelos.id"))
    ordem: Mapped[int] = mapped_column(Integer, default=0)
    texto: Mapped[str] = mapped_column(String(300))


class AnamneseRemota(Base):
    """Link/QR para o PACIENTE preencher a própria anamnese remotamente,
    antes ou fora de uma consulta presencial — inspirado no fluxo do
    Codental. Registro imutável enquanto pendente/preenchido; ao ser
    aprovado pela equipe, os dados vão para o cadastro do paciente
    (Paciente) e a queixa principal se torna uma Evolucao normal, com
    o profissional que revisou como autor. O token é opaco (256 bits),
    igual ao tokenPortal — é a única credencial que abre o formulário
    público, sem exigir login do paciente.
    status: pendente (link criado, ainda não respondido) | preenchido
    (paciente enviou, aguardando revisão) | aprovado (equipe confirmou
    e os dados já foram aplicados ao cadastro)."""
    __tablename__ = "anamneses_remotas"
    clinicaId: Mapped[int] = mapped_column(Integer, ForeignKey("clinicas.id"))
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    patientId: Mapped[str] = mapped_column(String(20))
    modeloId: Mapped[str | None] = mapped_column(String(20), ForeignKey("anamnese_modelos.id"), nullable=True)
    token: Mapped[str] = mapped_column(String(64), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="pendente")
    respostas: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON com os campos enviados pelo paciente
    # Rubrica de quem preencheu (paciente, ou o próprio paciente na presença
    # do profissional), colhida no momento do preenchimento — nunca
    # sobrescrita depois, mesmo que a equipe edite campos na revisão.
    assinaturaPath: Mapped[str | None] = mapped_column(String(300), nullable=True)
    aprovadoPor: Mapped[int | None] = mapped_column(Integer, ForeignKey("profissionais.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    filledAt: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    aprovadoEm: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
