-- Modelagem relacional (SQLite local; tipos compatíveis com PostgreSQL/MySQL)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS clientes (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    cnpj             VARCHAR(14) NOT NULL UNIQUE,
    razao_social     VARCHAR(200) NOT NULL,
    situacao_cadastral VARCHAR(30) NOT NULL,
    municipio        VARCHAR(100),
    uf               VARCHAR(2),
    criado_em        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS demandas (
    id                    INTEGER PRIMARY KEY AUTOINCREMENT,
    cliente_id            INTEGER NOT NULL REFERENCES clientes(id),
    descricao             TEXT NOT NULL,
    categoria             VARCHAR(20) NOT NULL CHECK (categoria IN ('Bug','Melhoria','Dúvida')),
    urgencia              VARCHAR(10) NOT NULL CHECK (urgencia IN ('Alta','Média','Baixa')),
    origem_classificacao  VARCHAR(20) NOT NULL CHECK (origem_classificacao IN ('gemini','regras')),
    status                VARCHAR(20) NOT NULL DEFAULT 'ABERTA'
                          CHECK (status IN ('ABERTA','EM_ANDAMENTO','CONCLUIDA','REJEITADA')),
    data_abertura         TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    data_previsao_entrega DATE NOT NULL,
    valor_estimado        DECIMAL(12,2)
);

CREATE TABLE IF NOT EXISTS historico_status (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    demanda_id    INTEGER NOT NULL REFERENCES demandas(id),
    status_de     VARCHAR(20),
    status_para   VARCHAR(20) NOT NULL,
    alterado_por  VARCHAR(100) NOT NULL,
    alterado_em   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS logs_integracao (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    servico       VARCHAR(50) NOT NULL,          -- brasilapi-cnpj, brasilapi-feriados, gemini
    url           VARCHAR(300) NOT NULL,
    status_http   INTEGER NOT NULL,              -- 200, 400, 404, 500, 0 = falha de rede
    payload       TEXT,
    resposta      TEXT,
    criado_em     TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_demandas_cliente   ON demandas(cliente_id);
CREATE INDEX IF NOT EXISTS idx_demandas_status    ON demandas(status);
CREATE INDEX IF NOT EXISTS idx_demandas_previsao  ON demandas(data_previsao_entrega);
CREATE INDEX IF NOT EXISTS idx_historico_demanda  ON historico_status(demanda_id);
CREATE INDEX IF NOT EXISTS idx_logs_servico_data  ON logs_integracao(servico, criado_em);
