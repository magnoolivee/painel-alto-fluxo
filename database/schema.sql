-- Modelo relacional do Painel Alto Fluxo (SQLite local).
-- Mesmos conceitos de PostgreSQL/MySQL: PK, FK, CHECK, UNIQUE e índices.
-- Só dados fictícios ou mascarados entram na demonstração.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  papel TEXT NOT NULL CHECK (papel IN
    ('product_owner','scrum_master','desenvolvedor','analista','negocio')),
  email TEXT NOT NULL UNIQUE,
  habilidade TEXT NOT NULL DEFAULT 'geral',
  limite_wip INTEGER NOT NULL DEFAULT 5 CHECK (limite_wip > 0)
);

CREATE TABLE IF NOT EXISTS projetos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  objetivo_negocio TEXT NOT NULL,
  criado_em TEXT NOT NULL DEFAULT (date('now'))
);

CREATE TABLE IF NOT EXISTS sprints (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  nome TEXT NOT NULL,
  meta TEXT NOT NULL,
  inicio TEXT NOT NULL,
  fim TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'planejada'
    CHECK (status IN ('planejada','ativa','encerrada')),
  CHECK (fim >= inicio)
);

-- Cerimônia registrada de verdade: decisão e impedimento ficam na sprint.
CREATE TABLE IF NOT EXISTS cerimonias (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  sprint_id INTEGER NOT NULL REFERENCES sprints(id),
  tipo TEXT NOT NULL CHECK (tipo IN
    ('planejamento','refinamento','diaria','revisao','retrospectiva')),
  data TEXT NOT NULL DEFAULT (date('now')),
  participantes TEXT NOT NULL DEFAULT '',
  decisao TEXT NOT NULL,
  impedimento TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS demandas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  sprint_id INTEGER REFERENCES sprints(id),
  responsavel_id INTEGER REFERENCES usuarios(id),
  tipo TEXT NOT NULL CHECK (tipo IN ('historia','tarefa','incidente','melhoria')),
  titulo TEXT NOT NULL,
  descricao TEXT NOT NULL DEFAULT '',
  criterio_aceite TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'backlog'
    CHECK (status IN ('backlog','a_fazer','fazendo','revisao','concluido')),
  prioridade TEXT NOT NULL DEFAULT 'media'
    CHECK (prioridade IN ('baixa','media','alta','critica')),
  pontos INTEGER NOT NULL DEFAULT 1 CHECK (pontos > 0),
  prazo TEXT,
  criado_em TEXT NOT NULL DEFAULT (datetime('now')),
  concluido_em TEXT
);

CREATE TABLE IF NOT EXISTS dependencias (
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  depende_de_id INTEGER NOT NULL REFERENCES demandas(id),
  PRIMARY KEY (demanda_id, depende_de_id),
  CHECK (demanda_id <> depende_de_id)
);

CREATE TABLE IF NOT EXISTS riscos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  descricao TEXT NOT NULL,
  probabilidade TEXT NOT NULL CHECK (probabilidade IN ('baixa','media','alta')),
  impacto TEXT NOT NULL CHECK (impacto IN ('baixo','medio','alto')),
  mitigacao TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'aberto'
    CHECK (status IN ('aberto','mitigado','ocorrido'))
);

CREATE TABLE IF NOT EXISTS requisitos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  codigo TEXT NOT NULL UNIQUE,
  tipo TEXT NOT NULL CHECK (tipo IN ('funcional','nao_funcional')),
  descricao TEXT NOT NULL,
  regra_negocio TEXT NOT NULL DEFAULT '',
  versao_atual INTEGER NOT NULL DEFAULT 1 CHECK (versao_atual > 0)
);

-- Mudança de requisito não apaga o passado: cada versão fica registrada.
CREATE TABLE IF NOT EXISTS requisito_versoes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requisito_id INTEGER NOT NULL REFERENCES requisitos(id),
  versao INTEGER NOT NULL CHECK (versao > 0),
  descricao TEXT NOT NULL,
  regra_negocio TEXT NOT NULL DEFAULT '',
  motivo TEXT NOT NULL,
  criado_em TEXT NOT NULL DEFAULT (datetime('now')),
  UNIQUE (requisito_id, versao)
);

-- Rastreabilidade: requisito -> demanda -> teste -> entrega.
CREATE TABLE IF NOT EXISTS rastreabilidade (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  requisito_id INTEGER NOT NULL REFERENCES requisitos(id),
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  teste TEXT NOT NULL,
  entrega TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'em_andamento'
    CHECK (status IN ('em_andamento','testado','entregue')),
  UNIQUE (requisito_id, demanda_id)
);

-- Empresa validada em API pública. CNPJ aparece mascarado na tela.
CREATE TABLE IF NOT EXISTS clientes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  cnpj VARCHAR(14) NOT NULL UNIQUE,
  razao_social VARCHAR(200) NOT NULL DEFAULT '',
  situacao_cadastral VARCHAR(30) NOT NULL DEFAULT 'DESCONHECIDA',
  municipio VARCHAR(100),
  uf VARCHAR(2),
  criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Caso da fila de validação, ligado a uma demanda do quadro.
CREATE TABLE IF NOT EXISTS casos_validacao (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  demanda_id INTEGER NOT NULL UNIQUE REFERENCES demandas(id),
  cliente_id INTEGER REFERENCES clientes(id),
  descricao TEXT NOT NULL,
  categoria TEXT NOT NULL CHECK (categoria IN ('Bug','Melhoria','Dúvida','Validação')),
  urgencia TEXT NOT NULL CHECK (urgencia IN ('Alta','Média','Baixa')),
  origem_classificacao TEXT NOT NULL CHECK (origem_classificacao IN ('gemini','regras')),
  proxima_acao TEXT NOT NULL,
  motivos TEXT NOT NULL DEFAULT '[]',
  score INTEGER NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 100),
  documento_divergente INTEGER NOT NULL DEFAULT 0 CHECK (documento_divergente IN (0,1)),
  tentativas INTEGER NOT NULL DEFAULT 1 CHECK (tentativas > 0),
  sla_dias_uteis INTEGER NOT NULL CHECK (sla_dias_uteis > 0),
  prazo TEXT NOT NULL,
  chave_idempotencia TEXT UNIQUE,
  retrabalho INTEGER NOT NULL DEFAULT 0 CHECK (retrabalho >= 0),
  iniciado_em TEXT NOT NULL DEFAULT (datetime('now')),
  concluido_em TEXT
);

-- Auditoria: quem mudou o quê, de onde para onde, quando.
CREATE TABLE IF NOT EXISTS historico_status (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  status_de TEXT,
  status_para TEXT NOT NULL,
  alterado_por TEXT NOT NULL,
  alterado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Feedback humano: a sugestão automática e a decisão da pessoa.
CREATE TABLE IF NOT EXISTS decisoes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  caso_id INTEGER NOT NULL REFERENCES casos_validacao(id),
  sugestao TEXT NOT NULL,
  decisao_humana TEXT NOT NULL
    CHECK (decisao_humana IN ('aprovar','rejeitar','pedir_correcao')),
  concordou INTEGER NOT NULL CHECK (concordou IN (0,1)),
  analista TEXT NOT NULL,
  observacao TEXT NOT NULL DEFAULT '',
  criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Toda integração externa deixa log (payload/resposta mascarados).
CREATE TABLE IF NOT EXISTS logs_integracao (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  servico VARCHAR(50) NOT NULL,
  url VARCHAR(300) NOT NULL,
  status_http INTEGER NOT NULL,
  duracao_ms INTEGER NOT NULL DEFAULT 0,
  payload TEXT,
  resposta TEXT,
  criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Mapa de arquitetura ligado às telas e tabelas reais do sistema.
CREATE TABLE IF NOT EXISTS componentes_arquitetura (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  camada TEXT NOT NULL CHECK (camada IN
    ('estrategia','processo','dados','aplicacao','tecnologia')),
  nome TEXT NOT NULL,
  descricao TEXT NOT NULL,
  onde_aparece TEXT NOT NULL,
  UNIQUE (camada, nome)
);

CREATE INDEX IF NOT EXISTS idx_demandas_status   ON demandas(status);
CREATE INDEX IF NOT EXISTS idx_demandas_sprint   ON demandas(sprint_id);
CREATE INDEX IF NOT EXISTS idx_demandas_resp     ON demandas(responsavel_id);
CREATE INDEX IF NOT EXISTS idx_demandas_prazo    ON demandas(prazo);
CREATE INDEX IF NOT EXISTS idx_casos_score       ON casos_validacao(score DESC);
CREATE INDEX IF NOT EXISTS idx_casos_prazo       ON casos_validacao(prazo);
CREATE INDEX IF NOT EXISTS idx_historico_demanda ON historico_status(demanda_id, alterado_em);
CREATE INDEX IF NOT EXISTS idx_logs_servico_data ON logs_integracao(servico, criado_em);
CREATE INDEX IF NOT EXISTS idx_cerimonias_sprint ON cerimonias(sprint_id, data);
CREATE INDEX IF NOT EXISTS idx_rastreab_req      ON rastreabilidade(requisito_id);
CREATE INDEX IF NOT EXISTS idx_decisoes_caso     ON decisoes(caso_id);
