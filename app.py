#!/usr/bin/env python3
"""Painel Alto Fluxo — validação e operação inteligente.

Fila de validação de cadastros/demandas em operação de alto fluxo:
caso entra, empresa é conferida em API pública, prazo é calculado em
dias úteis com feriados, a classificação automática sugere categoria,
urgência e próxima ação em JSON validado, um score explicável ordena a
fila e a pessoa decide — com auditoria de cada passo.

Só biblioteca padrão do Python. Banco SQLite (database/schema.sql).
Rodar:  python3 app.py        -> http://localhost:8000
Testar: python3 -m unittest discover tests
IA externa é opcional: GEMINI_API_KEY=... python3 app.py
Sem chave, o classificador por regras assume e a origem fica registrada.
"""
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).parent
DB_PATH = BASE / "painel.db"
STATIC = BASE / "static"
BRASILAPI = "https://brasilapi.com.br/api"
SLA_DIAS_UTEIS = {"Alta": 2, "Média": 5, "Baixa": 10}
CATEGORIAS = {"Bug", "Melhoria", "Dúvida", "Validação"}
URGENCIAS = {"Alta", "Média", "Baixa"}
ACOES = {"aprovar", "rejeitar", "pedir_correcao", "revalidar_empresa",
         "conferir_documento", "aguardar_cliente"}
COLUNAS = ["backlog", "a_fazer", "fazendo", "revisao", "concluido"]


# ---------------------------------------------------------------- banco
def conectar(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _colunas(conn, tabela):
    return {r[1] for r in conn.execute(f"PRAGMA table_info({tabela})")}


def _migrar(conn):
    """Banco antigo ganha as colunas novas sem perder o que já tinha."""
    if "habilidade" not in _colunas(conn, "usuarios"):
        conn.execute("ALTER TABLE usuarios ADD COLUMN habilidade TEXT NOT NULL DEFAULT 'geral'")
        conn.execute("ALTER TABLE usuarios ADD COLUMN limite_wip INTEGER NOT NULL DEFAULT 5")
    if "versao_atual" not in _colunas(conn, "requisitos"):
        conn.execute("ALTER TABLE requisitos ADD COLUMN versao_atual INTEGER NOT NULL DEFAULT 1")


def linhas(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def init_db(db_path=DB_PATH):
    conn = conectar(db_path)
    conn.executescript((BASE / "database" / "schema.sql").read_text(encoding="utf-8"))
    _migrar(conn)
    if conn.execute("SELECT COUNT(*) FROM projetos").fetchone()[0] == 0:
        _seed(conn)
    conn.commit()
    return conn


# ------------------------------------------------------------------ seed
def _seed(conn):
    """Dados fictícios de demonstração, com datas relativas a hoje para
    prazo, TMO e gargalo aparecerem vivos em qualquer dia."""
    hoje = date.today()
    agora = datetime.now()
    d = lambda dias: (hoje + timedelta(days=dias)).isoformat()          # noqa: E731
    h = lambda horas: (agora - timedelta(hours=horas)).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731

    conn.execute("INSERT INTO projetos (nome, objetivo_negocio) VALUES (?,?)",
                 ("Operação de Validação",
                  "Validar cadastro com prazo, risco e qualidade visíveis: "
                  "atacar primeiro o caso que ameaça SLA e cliente."))
    conn.executemany(
        "INSERT INTO usuarios (nome,papel,email,habilidade,limite_wip) VALUES (?,?,?,?,?)",
        [("Magno de Oliveira", "analista", "magnoolivee@outlook.com", "validacao", 4),
         ("Ana Negócio", "product_owner", "ana@empresa.exemplo", "produto", 5),
         ("Bruno Scrum", "scrum_master", "bruno@empresa.exemplo", "processo", 5),
         ("Carla Dev", "desenvolvedor", "carla@empresa.exemplo", "integracao", 4),
         ("Diego Analista", "analista", "diego@empresa.exemplo", "documental", 3)])
    conn.executemany(
        "INSERT INTO sprints (projeto_id,nome,meta,inicio,fim,status) VALUES (1,?,?,?,?,?)",
        [("Sprint 1", "Fila de validação com prazo e score funcionando",
          d(-7), d(7), "ativa"),
         ("Sprint 2", "Relatórios de operação e qualidade da decisão",
          d(8), d(22), "planejada")])
    conn.executemany(
        "INSERT INTO cerimonias (sprint_id,tipo,data,participantes,decisao,impedimento)"
        " VALUES (1,?,?,?,?,?)",
        [("planejamento", d(-7), "Ana, Bruno, Magno, Carla",
          "Meta: caso entra validado, com prazo calculado e fila ordenada.", ""),
         ("refinamento", d(-5), "Ana, Magno",
          "Critério de aceite do score: todo ponto do score tem motivo em texto.",
          "Faltava exemplo de documento divergente; criado caso fictício."),
         ("diaria", d(-1), "Bruno, Magno, Diego, Carla",
          "Priorizar casos com prazo vencendo antes de casos novos.",
          "API externa lenta no fim da tarde; log passou a medir duração."),
         ("revisao", d(6), "Ana, Magno, Bruno",
          "Revisar TMO e retrabalho da semana com a operação.", ""),
         ("retrospectiva", d(7), "Bruno, equipe",
          "Registrar o que travou a fila e uma melhoria por sprint.", "")])

    demandas = [
        # tipo, titulo, descricao, aceite, status, prioridade, pontos, resp, sprint, prazo
        ("historia", "Como analista, quero a fila ordenada por risco e prazo",
         "Score explicável com motivos, para atacar primeiro o caso certo.",
         "Fila ordenada pelo score e cada caso mostra os motivos.",
         "fazendo", "alta", 5, 1, 1, d(3)),
        ("tarefa", "Modelar banco relacional da operação",
         "Casos, auditoria, logs, cerimônias e rastreabilidade com FK.",
         "Schema revisado e consultas de relatório executando.",
         "concluido", "alta", 3, 4, 1, d(-4)),
        ("incidente", "API externa de validação retornando erro 500",
         "Consulta de empresa falha em horário de pico.",
         "Erro tratado, log gravado e caso segue como pendente de revalidação.",
         "fazendo", "critica", 5, 4, 1, d(1)),
        ("historia", "Como gestor, quero TMO, gargalo e retrabalho no painel",
         "Indicadores calculados em SQL sobre a auditoria.",
         "Números batem com as consultas do banco.",
         "revisao", "media", 3, 1, 1, d(2)),
        ("tarefa", "Documentar requisitos, regras e fluxo da operação",
         "RF, RNF, regras de negócio, critérios de aceite e arquitetura.",
         "Documento revisado com a operação.",
         "a_fazer", "media", 2, 1, 1, d(5)),
        ("melhoria", "Classificação automática sugerir a próxima ação",
         "JSON estruturado validado, com revisão humana e feedback.",
         "Sugestão aparece com motivos; pessoa confirma ou corrige.",
         "backlog", "baixa", 8, 4, 2, d(15)),
        ("historia", "Como equipe, quero quadro de trabalho arrastável",
         "Backlog, a fazer, fazendo, revisão e concluído.",
         "Mover card atualiza status e grava auditoria.",
         "fazendo", "alta", 5, 5, 1, d(4)),
        ("tarefa", "Mapear riscos e dependências da entrega",
         "Probabilidade, impacto, mitigação e bloqueios visíveis.",
         "Riscos registrados com dono e mitigação.",
         "a_fazer", "alta", 2, 3, 1, d(6)),
    ]
    conn.executemany(
        """INSERT INTO demandas (projeto_id,tipo,titulo,descricao,criterio_aceite,
           status,prioridade,pontos,responsavel_id,sprint_id,prazo,criado_em,concluido_em)
           VALUES (1,?,?,?,?,?,?,?,?,?,?,?,?)""",
        [(t, ti, de, c, s, p, pts, r, sp, pr, h(72),
          h(30) if s == "concluido" else None)
         for (t, ti, de, c, s, p, pts, r, sp, pr) in demandas])
    conn.executemany("INSERT INTO dependencias VALUES (?,?)", [(4, 2), (6, 7), (3, 2)])
    conn.executemany(
        "INSERT INTO riscos (projeto_id,descricao,probabilidade,impacto,mitigacao)"
        " VALUES (1,?,?,?,?)",
        [("API externa fora do ar atrasa a validação", "media", "alto",
          "Timeout, log da chamada, caso pendente de revalidação e aviso na tela"),
         ("Requisito muda no meio da sprint", "alta", "medio",
          "Refinamento semanal e versionamento do requisito com motivo"),
         ("Fila concentra em um analista só", "media", "alto",
          "Distribuição por habilidade e carga, com limite de WIP por pessoa")])

    requisitos = [
        ("RF01", "funcional", "Receber caso de validação e conferir a empresa em API pública",
         "Empresa baixada/inativa não entra na fila; rejeição fica auditada"),
        ("RF02", "funcional", "Calcular prazo em dias úteis descontando feriados nacionais",
         "Urgente 2 dias úteis, média 5, baixa 10"),
        ("RF03", "funcional", "Classificar caso e sugerir próxima ação em JSON validado",
         "Fora do contrato, cai para regras e a origem fica registrada"),
        ("RF04", "funcional", "Ordenar a fila por score explicável de risco e prazo",
         "Todo ponto do score tem motivo em texto; pessoa decide"),
        ("RF05", "funcional", "Distribuir caso por habilidade e carga, respeitando WIP",
         "Quem estourou o limite não recebe caso novo"),
        ("RF06", "funcional", "Registrar decisão humana e comparar com a sugestão",
         "Feedback alimenta o indicador de qualidade da sugestão"),
        ("RF07", "funcional", "Quadro de trabalho com história, tarefa, incidente e melhoria",
         "Mover card grava auditoria de quem mudou e quando"),
        ("RF08", "funcional", "Registrar cerimônias da sprint com decisão e impedimento",
         "Planejamento, refinamento, diária, revisão e retrospectiva"),
        ("RNF01", "nao_funcional", "Página responsiva, tema escuro, legível no celular e no PC",
         "Sem dependências externas no backend"),
        ("RNF02", "nao_funcional", "Falha de API externa não derruba o sistema",
         "Timeout, log mascarado e caminho de fallback sempre"),
        ("RNF03", "nao_funcional", "Só dado fictício ou mascarado na demonstração",
         "CNPJ mascarado na tela e nos logs"),
        ("RNF04", "nao_funcional", "Banco relacional com integridade referencial e índices",
         "FK ativas e consultas de relatório sobre os dados reais da demo"),
    ]
    conn.executemany(
        "INSERT INTO requisitos (projeto_id,codigo,tipo,descricao,regra_negocio)"
        " VALUES (1,?,?,?,?)", requisitos)
    conn.executemany(
        "INSERT INTO requisito_versoes (requisito_id,versao,descricao,regra_negocio,motivo)"
        " VALUES (?,?,?,?,?)",
        [(i + 1, 1, r[2], r[3], "Versão inicial levantada com a operação")
         for i, r in enumerate(requisitos)])
    # RF04 mudou depois do refinamento: versão 2 sem apagar a 1.
    conn.execute("UPDATE requisitos SET versao_atual=2 WHERE codigo='RF04'")
    conn.execute(
        "INSERT INTO requisito_versoes (requisito_id,versao,descricao,regra_negocio,motivo)"
        " VALUES (4,2,?,?,?)",
        ("Ordenar a fila por score explicável de risco, prazo e carga",
         "Motivo em texto por ponto; carga do responsável entra no cálculo",
         "Refinamento: fila concentrava em um analista só"))
    conn.executemany(
        "INSERT INTO rastreabilidade (requisito_id,demanda_id,teste,entrega,status)"
        " VALUES (?,?,?,?,?)",
        [(1, 3, "test_caso_empresa_baixada_e_rejeitado", "Fila de validação", "testado"),
         (2, 1, "test_sla_pula_fim_de_semana_e_feriado", "Prazo no card do caso", "testado"),
         (3, 6, "test_contrato_json_classificacao", "Sugestão com próxima ação", "em_andamento"),
         (4, 1, "test_score_explicavel_tem_motivos", "Fila atacar primeiro", "testado"),
         (5, 7, "test_distribuicao_respeita_wip", "Distribuição automática", "testado"),
         (6, 4, "test_decisao_humana_registra_feedback", "Indicador de concordância", "testado"),
         (7, 7, "test_criar_e_mover_demanda", "Quadro de trabalho", "entregue"),
         (8, 5, "test_cerimonias_registradas_na_sprint", "Sprint com cerimônias", "testado"),
         (12, 2, "test_queries_sql_executam", "Relatórios do gestor", "entregue")])

    conn.executemany(
        "INSERT INTO componentes_arquitetura (camada,nome,descricao,onde_aparece)"
        " VALUES (?,?,?,?)",
        [("estrategia", "Prazo e qualidade sem perder o cliente",
          "Validar rápido sem aprovar cadastro errado: risco e SLA visíveis.",
          "Indicadores no topo da tela"),
         ("processo", "Fila de validação com decisão humana",
          "Caso entra, é conferido, pontuado, distribuído e decidido por pessoa.",
          "Seção Fila de validação + tabela casos_validacao"),
         ("processo", "Entrega em sprints com cerimônias registradas",
          "Planejamento, refinamento, diária, revisão e retrospectiva com decisão.",
          "Seção Sprints e cerimônias + tabela cerimonias"),
         ("dados", "Modelo relacional da operação",
          "Casos, demandas, auditoria, logs, requisitos e rastreabilidade.",
          "database/schema.sql + database/queries.sql"),
         ("aplicacao", "Painel web e API REST própria",
          "Tela consome JSON do backend; relatórios calculados em SQL.",
          "static/ + rotas /api/* em app.py"),
         ("aplicacao", "Classificação automática com contrato JSON",
          "Sugere categoria, urgência e próxima ação; fora do contrato, regras assumem.",
          "Função classificar() em app.py + tabela decisoes"),
         ("tecnologia", "Integração com API pública de dados cadastrais",
          "Empresa e feriados conferidos fora, com timeout, log e fallback.",
          "BrasilAPI via http_json() + tabela logs_integracao"),
         ("tecnologia", "Python padrão e SQLite",
          "Roda sem instalar nada; mesmo desenho troca o banco em produção.",
          "app.py + painel.db")])

    _seed_casos(conn, hoje, agora)
    for dem_id, de, para, quem, quando in [
            (2, None, "backlog", "Ana Negócio", h(96)), (2, "backlog", "fazendo", "Carla Dev", h(80)),
            (2, "fazendo", "concluido", "Carla Dev", h(30)),
            (1, None, "backlog", "Ana Negócio", h(72)), (1, "backlog", "fazendo", "Magno de Oliveira", h(50)),
            (3, None, "backlog", "Magno de Oliveira", h(60)),
            (3, "backlog", "fazendo", "Carla Dev", h(20)),
            (4, None, "backlog", "Ana Negócio", h(70)),
            (4, "backlog", "fazendo", "Magno de Oliveira", h(40)),
            (4, "fazendo", "revisao", "Magno de Oliveira", h(6))]:
        conn.execute(
            "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por,alterado_em)"
            " VALUES (?,?,?,?,?)", (dem_id, de, para, quem, quando))


def _seed_casos(conn, hoje, agora):
    """Casos fictícios: nenhum CNPJ/documento real de pessoa."""
    d = lambda dias: (hoje + timedelta(days=dias)).isoformat()          # noqa: E731
    h = lambda horas: (agora - timedelta(hours=horas)).strftime("%Y-%m-%d %H:%M:%S")  # noqa: E731
    empresas = [
        ("11222333000181", "Comércio Exemplo Alfa LTDA", "ATIVA", "João Pessoa", "PB"),
        ("44555666000177", "Serviços Modelo Beta ME", "ATIVA", "Campina Grande", "PB"),
        ("77888999000155", "Distribuidora Fictícia Gama SA", "BAIXADA", "Recife", "PE"),
        ("10203040000166", "Oficina Amostra Delta LTDA", "ATIVA", "Natal", "RN"),
    ]
    conn.executemany(
        "INSERT INTO clientes (cnpj,razao_social,situacao_cadastral,municipio,uf)"
        " VALUES (?,?,?,?,?)", empresas)
    # titulo, cliente, descricao, categoria, urgencia, acao, motivos, score,
    # divergente, tentativas, sla, prazo_dias, resp, status, iniciado_h, concluido_h, retrabalho
    casos = [
        ("Validar cadastro — Comércio Exemplo Alfa", 1,
         "Cadastro novo com documento divergente do nome informado, cliente aguardando liberação urgente.",
         "Validação", "Alta", "conferir_documento",
         ["urgência Alta (+35)", "documento divergente (+25)", "prazo vence hoje (+20)"],
         80, 1, 3, 2, 0, 1, "fazendo", 26, None, 0),
        ("Validar cadastro — Serviços Modelo Beta", 2,
         "Empresa ativa, endereço confere, falta confirmar responsável legal.",
         "Validação", "Média", "aguardar_cliente",
         ["urgência Média (+20)", "tentativas repetidas: 2 (+8)"],
         28, 0, 2, 5, 3, 5, "a_fazer", 10, None, 0),
        ("Cadastro rejeitado — Distribuidora Fictícia Gama", 3,
         "Empresa baixada na consulta cadastral; cadastro não entra na fila.",
         "Validação", "Alta", "rejeitar",
         ["empresa baixada/inativa (+40)", "urgência Alta (+35)"],
         75, 0, 1, 2, 1, 1, "concluido", 30, 29, 0),
        ("Validar cadastro — Oficina Amostra Delta", 4,
         "Cadastro aprovado após correção de endereço pedida ao cliente.",
         "Validação", "Média", "aprovar",
         ["urgência Média (+20)", "retrabalho anterior (+10)"],
         30, 0, 2, 5, -1, 5, "concluido", 50, 44, 1),
        ("Dúvida de cadastro — Comércio Exemplo Alfa", 1,
         "Como corrigir o nome fantasia depois da validação?",
         "Dúvida", "Baixa", "aguardar_cliente",
         ["urgência Baixa (+8)"],
         8, 0, 1, 10, 8, 1, "backlog", 5, None, 0),
    ]
    for (titulo, cli, desc, cat, urg, acao, motivos, score, div, tent,
         sla, prazo_dias, resp, status, ini_h, fim_h, retrab) in casos:
        cur = conn.execute(
            """INSERT INTO demandas (projeto_id,sprint_id,responsavel_id,tipo,titulo,
               descricao,criterio_aceite,status,prioridade,pontos,prazo,criado_em,concluido_em)
               VALUES (1,1,?,'tarefa',?,?,?,?,'alta',3,?,?,?)""",
            (resp, titulo, desc, "Decisão registrada com motivo.", status,
             d(prazo_dias), h(ini_h), h(fim_h) if fim_h else None))
        dem_id = cur.lastrowid
        cur = conn.execute(
            """INSERT INTO casos_validacao (demanda_id,cliente_id,descricao,categoria,
               urgencia,origem_classificacao,proxima_acao,motivos,score,
               documento_divergente,tentativas,sla_dias_uteis,prazo,retrabalho,
               iniciado_em,concluido_em)
               VALUES (?,?,?, ?,?,'regras',?,?,?,?,?,?,?,?,?,?)""",
            (dem_id, cli, desc, cat, urg, acao, json.dumps(motivos, ensure_ascii=False),
             score, div, tent, sla, d(prazo_dias), retrab, h(ini_h),
             h(fim_h) if fim_h else None))
        conn.execute(
            "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por,alterado_em)"
            " VALUES (?,NULL,'backlog','sistema',?)", (dem_id, h(ini_h)))
        if status != "backlog":
            conn.execute(
                "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por,alterado_em)"
                " VALUES (?,'backlog',?,'Magno de Oliveira',?)", (dem_id, status, h(max(ini_h - 2, 1))))
        if fim_h:
            conn.execute(
                "INSERT INTO decisoes (caso_id,sugestao,decisao_humana,concordou,analista,observacao,criado_em)"
                " VALUES (?,?,?,?,?,?,?)",
                (cur.lastrowid, acao, acao if acao in ACOES and acao in
                 ("aprovar", "rejeitar", "pedir_correcao") else "aprovar",
                 1, "Magno de Oliveira", "Decisão de demonstração.", h(fim_h)))


# ------------------------------------------------------------- integração
def mascarar(texto):
    """CNPJ/documento nunca aparece inteiro em log nem na tela."""
    if not texto:
        return texto
    return re.sub(r"\d{7,}", lambda m: m.group(0)[:2] + "***" + m.group(0)[-2:], str(texto))


def http_json(conn, servico, url, payload=None, headers=None, timeout=8):
    """Chama API externa e sempre grava log mascarado. Retorna (status, dados).
    Falha de rede vira status 0: rastreável, sem derrubar o sistema."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json", "User-Agent": "painel-alto-fluxo/1.0",
        **(headers or {})})
    inicio = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body, status = resp.read().decode("utf-8", "ignore"), resp.status
    except urllib.error.HTTPError as exc:
        body, status = exc.read().decode("utf-8", "ignore"), exc.code
    except Exception as exc:  # timeout, DNS, rede fora
        body, status = f"{type(exc).__name__}: {exc}", 0
    conn.execute(
        "INSERT INTO logs_integracao (servico,url,status_http,duracao_ms,payload,resposta)"
        " VALUES (?,?,?,?,?,?)",
        (servico, mascarar(url), status, int((time.monotonic() - inicio) * 1000),
         mascarar(json.dumps(payload, ensure_ascii=False)) if payload else None,
         mascarar(body)[:2000]))
    try:
        return status, json.loads(body)
    except Exception:
        return status, None


def validar_empresa(conn, cnpj):
    """BrasilAPI confere a empresa. Retorna (cliente, erro, indisponivel).
    API fora do ar não rejeita ninguém: caso entra pendente de revalidação."""
    cnpj = re.sub(r"\D", "", cnpj or "")
    if len(cnpj) != 14:
        return None, "CNPJ deve ter 14 dígitos", False
    status, dados = http_json(conn, "brasilapi-cnpj", f"{BRASILAPI}/cnpj/v1/{cnpj}")
    if status == 0 or status >= 500:
        return ({"cnpj": cnpj, "razao_social": "Empresa aguardando revalidação",
                 "situacao_cadastral": "DESCONHECIDA", "municipio": None, "uf": None},
                None, True)
    if status != 200 or not dados:
        return None, "Empresa não encontrada na consulta cadastral", False
    situacao = (dados.get("descricao_situacao_cadastral") or "DESCONHECIDA").upper()
    return ({"cnpj": cnpj, "razao_social": dados.get("razao_social", ""),
             "situacao_cadastral": situacao, "municipio": dados.get("municipio"),
             "uf": dados.get("uf")}, None, False)


def feriados_nacionais(conn, ano):
    status, dados = http_json(conn, "brasilapi-feriados", f"{BRASILAPI}/feriados/v1/{ano}")
    if status == 200 and dados:
        return {date.fromisoformat(f["date"]) for f in dados}
    return set()  # API caiu: log gravado, SLA segue só com fim de semana


def somar_dias_uteis(inicio, dias, feriados):
    """Prazo real: pula sábado, domingo e feriado nacional."""
    atual, restantes = inicio, dias
    while restantes > 0:
        atual += timedelta(days=1)
        if atual.weekday() < 5 and atual not in feriados:
            restantes -= 1
    return atual


# ------------------------------------------------------- classificação IA
def classificar_regras(descricao, documento_divergente=False):
    texto = (descricao or "").lower()
    if any(p in texto for p in ["erro", "bug", "quebrou", "falha", "não funciona", "caiu"]):
        categoria = "Bug"
    elif any(p in texto for p in ["como ", "dúvida", "duvida", "?"]):
        categoria = "Dúvida"
    elif any(p in texto for p in ["cadastro", "documento", "validar", "validação", "empresa"]):
        categoria = "Validação"
    else:
        categoria = "Melhoria"
    if any(p in texto for p in ["urgente", "parado", "produção", "crítico", "critico",
                                "aguardando liberação"]):
        urgencia = "Alta"
    elif any(p in texto for p in ["quando puder", "sem pressa"]):
        urgencia = "Baixa"
    else:
        urgencia = "Média"
    if documento_divergente:
        acao = "conferir_documento"
    elif categoria == "Dúvida":
        acao = "aguardar_cliente"
    elif categoria == "Bug":
        acao = "pedir_correcao"
    else:
        acao = "aprovar"
    return {"categoria": categoria, "urgencia": urgencia, "proxima_acao": acao,
            "motivos": [f"categoria {categoria} pelo conteúdo do caso",
                        f"urgência {urgencia} pelos sinais do texto"]}


def validar_classificacao(obj):
    """Contrato da IA: JSON estruturado completo, ou nada."""
    return (isinstance(obj, dict)
            and obj.get("categoria") in CATEGORIAS
            and obj.get("urgencia") in URGENCIAS
            and obj.get("proxima_acao") in ACOES
            and isinstance(obj.get("motivos"), list)
            and all(isinstance(m, str) for m in obj["motivos"]))


def classificar(conn, descricao, documento_divergente=False):
    """Gemini quando há chave; resposta fora do contrato cai para regras.
    A origem sempre volta junto e fica gravada no caso."""
    chave = os.environ.get("GEMINI_API_KEY")
    if chave:
        prompt = ("Classifique o caso de uma fila de validação e responda SOMENTE JSON "
                  '{"categoria":"Bug|Melhoria|Dúvida|Validação",'
                  '"urgencia":"Alta|Média|Baixa",'
                  '"proxima_acao":"aprovar|rejeitar|pedir_correcao|revalidar_empresa|'
                  'conferir_documento|aguardar_cliente","motivos":["..."]}: ' + descricao)
        status, dados = http_json(
            conn, "gemini",
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash:generateContent",
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"responseMimeType": "application/json"}},
            {"x-goog-api-key": chave})
        try:
            texto = dados["candidates"][0]["content"]["parts"][0]["text"]
            obj = json.loads(texto)
            if validar_classificacao(obj):
                return obj, "gemini"
        except Exception:
            pass
    return classificar_regras(descricao, documento_divergente), "regras"


def calcular_score(urgencia, situacao, documento_divergente, tentativas,
                   prazo, hoje, carga_responsavel=0, duplicados=0):
    """Score 0-100 com motivo por ponto: fila ordenada sem caixa-preta."""
    pontos, motivos = 0, []
    base = {"Alta": 35, "Média": 20, "Baixa": 8}[urgencia]
    pontos += base
    motivos.append(f"urgência {urgencia} (+{base})")
    if situacao not in ("ATIVA",):
        pontos += 40
        motivos.append(f"empresa {situacao.lower()} (+40)")
    if documento_divergente:
        pontos += 25
        motivos.append("documento divergente (+25)")
    if tentativas > 1:
        extra = min(16, (tentativas - 1) * 8)
        pontos += extra
        motivos.append(f"tentativas repetidas: {tentativas} (+{extra})")
    if duplicados:
        extra = min(15, duplicados * 5)
        pontos += extra
        motivos.append(f"casos abertos da mesma empresa: {duplicados} (+{extra})")
    dias = (prazo - hoje).days
    if dias < 0:
        pontos += 25
        motivos.append(f"prazo vencido há {-dias} dia(s) (+25)")
    elif dias == 0:
        pontos += 20
        motivos.append("prazo vence hoje (+20)")
    elif dias == 1:
        pontos += 12
        motivos.append("prazo vence amanhã (+12)")
    if carga_responsavel >= 4:
        pontos += 10
        motivos.append(f"responsável com {carga_responsavel} casos abertos (+10)")
    return min(100, pontos), motivos


def escolher_responsavel(conn, categoria):
    """Distribui por habilidade e menor carga, respeitando o limite WIP."""
    habilidade = {"Validação": "validacao", "Bug": "integracao"}.get(categoria, "documental")
    candidatos = linhas(conn, """
        SELECT u.id, u.nome, u.habilidade, u.limite_wip, COUNT(d.id) AS abertas
        FROM usuarios u
        LEFT JOIN demandas d ON d.responsavel_id = u.id AND d.status <> 'concluido'
        WHERE u.papel IN ('analista','desenvolvedor')
        GROUP BY u.id HAVING COUNT(d.id) < u.limite_wip
        ORDER BY (u.habilidade = ?) DESC, abertas ASC""", (habilidade,))
    return candidatos[0] if candidatos else None


def _registrar_historico(conn, demanda_id, de, para, quem):
    conn.execute(
        "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por)"
        " VALUES (?,?,?,?)", (demanda_id, de, para, quem))


def abrir_caso(conn, dados, quem="web"):
    """Fluxo inteiro: idempotência -> empresa -> classificação -> SLA ->
    score -> distribuição -> auditoria. Retorna (resultado, http_status)."""
    chave = (dados.get("chave_idempotencia") or "").strip() or None
    if chave:
        existente = conn.execute(
            "SELECT id, demanda_id FROM casos_validacao WHERE chave_idempotencia=?",
            (chave,)).fetchone()
        if existente:
            return ({"ok": True, "duplicado": True, "caso_id": existente[0],
                     "demanda_id": existente[1],
                     "mensagem": "Mesma chave de idempotência: caso já existia, nada duplicou."},
                    200)
    descricao = (dados.get("descricao") or "").strip()
    if not descricao:
        return {"ok": False, "erro": "descrição do caso é obrigatória"}, 400
    cliente, erro, indisponivel = validar_empresa(conn, dados.get("cnpj", ""))
    if erro:
        conn.commit()  # log da integração fica mesmo na rejeição
        return {"ok": False, "erro": erro}, 422
    conn.execute(
        """INSERT INTO clientes (cnpj,razao_social,situacao_cadastral,municipio,uf)
           VALUES (?,?,?,?,?)
           ON CONFLICT(cnpj) DO UPDATE SET razao_social=excluded.razao_social,
             situacao_cadastral=excluded.situacao_cadastral""",
        (cliente["cnpj"], cliente["razao_social"], cliente["situacao_cadastral"],
         cliente["municipio"], cliente["uf"]))
    cliente_id = conn.execute("SELECT id FROM clientes WHERE cnpj=?",
                              (cliente["cnpj"],)).fetchone()[0]
    divergente = bool(dados.get("documento_divergente"))
    classe, origem = classificar(conn, descricao, divergente)
    if indisponivel:
        classe = {**classe, "proxima_acao": "revalidar_empresa"}
    rejeitado = cliente["situacao_cadastral"] not in ("ATIVA", "DESCONHECIDA")
    if rejeitado:
        classe = {**classe, "proxima_acao": "rejeitar"}
    hoje = date.today()
    sla = SLA_DIAS_UTEIS[classe["urgencia"]]
    feriados = feriados_nacionais(conn, hoje.year) | feriados_nacionais(conn, hoje.year + 1)
    prazo = somar_dias_uteis(hoje, sla, feriados)
    duplicados = conn.execute(
        """SELECT COUNT(*) FROM casos_validacao c JOIN demandas d ON d.id=c.demanda_id
           WHERE c.cliente_id=? AND c.concluido_em IS NULL""", (cliente_id,)).fetchone()[0]
    responsavel = None if rejeitado else escolher_responsavel(conn, classe["categoria"])
    score, motivos = calcular_score(
        classe["urgencia"], cliente["situacao_cadastral"], divergente,
        int(dados.get("tentativas") or 1), prazo, hoje,
        responsavel["abertas"] if responsavel else 0, duplicados)
    motivos = motivos + classe.get("motivos", [])
    status = "concluido" if rejeitado else "a_fazer"
    cur = conn.execute(
        """INSERT INTO demandas (projeto_id,sprint_id,responsavel_id,tipo,titulo,descricao,
           criterio_aceite,status,prioridade,pontos,prazo,concluido_em)
           VALUES (1,1,?,'tarefa',?,?,?,?,?,3,?,?)""",
        (responsavel["id"] if responsavel else None,
         f"Validar cadastro — {cliente['razao_social'] or 'empresa'}", descricao,
         "Decisão registrada com motivo.", status,
         {"Alta": "alta", "Média": "media", "Baixa": "baixa"}[classe["urgencia"]],
         prazo.isoformat(), datetime.now().strftime("%Y-%m-%d %H:%M:%S") if rejeitado else None))
    demanda_id = cur.lastrowid
    cur = conn.execute(
        """INSERT INTO casos_validacao (demanda_id,cliente_id,descricao,categoria,urgencia,
           origem_classificacao,proxima_acao,motivos,score,documento_divergente,tentativas,
           sla_dias_uteis,prazo,chave_idempotencia,concluido_em)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (demanda_id, cliente_id, descricao, classe["categoria"], classe["urgencia"],
         origem, classe["proxima_acao"], json.dumps(motivos, ensure_ascii=False), score,
         int(divergente), int(dados.get("tentativas") or 1), sla, prazo.isoformat(), chave,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S") if rejeitado else None))
    _registrar_historico(conn, demanda_id, None, status, quem)
    conn.commit()
    return ({"ok": not rejeitado, "caso_id": cur.lastrowid, "demanda_id": demanda_id,
             "empresa": cliente["razao_social"],
             "situacao_cadastral": cliente["situacao_cadastral"],
             "categoria": classe["categoria"], "urgencia": classe["urgencia"],
             "origem_classificacao": origem, "proxima_acao": classe["proxima_acao"],
             "score": score, "motivos": motivos, "prazo": prazo.isoformat(),
             "sla_dias_uteis": sla,
             "responsavel": responsavel["nome"] if responsavel else None,
             "aviso": ("Empresa não ativa: caso rejeitado e auditado." if rejeitado else
                       "API cadastral indisponível: caso pendente de revalidação."
                       if indisponivel else None)},
            422 if rejeitado else 201)


def decidir_caso(conn, caso_id, dados):
    """Revisão humana: decisão vira feedback, move o quadro e fecha o TMO."""
    caso = conn.execute(
        "SELECT c.*, d.status FROM casos_validacao c JOIN demandas d ON d.id=c.demanda_id"
        " WHERE c.id=?", (caso_id,)).fetchone()
    if not caso:
        return {"ok": False, "erro": "caso não encontrado"}, 404
    decisao = dados.get("decisao")
    if decisao not in ("aprovar", "rejeitar", "pedir_correcao"):
        return {"ok": False, "erro": "decisão inválida"}, 400
    concordou = int(caso["proxima_acao"] == decisao)
    conn.execute(
        "INSERT INTO decisoes (caso_id,sugestao,decisao_humana,concordou,analista,observacao)"
        " VALUES (?,?,?,?,?,?)",
        (caso_id, caso["proxima_acao"], decisao, concordou,
         dados.get("analista") or "Magno de Oliveira", dados.get("observacao", "")))
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if decisao == "pedir_correcao":
        novo_status = "a_fazer"
        conn.execute("UPDATE casos_validacao SET retrabalho=retrabalho+1 WHERE id=?", (caso_id,))
    else:
        novo_status = "concluido"
        conn.execute("UPDATE casos_validacao SET concluido_em=? WHERE id=?", (agora, caso_id))
    conn.execute(
        "UPDATE demandas SET status=?, concluido_em=? WHERE id=?",
        (novo_status, agora if novo_status == "concluido" else None, caso["demanda_id"]))
    _registrar_historico(conn, caso["demanda_id"], caso["status"], novo_status,
                         dados.get("analista") or "Magno de Oliveira")
    conn.commit()
    return ({"ok": True, "caso_id": caso_id, "decisao": decisao,
             "concordou_com_sugestao": bool(concordou), "status": novo_status}, 200)


def mover_demanda(conn, demanda_id, novo_status, quem="web"):
    if novo_status not in COLUNAS:
        return {"ok": False, "erro": "status inválido"}, 400
    atual = conn.execute("SELECT status FROM demandas WHERE id=?", (demanda_id,)).fetchone()
    if not atual:
        return {"ok": False, "erro": "demanda não encontrada"}, 404
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE demandas SET status=?, concluido_em=? WHERE id=?",
                 (novo_status, agora if novo_status == "concluido" else None, demanda_id))
    if COLUNAS.index(novo_status) < COLUNAS.index(atual[0]):
        conn.execute("UPDATE casos_validacao SET retrabalho=retrabalho+1 WHERE demanda_id=?",
                     (demanda_id,))
    _registrar_historico(conn, demanda_id, atual[0], novo_status, quem)
    conn.commit()
    return {"ok": True, "de": atual[0], "para": novo_status}, 200


# ------------------------------------------------------------ relatórios
def dashboard(conn):
    sprint = linhas(conn, """SELECT COUNT(*) total,
        SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) concluidas,
        s.nome, s.meta, s.inicio, s.fim
        FROM demandas d JOIN sprints s ON s.id=d.sprint_id
        WHERE s.status='ativa' GROUP BY s.id""")
    sprint = sprint[0] if sprint else {"total": 0, "concluidas": 0}
    total = sprint["total"] or 0
    casos = linhas(conn, """SELECT
        SUM(CASE WHEN c.concluido_em IS NULL THEN 1 ELSE 0 END) abertos,
        SUM(CASE WHEN c.concluido_em IS NULL AND c.prazo < date('now') THEN 1 ELSE 0 END) vencidos,
        SUM(CASE WHEN c.concluido_em IS NULL AND c.prazo = date('now') THEN 1 ELSE 0 END) vencem_hoje,
        ROUND(AVG(CASE WHEN c.concluido_em IS NOT NULL
              THEN (julianday(c.concluido_em)-julianday(c.iniciado_em))*24*60 END),1) tmo_minutos,
        COALESCE(SUM(c.retrabalho),0) retrabalhos
        FROM casos_validacao c""")[0]
    concordancia = linhas(conn, """SELECT COUNT(*) decisoes,
        ROUND(100.0*SUM(concordou)/MAX(COUNT(*),1),1) pct FROM decisoes""")[0]
    return {
        "sprint_ativa": {**sprint, "percentual":
                         round(100 * (sprint["concluidas"] or 0) / total, 1) if total else 0},
        "incidentes_criticos_abertos": conn.execute(
            "SELECT COUNT(*) FROM demandas WHERE tipo='incidente'"
            " AND prioridade='critica' AND status<>'concluido'").fetchone()[0],
        "bloqueadas": linhas(conn, """SELECT d.titulo FROM demandas d WHERE EXISTS (
            SELECT 1 FROM dependencias dep JOIN demandas b ON b.id=dep.depende_de_id
            WHERE dep.demanda_id=d.id AND b.status<>'concluido')"""),
        "casos": casos,
        "concordancia_sugestao": concordancia,
        "carga_equipe": linhas(conn, """SELECT u.nome, u.habilidade, u.limite_wip,
            COUNT(d.id) demandas, COALESCE(SUM(d.pontos),0) pontos
            FROM usuarios u LEFT JOIN demandas d
              ON d.responsavel_id=u.id AND d.status<>'concluido'
            GROUP BY u.id ORDER BY demandas DESC"""),
        "por_status": linhas(conn, "SELECT status, COUNT(*) total, SUM(pontos) pontos"
                                   " FROM demandas GROUP BY status"),
    }


def fila_validacao(conn):
    casos = linhas(conn, """SELECT c.id caso_id, c.demanda_id, c.descricao, c.categoria,
        c.urgencia, c.origem_classificacao, c.proxima_acao, c.motivos, c.score,
        c.documento_divergente, c.tentativas, c.sla_dias_uteis, c.prazo,
        c.retrabalho, c.iniciado_em, c.concluido_em,
        cl.razao_social empresa, cl.situacao_cadastral, cl.cnpj,
        d.status, u.nome responsavel
        FROM casos_validacao c
        JOIN demandas d ON d.id=c.demanda_id
        LEFT JOIN clientes cl ON cl.id=c.cliente_id
        LEFT JOIN usuarios u ON u.id=d.responsavel_id
        ORDER BY (c.concluido_em IS NOT NULL), c.score DESC, c.prazo""")
    for caso in casos:
        caso["motivos"] = json.loads(caso["motivos"] or "[]")
        caso["cnpj_mascarado"] = mascarar(caso.pop("cnpj"))
    return casos


def relatorios(conn):
    """Relatórios do gestor, todos em SQL sobre os dados da operação."""
    return {
        "tmo_por_analista": linhas(conn, """SELECT u.nome analista,
            COUNT(*) casos_concluidos,
            ROUND(AVG((julianday(c.concluido_em)-julianday(c.iniciado_em))*24*60),1) tmo_minutos,
            SUM(c.retrabalho) retrabalhos
            FROM casos_validacao c JOIN demandas d ON d.id=c.demanda_id
            LEFT JOIN usuarios u ON u.id=d.responsavel_id
            WHERE c.concluido_em IS NOT NULL GROUP BY u.nome ORDER BY tmo_minutos"""),
        "gargalo_por_etapa": linhas(conn, """SELECT h.status_para etapa,
            ROUND(AVG((julianday(COALESCE(prox.alterado_em, datetime('now')))
                       - julianday(h.alterado_em))*24),2) horas_medias,
            COUNT(*) passagens
            FROM historico_status h
            LEFT JOIN historico_status prox ON prox.demanda_id=h.demanda_id
             AND prox.id=(SELECT MIN(id) FROM historico_status
                          WHERE demanda_id=h.demanda_id AND id>h.id)
            GROUP BY h.status_para ORDER BY horas_medias DESC"""),
        "sla_estourando": linhas(conn, """SELECT c.id caso_id, cl.razao_social empresa,
            c.urgencia, c.prazo, c.score, u.nome responsavel
            FROM casos_validacao c JOIN demandas d ON d.id=c.demanda_id
            LEFT JOIN clientes cl ON cl.id=c.cliente_id
            LEFT JOIN usuarios u ON u.id=d.responsavel_id
            WHERE c.concluido_em IS NULL AND c.prazo<=date('now')
            ORDER BY c.prazo, c.score DESC"""),
        "erro_integracoes": linhas(conn, """SELECT date(criado_em) dia, servico,
            COUNT(*) chamadas,
            SUM(CASE WHEN status_http>=400 OR status_http=0 THEN 1 ELSE 0 END) erros,
            ROUND(AVG(duracao_ms),0) duracao_media_ms
            FROM logs_integracao GROUP BY date(criado_em), servico
            ORDER BY dia DESC, servico"""),
        "acima_do_wip": linhas(conn, """SELECT u.nome, COUNT(d.id) abertas, u.limite_wip
            FROM usuarios u JOIN demandas d
              ON d.responsavel_id=u.id AND d.status<>'concluido'
            GROUP BY u.id HAVING COUNT(d.id) > u.limite_wip"""),
        "reincidentes": linhas(conn, """SELECT cl.razao_social empresa FROM clientes cl
            WHERE cl.id IN (SELECT cliente_id FROM casos_validacao WHERE urgencia='Alta')
              AND cl.id NOT IN (SELECT cliente_id FROM casos_validacao
                                WHERE concluido_em IS NOT NULL)"""),
    }


def requisitos_com_rastreio(conn):
    reqs = linhas(conn, "SELECT * FROM requisitos ORDER BY codigo")
    for req in reqs:
        req["versoes"] = linhas(
            conn, "SELECT versao, descricao, regra_negocio, motivo, criado_em"
                  " FROM requisito_versoes WHERE requisito_id=? ORDER BY versao", (req["id"],))
        req["rastreio"] = linhas(
            conn, """SELECT d.titulo demanda, d.status status_demanda, t.teste,
                     t.entrega, t.status FROM rastreabilidade t
                     JOIN demandas d ON d.id=t.demanda_id WHERE t.requisito_id=?""",
            (req["id"],))
    return reqs


def sprints_com_cerimonias(conn):
    sprints = linhas(conn, """SELECT s.*, COUNT(d.id) demandas,
        SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) concluidas
        FROM sprints s LEFT JOIN demandas d ON d.sprint_id=s.id
        GROUP BY s.id ORDER BY s.inicio""")
    for sprint in sprints:
        sprint["cerimonias"] = linhas(
            conn, "SELECT * FROM cerimonias WHERE sprint_id=? ORDER BY data, id",
            (sprint["id"],))
    return sprints


def arquitetura(conn):
    ordem = ["estrategia", "processo", "dados", "aplicacao", "tecnologia"]
    componentes = linhas(conn, "SELECT * FROM componentes_arquitetura ORDER BY id")
    return [{"camada": camada,
             "componentes": [c for c in componentes if c["camada"] == camada]}
            for camada in ordem]


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _corpo(self):
        tamanho = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(tamanho) or b"{}")

    def _arquivo(self, caminho, tipo):
        body = caminho.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        rota = urlparse(self.path).path
        conn = init_db()
        try:
            if rota == "/api/demandas":
                return self._json(linhas(conn, """SELECT d.*, u.nome responsavel, s.nome sprint
                    FROM demandas d LEFT JOIN usuarios u ON u.id=d.responsavel_id
                    LEFT JOIN sprints s ON s.id=d.sprint_id ORDER BY d.id"""))
            if rota == "/api/dashboard":
                return self._json(dashboard(conn))
            if rota == "/api/casos":
                return self._json(fila_validacao(conn))
            if rota == "/api/sprints":
                return self._json(sprints_com_cerimonias(conn))
            if rota == "/api/riscos":
                return self._json(linhas(conn, "SELECT * FROM riscos ORDER BY id"))
            if rota == "/api/requisitos":
                return self._json(requisitos_com_rastreio(conn))
            if rota == "/api/relatorios":
                return self._json(relatorios(conn))
            if rota == "/api/arquitetura":
                return self._json(arquitetura(conn))
            if rota == "/api/auditoria":
                return self._json(linhas(conn, """SELECT h.*, d.titulo FROM historico_status h
                    JOIN demandas d ON d.id=h.demanda_id ORDER BY h.id DESC LIMIT 30"""))
            if rota == "/api/logs":
                return self._json(linhas(conn, "SELECT id, servico, url, status_http,"
                                               " duracao_ms, criado_em FROM logs_integracao"
                                               " ORDER BY id DESC LIMIT 30"))
            if rota in ("/", "/index.html"):
                return self._arquivo(STATIC / "index.html", "text/html; charset=utf-8")
            if rota.startswith("/static/"):
                alvo = STATIC / rota.removeprefix("/static/")
                tipos = {".css": "text/css", ".js": "text/javascript"}
                if alvo.is_file() and alvo.suffix in tipos:
                    return self._arquivo(alvo, tipos[alvo.suffix])
            return self._json({"erro": "rota não encontrada"}, 404)
        finally:
            conn.close()

    def do_POST(self):
        rota = urlparse(self.path).path
        dados = self._corpo()
        conn = init_db()
        try:
            if rota == "/api/casos":
                resultado, status = abrir_caso(conn, dados)
                return self._json(resultado, status)
            if rota.startswith("/api/casos/") and rota.endswith("/decisao"):
                resultado, status = decidir_caso(conn, int(rota.split("/")[3]), dados)
                return self._json(resultado, status)
            if rota == "/api/demandas":
                if not (dados.get("titulo") or "").strip():
                    return self._json({"erro": "título é obrigatório"}, 400)
                cur = conn.execute(
                    """INSERT INTO demandas (projeto_id,tipo,titulo,descricao,criterio_aceite,
                       prioridade,pontos,responsavel_id,sprint_id,prazo)
                       VALUES (1,?,?,?,?,?,?,?,?,?)""",
                    (dados.get("tipo", "tarefa"), dados["titulo"].strip(),
                     dados.get("descricao", ""), dados.get("criterio_aceite", ""),
                     dados.get("prioridade", "media"), int(dados.get("pontos", 1)),
                     dados.get("responsavel_id") or 1, dados.get("sprint_id") or 1,
                     dados.get("prazo") or None))
                _registrar_historico(conn, cur.lastrowid, None, "backlog", "web")
                if dados.get("requisito_id"):
                    conn.execute(
                        "INSERT OR IGNORE INTO rastreabilidade"
                        " (requisito_id,demanda_id,teste,entrega) VALUES (?,?,?,?)",
                        (int(dados["requisito_id"]), cur.lastrowid,
                         dados.get("teste", "teste a definir"), dados.get("entrega", "")))
                conn.commit()
                return self._json({"id": cur.lastrowid,
                                   "mensagem": "demanda criada no backlog"}, 201)
            if rota == "/api/cerimonias":
                cur = conn.execute(
                    "INSERT INTO cerimonias (sprint_id,tipo,data,participantes,decisao,impedimento)"
                    " VALUES (?,?,?,?,?,?)",
                    (int(dados.get("sprint_id") or 1), dados.get("tipo"),
                     dados.get("data") or date.today().isoformat(),
                     dados.get("participantes", ""), dados.get("decisao", ""),
                     dados.get("impedimento", "")))
                conn.commit()
                return self._json({"id": cur.lastrowid, "mensagem": "cerimônia registrada"}, 201)
            if rota.startswith("/api/requisitos/") and rota.endswith("/versoes"):
                req_id = int(rota.split("/")[3])
                atual = conn.execute("SELECT versao_atual FROM requisitos WHERE id=?",
                                     (req_id,)).fetchone()
                if not atual:
                    return self._json({"erro": "requisito não encontrado"}, 404)
                nova = atual[0] + 1
                conn.execute(
                    "INSERT INTO requisito_versoes (requisito_id,versao,descricao,regra_negocio,motivo)"
                    " VALUES (?,?,?,?,?)",
                    (req_id, nova, dados.get("descricao", ""),
                     dados.get("regra_negocio", ""), dados.get("motivo", "")))
                conn.execute(
                    "UPDATE requisitos SET descricao=?, regra_negocio=?, versao_atual=? WHERE id=?",
                    (dados.get("descricao", ""), dados.get("regra_negocio", ""), nova, req_id))
                conn.commit()
                return self._json({"requisito_id": req_id, "versao": nova}, 201)
            return self._json({"erro": "rota não encontrada"}, 404)
        except (sqlite3.IntegrityError, ValueError) as exc:
            return self._json({"erro": str(exc)}, 400)
        finally:
            conn.close()

    def do_PATCH(self):
        rota = urlparse(self.path).path
        if not rota.startswith("/api/demandas/"):
            return self._json({"erro": "rota não encontrada"}, 404)
        dados = self._corpo()
        conn = init_db()
        try:
            resultado, status = mover_demanda(
                conn, int(rota.rsplit("/", 1)[1]), dados.get("status"),
                dados.get("quem", "web"))
            return self._json(resultado, status)
        except ValueError:
            return self._json({"erro": "id inválido"}, 400)
        finally:
            conn.close()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", "8000"))
    init_db().close()
    print(f"Painel Alto Fluxo em http://localhost:{porta}  (Ctrl+C para parar)")
    ThreadingHTTPServer(("127.0.0.1", porta), Handler).serve_forever()
