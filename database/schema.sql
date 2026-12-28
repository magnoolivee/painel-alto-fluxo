-- Modelo relacional do Painel Alto Fluxo — Expedição em Dias Úteis.
-- SQLite local; mesmos conceitos de PostgreSQL/MySQL: PK, FK, CHECK, índices.
-- Só dados fictícios de demonstração.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS equipes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL UNIQUE,
  habilidade TEXT NOT NULL DEFAULT 'expedicao',
  capacidade_horas_dia REAL NOT NULL CHECK (capacidade_horas_dia > 0)
);

CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  papel TEXT NOT NULL CHECK (papel IN
    ('product_owner','scrum_master','desenvolvedor','analista','operacao')),
  email TEXT NOT NULL UNIQUE,
  equipe_id INTEGER REFERENCES equipes(id)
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

-- Feriado nacional vem da BrasilAPI; estadual/local entra manual, porque
-- a API pública é nacional. A fonte fica registrada em cada linha.
CREATE TABLE IF NOT EXISTS feriados (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  data TEXT NOT NULL UNIQUE,
  nome TEXT NOT NULL,
  tipo TEXT NOT NULL CHECK (tipo IN ('nacional','estadual','local')),
  fonte TEXT NOT NULL CHECK (fonte IN ('brasilapi','manual','cache')),
  ano INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS demandas (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  sprint_id INTEGER REFERENCES sprints(id),
  equipe_id INTEGER REFERENCES equipes(id),
  responsavel_id INTEGER REFERENCES usuarios(id),
  tipo TEXT NOT NULL CHECK (tipo IN ('historia','tarefa','incidente','melhoria')),
  operacao TEXT NOT NULL DEFAULT 'expedicao'
    CHECK (operacao IN ('pedido','coleta','separacao','expedicao','entrega')),
  titulo TEXT NOT NULL,
  descricao TEXT NOT NULL DEFAULT '',
  criterio_aceite TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'backlog'
    CHECK (status IN ('backlog','a_fazer','fazendo','revisao','concluido')),
  prioridade TEXT NOT NULL DEFAULT 'media'
    CHECK (prioridade IN ('baixa','media','alta','critica')),
  urgencia TEXT NOT NULL DEFAULT 'Média' CHECK (urgencia IN ('Alta','Média','Baixa')),
  origem_classificacao TEXT NOT NULL DEFAULT 'regras'
    CHECK (origem_classificacao IN ('gemini','regras')),
  proxima_acao TEXT NOT NULL DEFAULT 'distribuir',
  score INTEGER NOT NULL DEFAULT 0 CHECK (score BETWEEN 0 AND 100),
  motivos TEXT NOT NULL DEFAULT '[]',
  pontos INTEGER NOT NULL DEFAULT 1 CHECK (pontos > 0),
  esforco_horas REAL NOT NULL DEFAULT 4 CHECK (esforco_horas > 0),
  prazo TEXT NOT NULL,
  excecao_feriado_aprovada INTEGER NOT NULL DEFAULT 0
    CHECK (excecao_feriado_aprovada IN (0,1)),
  excecao_aprovada_por TEXT,
  criado_em TEXT NOT NULL DEFAULT (datetime('now')),
  concluido_em TEXT
);

CREATE TABLE IF NOT EXISTS dependencias (
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  depende_de_id INTEGER NOT NULL REFERENCES demandas(id),
  PRIMARY KEY (demanda_id, depende_de_id),
  CHECK (demanda_id <> depende_de_id)
);

-- Resultado do motor: quantas horas de cada demanda caem em cada dia.
-- Por padrão nunca em feriado/fim de semana; exceção só aprovada por humano.
CREATE TABLE IF NOT EXISTS alocacoes (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  equipe_id INTEGER NOT NULL REFERENCES equipes(id),
  data TEXT NOT NULL,
  horas REAL NOT NULL CHECK (horas > 0),
  em_feriado INTEGER NOT NULL DEFAULT 0 CHECK (em_feriado IN (0,1)),
  custo_estimado REAL NOT NULL DEFAULT 0 CHECK (custo_estimado >= 0),
  UNIQUE (demanda_id, equipe_id, data)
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

CREATE TABLE IF NOT EXISTS historico_status (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  demanda_id INTEGER NOT NULL REFERENCES demandas(id),
  status_de TEXT,
  status_para TEXT NOT NULL,
  alterado_por TEXT NOT NULL,
  alterado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS logs_integracao (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  servico VARCHAR(50) NOT NULL,
  url VARCHAR(300) NOT NULL,
  status_http INTEGER NOT NULL,
  duracao_ms INTEGER NOT NULL DEFAULT 0,
  resposta TEXT,
  criado_em TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Parâmetro configurável da operação (ex.: custo da hora em feriado).
-- É valor de exemplo editável, não salário de ninguém.
CREATE TABLE IF NOT EXISTS configuracoes (
  chave TEXT PRIMARY KEY,
  valor TEXT NOT NULL,
  descricao TEXT NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS componentes_arquitetura (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  camada TEXT NOT NULL CHECK (camada IN
    ('estrategia','processo','dados','aplicacao','tecnologia')),
  nome TEXT NOT NULL,
  descricao TEXT NOT NULL,
  onde_aparece TEXT NOT NULL,
  UNIQUE (camada, nome)
);

CREATE INDEX IF NOT EXISTS idx_demandas_status  ON demandas(status);
CREATE INDEX IF NOT EXISTS idx_demandas_prazo   ON demandas(prazo);
CREATE INDEX IF NOT EXISTS idx_demandas_equipe  ON demandas(equipe_id);
CREATE INDEX IF NOT EXISTS idx_alocacoes_data   ON alocacoes(data);
CREATE INDEX IF NOT EXISTS idx_alocacoes_equipe ON alocacoes(equipe_id, data);
CREATE INDEX IF NOT EXISTS idx_feriados_ano     ON feriados(ano, data);
CREATE INDEX IF NOT EXISTS idx_historico_dem    ON historico_status(demanda_id, alterado_em);
CREATE INDEX IF NOT EXISTS idx_logs_servico     ON logs_integracao(servico, criado_em);
CREATE INDEX IF NOT EXISTS idx_cerimonias_spr   ON cerimonias(sprint_id, data);
CREATE INDEX IF NOT EXISTS idx_rastreab_req     ON rastreabilidade(requisito_id);
