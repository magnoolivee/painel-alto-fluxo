-- Modelo relacional do Sistema de Gestão de Demandas (estilo JIRA/Scrum)
-- Banco: SQLite (mesmos conceitos de MySQL/PostgreSQL: PK, FK, JOIN, agregação)

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS usuarios (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  nome TEXT NOT NULL,
  papel TEXT NOT NULL CHECK (papel IN ('product_owner','scrum_master','desenvolvedor','analista','negocio')),
  email TEXT NOT NULL UNIQUE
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
  status TEXT NOT NULL DEFAULT 'planejada' CHECK (status IN ('planejada','ativa','encerrada'))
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
  status TEXT NOT NULL DEFAULT 'backlog' CHECK (status IN ('backlog','a_fazer','fazendo','revisao','concluido')),
  prioridade TEXT NOT NULL DEFAULT 'media' CHECK (prioridade IN ('baixa','media','alta','critica')),
  pontos INTEGER NOT NULL DEFAULT 1 CHECK (pontos > 0),
  prazo TEXT,
  criado_em TEXT NOT NULL DEFAULT (date('now')),
  concluido_em TEXT
);

-- Dependência: uma demanda só começa depois de outra (gestão de projetos)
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
  status TEXT NOT NULL DEFAULT 'aberto' CHECK (status IN ('aberto','mitigado','ocorrido'))
);

CREATE TABLE IF NOT EXISTS requisitos (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  projeto_id INTEGER NOT NULL REFERENCES projetos(id),
  codigo TEXT NOT NULL UNIQUE,
  tipo TEXT NOT NULL CHECK (tipo IN ('funcional','nao_funcional')),
  descricao TEXT NOT NULL,
  regra_negocio TEXT NOT NULL DEFAULT ''
);
