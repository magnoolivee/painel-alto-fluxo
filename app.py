#!/usr/bin/env python3
"""Painel Alto Fluxo — expedição distribuída em dias úteis.

Problema: distribuidora que concentra pedido e expedição em cima do prazo
acaba pagando equipe em feriado e fim de semana. Este sistema consulta os
feriados nacionais numa API pública, cadastra feriado local manual e dilui
as demandas nos dias úteis respeitando capacidade, prioridade e prazo.
Alocação em feriado só como exceção aprovada por humano, com custo visível.

Só biblioteca padrão do Python. Banco SQLite (database/schema.sql).
Rodar:  python3 app.py        -> http://localhost:8000
Testar: python3 -m unittest discover tests
IA externa é opcional: GEMINI_API_KEY=... python3 app.py
"""
import json
import os
import sqlite3
import time
import urllib.error
import urllib.request
from datetime import date, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

BASE = Path(__file__).parent
DB_PATH = BASE / "painel.db"
STATIC = BASE / "static"
BRASILAPI = "https://brasilapi.com.br/api"
COLUNAS = ["backlog", "a_fazer", "fazendo", "revisao", "concluido"]
OPERACOES = {"pedido", "coleta", "separacao", "expedicao", "entrega"}
URGENCIAS = {"Alta", "Média", "Baixa"}
ACOES = {"distribuir", "antecipar", "reforcar_equipe", "pedir_prazo", "aguardar_coleta"}


def conectar(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def linhas(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def init_db(db_path=DB_PATH):
    conn = conectar(db_path)
    conn.executescript((BASE / "database" / "schema.sql").read_text(encoding="utf-8"))
    if conn.execute("SELECT COUNT(*) FROM projetos").fetchone()[0] == 0:
        _seed(conn)
    conn.commit()
    return conn


def config(conn, chave, padrao=None):
    linha = conn.execute("SELECT valor FROM configuracoes WHERE chave=?", (chave,)).fetchone()
    return linha[0] if linha else padrao


# ------------------------------------------------------------------- seed
def _seed(conn):
    hoje = date.today()
    d = lambda n: (hoje + timedelta(days=n)).isoformat()  # noqa: E731
    conn.execute("INSERT INTO projetos (nome, objetivo_negocio) VALUES (?,?)",
                 ("Expedição em Dias Úteis",
                  "Diluir pedidos e expedição nos dias úteis para não pagar "
                  "equipe em feriado nem estourar prazo de cliente."))
    conn.executemany(
        "INSERT INTO equipes (nome,habilidade,capacidade_horas_dia) VALUES (?,?,?)",
        [("Separação", "separacao", 16), ("Expedição", "expedicao", 16),
         ("Coleta e entrega", "entrega", 8)])
    conn.executemany(
        "INSERT INTO usuarios (nome,papel,email,equipe_id) VALUES (?,?,?,?)",
        [("Gestor da expedição", "operacao", "gestor@empresa.exemplo", 2),
         ("Ana Negócio", "product_owner", "ana@empresa.exemplo", None),
         ("Bruno Scrum", "scrum_master", "bruno@empresa.exemplo", None),
         ("Carla Dev", "desenvolvedor", "carla@empresa.exemplo", None)])
    conn.executemany(
        "INSERT INTO sprints (projeto_id,nome,meta,inicio,fim,status) VALUES (1,?,?,?,?,?)",
        [("Sprint 1", "Expedição da virada do ano sem hora de feriado", d(0), d(13), "ativa"),
         ("Sprint 2", "Coletas programadas por rota", d(14), d(27), "planejada")])
    conn.executemany(
        "INSERT INTO cerimonias (sprint_id,tipo,data,participantes,decisao,impedimento)"
        " VALUES (1,?,?,?,?,?)",
        [("planejamento", d(0), "Ana, Bruno, gestor",
          "Meta: nenhuma hora alocada em feriado sem aprovação registrada.", ""),
         ("refinamento", d(0), "Ana, gestor",
          "Esforço em horas por demanda; prazo é data de entrega prometida.",
          "Feriado estadual ainda não cadastrado; entra manual."),
         ("diaria", d(0), "Bruno, gestor, equipes",
          "Antecipar separação dos pedidos com prazo logo após o feriado.",
          "Coleta de um fornecedor atrasou; dependência registrada."),
         ("revisao", d(12), "Ana, gestor, Bruno",
          "Revisar horas de feriado evitadas e custo estimado com a operação.", ""),
         ("retrospectiva", d(13), "Bruno, equipes",
          "Registrar o que concentrou demanda e uma melhoria por sprint.", "")])
    conn.executemany(
        "INSERT INTO configuracoes (chave,valor,descricao) VALUES (?,?,?)",
        [("custo_hora_feriado", "50",
          "Custo estimado da hora trabalhada em feriado (valor de exemplo "
          "configurável pela operação, não é salário de ninguém)")])

    # tipo, operacao, titulo, descricao, status, prioridade, urgencia, pontos,
    # esforco_h, prazo_dias, equipe, sprint
    demandas = [
        ("historia", "pedido", "Pedidos da virada do ano separados antes do feriado",
         "Separar pedidos urgentes de clientes para não concentrar na volta do feriado.",
         "fazendo", "alta", "Alta", 5, 24, 6, 1, 1),
        ("tarefa", "expedicao", "Expedir carga programada das rotas do interior",
         "Mapa de expedição com rotas e horários, equipe completa em dia útil.",
         "a_fazer", "alta", "Alta", 5, 20, 7, 2, 1),
        ("incidente", "coleta", "Coleta atrasada trava a separação do lote",
         "Fornecedor atrasou a coleta; separação depende dessa entrada.",
         "fazendo", "critica", "Alta", 3, 6, 2, 3, 1),
        ("tarefa", "separacao", "Inventário cíclico do corredor de alto giro",
         "Contagem e ajuste de estoque sem parar a expedição.",
         "backlog", "media", "Média", 3, 16, 10, 1, 1),
        ("historia", "entrega", "Entregas prometidas para a primeira semana útil",
         "Entregar pedidos com prazo logo depois do feriado, sem hora extra.",
         "a_fazer", "alta", "Média", 5, 18, 8, 3, 1),
        ("tarefa", "pedido", "Conferir pedidos grandes antes de liberar separação",
         "Pedido grande conferido evita retrabalho na expedição.",
         "revisao", "media", "Média", 2, 8, 4, 1, 1),
        ("melhoria", "expedicao", "Mapa de expedição gerado pela distribuição automática",
         "Mapa do dia sai da alocação calculada, sem planilha manual.",
         "backlog", "baixa", "Baixa", 8, 12, 20, 2, 2),
        ("tarefa", "coleta", "Coletas programadas por rota e janela de horário",
         "Agrupar coleta por rota para diluir a semana.",
         "backlog", "media", "Baixa", 3, 10, 18, 3, 2),
    ]
    for (tipo, op, titulo, desc, status, prio, urg, pts, esforco, prazo_dias,
         equipe, sprint) in demandas:
        score, motivos = calcular_score(prio, urg, esforco, hoje + timedelta(days=prazo_dias), hoje)
        conn.execute(
            """INSERT INTO demandas (projeto_id,sprint_id,equipe_id,responsavel_id,tipo,
               operacao,titulo,descricao,criterio_aceite,status,prioridade,urgencia,
               proxima_acao,score,motivos,pontos,esforco_horas,prazo)
               VALUES (1,?,?,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (sprint, equipe, tipo, op, titulo, desc,
             "Alocado em dia útil, dentro da capacidade, ou exceção aprovada.",
             status, prio, urg, "distribuir", score,
             json.dumps(motivos, ensure_ascii=False), pts, esforco, d(prazo_dias)))
    conn.executemany("INSERT INTO dependencias VALUES (?,?)", [(1, 3), (5, 2), (7, 2)])
    conn.executemany(
        "INSERT INTO riscos (projeto_id,descricao,probabilidade,impacto,mitigacao)"
        " VALUES (1,?,?,?,?)",
        [("Demanda concentra depois do feriado e estoura a capacidade", "alta", "alto",
          "Diluir nos dias úteis anteriores e mostrar o estouro antes de acontecer"),
         ("Feriado estadual/local fora da API nacional", "media", "medio",
          "Cadastro manual de feriado local, com fonte registrada"),
         ("Coleta atrasada trava separação e expedição", "media", "alto",
          "Dependência visível no quadro e replanejamento da distribuição")])
    requisitos = [
        ("RF01", "funcional", "Consultar feriados nacionais em API pública com cache local",
         "API fora do ar usa o cache e avisa; log de cada chamada"),
        ("RF02", "funcional", "Cadastrar feriado estadual/local manualmente",
         "API pública é nacional; feriado local entra manual com fonte registrada"),
        ("RF03", "funcional", "Diluir demandas nos dias úteis respeitando capacidade e prazo",
         "Nunca aloca em feriado/fim de semana por padrão"),
        ("RF04", "funcional", "Mostrar estouro quando não couber e sugerir antecipar ou reforçar",
         "Estouro em horas, com a conta visível"),
        ("RF05", "funcional", "Alocação em feriado só como exceção aprovada por humano",
         "Exceção mostra custo estimado com parâmetro configurável"),
        ("RF06", "funcional", "Classificar urgência e tipo da demanda em JSON validado",
         "Fora do contrato, regras assumem e a origem fica registrada"),
        ("RF07", "funcional", "Quadro com história, tarefa, incidente e melhoria, prazo e dependência",
         "Mover card grava auditoria"),
        ("RF08", "funcional", "Sprints planejadas em dias úteis e cerimônias registradas",
         "Capacidade da sprint desconta feriado e fim de semana"),
        ("RNF01", "nao_funcional", "Página responsiva, tema escuro, proporcional à tela",
         "Sem dependências externas no backend"),
        ("RNF02", "nao_funcional", "Falha de API externa não derruba o sistema",
         "Timeout, cache local e log da chamada"),
        ("RNF03", "nao_funcional", "Banco relacional com FK, restrições e índices",
         "Relatórios calculados em SQL sobre os dados da operação"),
        ("RNF04", "nao_funcional", "Custo de feriado é parâmetro configurável da operação",
         "Valor de exemplo editável, nunca salário presumido de alguém"),
    ]
    conn.executemany(
        "INSERT INTO requisitos (projeto_id,codigo,tipo,descricao,regra_negocio)"
        " VALUES (1,?,?,?,?)", requisitos)
    conn.executemany(
        "INSERT INTO requisito_versoes (requisito_id,versao,descricao,regra_negocio,motivo)"
        " VALUES (?,?,?,?,?)",
        [(i + 1, 1, r[2], r[3], "Versão inicial levantada com a operação")
         for i, r in enumerate(requisitos)])
    conn.execute("UPDATE requisitos SET versao_atual=2 WHERE codigo='RF03'")
    conn.execute(
        "INSERT INTO requisito_versoes (requisito_id,versao,descricao,regra_negocio,motivo)"
        " VALUES (3,2,?,?,?)",
        ("Diluir demandas nos dias úteis respeitando capacidade, prioridade e prazo",
         "Prioridade maior aloca primeiro; estouro aparece em horas",
         "Refinamento: pedido urgente não pode ficar atrás de tarefa comum"))
    conn.executemany(
        "INSERT INTO rastreabilidade (requisito_id,demanda_id,teste,entrega,status)"
        " VALUES (?,?,?,?,?)",
        [(1, 1, "test_feriado_api_e_cache", "Calendário de feriados", "testado"),
         (2, 4, "test_feriado_manual_entra_na_conta", "Cadastro de feriado local", "testado"),
         (3, 1, "test_motor_nao_aloca_em_feriado", "Distribuição em dias úteis", "testado"),
         (4, 2, "test_estouro_quando_nao_cabe", "Alerta de estouro", "testado"),
         (5, 2, "test_excecao_feriado_com_custo", "Exceção aprovada com custo", "testado"),
         (6, 6, "test_contrato_json_classificacao", "Classificação da demanda", "testado"),
         (7, 5, "test_criar_e_mover_demanda", "Quadro de trabalho", "entregue"),
         (8, 7, "test_cerimonias_e_capacidade_sprint", "Sprint em dias úteis", "testado")])
    conn.executemany(
        "INSERT INTO componentes_arquitetura (camada,nome,descricao,onde_aparece)"
        " VALUES (?,?,?,?)",
        [("estrategia", "Não pagar feriado à toa",
          "Diluir a demanda nos dias úteis protege margem e prazo do cliente.",
          "Indicadores de economia no topo da tela"),
         ("processo", "Planejamento de expedição por capacidade",
          "Pedido, coleta, separação, expedição e entrega distribuídos por dia útil.",
          "Calendário de distribuição + tabela alocacoes"),
         ("processo", "Entrega em sprints de dias úteis",
          "Capacidade real da sprint desconta feriado; cerimônias registradas.",
          "Seção Sprints + tabela cerimonias"),
         ("dados", "Modelo relacional da operação",
          "Demandas, equipes, feriados, alocações, auditoria e logs.",
          "database/schema.sql + database/queries.sql"),
         ("aplicacao", "Painel web, API REST e motor de distribuição",
          "Motor dilui esforço por capacidade/prioridade/prazo e mostra estouro.",
          "static/ + função distribuir() em app.py"),
         ("aplicacao", "Classificação automática com contrato JSON",
          "Sugere urgência, tipo e próxima ação; pessoa revisa.",
          "Função classificar() + score com motivos"),
         ("tecnologia", "BrasilAPI de feriados com cache local",
          "Feriado nacional por requisição à BrasilAPI; estadual/local manual; fallback no cache.",
          "Tabela feriados + logs_integracao"),
         ("tecnologia", "Python padrão e SQLite",
          "Roda sem instalar nada; mesmo desenho troca o banco em produção.",
          "app.py + painel.db")])
    for dem_id, para in [(1, "fazendo"), (3, "fazendo"), (6, "revisao")]:
        conn.execute(
            "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por)"
            " VALUES (?,'backlog',?,'Gestor da expedição')", (dem_id, para))


# ------------------------------------------------------------- feriados
def http_json(conn, servico, url, payload=None, headers=None, timeout=8):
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
    except Exception as exc:
        body, status = f"{type(exc).__name__}: {exc}", 0
    conn.execute(
        "INSERT INTO logs_integracao (servico,url,status_http,duracao_ms,resposta)"
        " VALUES (?,?,?,?,?)",
        (servico, url, status, int((time.monotonic() - inicio) * 1000), body[:1000]))
    try:
        return status, json.loads(body)
    except Exception:
        return status, None


def sincronizar_feriados(conn, ano):
    """BrasilAPI -> cache local. Se a API cair, o cache continua valendo."""
    status, dados = http_json(conn, "brasilapi-feriados",
                              f"{BRASILAPI}/feriados/v1/{ano}")
    if status == 200 and dados:
        for feriado in dados:
            conn.execute(
                """INSERT INTO feriados (data,nome,tipo,fonte,ano) VALUES (?,?,?,'brasilapi',?)
                   ON CONFLICT(data) DO UPDATE SET nome=excluded.nome""",
                (feriado["date"], feriado["name"], "nacional", ano))
        conn.commit()
        return {"ok": True, "ano": ano, "feriados": len(dados), "fonte": "brasilapi"}
    conn.commit()  # log fica mesmo na falha
    cache = conn.execute("SELECT COUNT(*) FROM feriados WHERE ano=?", (ano,)).fetchone()[0]
    return {"ok": False, "ano": ano, "feriados": cache, "fonte": "cache",
            "aviso": "API de feriados indisponível; usando o cache local."}


def feriados_conhecidos(conn, inicio, fim):
    """Garante feriado do período com chamada real à BrasilAPI.
    Sincroniza o ano quando o cache está vazio ou a última sincronização
    não foi hoje; se a API cair, o cache local assume e o log mostra."""
    for ano in {inicio.year, fim.year}:
        tem = conn.execute(
            "SELECT COUNT(*) FROM feriados WHERE ano=? AND fonte='brasilapi'",
            (ano,)).fetchone()[0]
        ultima = conn.execute(
            "SELECT MAX(date(criado_em)) FROM logs_integracao"
            " WHERE servico='brasilapi-feriados' AND url LIKE ?",
            (f"%/{ano}",)).fetchone()[0]
        if not tem or ultima != date.today().isoformat():
            sincronizar_feriados(conn, ano)
    return {date.fromisoformat(r[0]): r[1] for r in conn.execute(
        "SELECT data, nome FROM feriados WHERE data BETWEEN ? AND ?",
        (inicio.isoformat(), fim.isoformat()))}


def eh_dia_util(dia, feriados):
    return dia.weekday() < 5 and dia not in feriados


def dias_uteis_entre(inicio, fim, feriados):
    dias, atual = [], inicio
    while atual <= fim:
        if eh_dia_util(atual, feriados):
            dias.append(atual)
        atual += timedelta(days=1)
    return dias


# ------------------------------------------------------- classificação IA
def classificar_regras(descricao):
    texto = (descricao or "").lower()
    if any(p in texto for p in ["pedido", "pedidos"]):
        operacao = "pedido"
    elif any(p in texto for p in ["coleta", "coletar", "fornecedor"]):
        operacao = "coleta"
    elif any(p in texto for p in ["entrega", "entregar", "cliente recebe"]):
        operacao = "entrega"
    elif any(p in texto for p in ["separar", "separação", "estoque", "inventário"]):
        operacao = "separacao"
    else:
        operacao = "expedicao"
    if any(p in texto for p in ["urgente", "atrasado", "atrasou", "crítico", "critico",
                                "parado", "prazo hoje"]):
        urgencia = "Alta"
    elif any(p in texto for p in ["quando puder", "sem pressa", "programada"]):
        urgencia = "Baixa"
    else:
        urgencia = "Média"
    acao = "antecipar" if urgencia == "Alta" else "distribuir"
    return {"operacao": operacao, "urgencia": urgencia, "proxima_acao": acao,
            "motivos": [f"operação {operacao} pelo conteúdo da demanda",
                        f"urgência {urgencia} pelos sinais do texto"]}


def validar_classificacao(obj):
    return (isinstance(obj, dict)
            and obj.get("operacao") in OPERACOES
            and obj.get("urgencia") in URGENCIAS
            and obj.get("proxima_acao") in ACOES
            and isinstance(obj.get("motivos"), list)
            and all(isinstance(m, str) for m in obj["motivos"]))


def classificar(conn, descricao):
    chave = os.environ.get("GEMINI_API_KEY")
    if chave:
        prompt = ("Classifique a demanda de uma distribuidora e responda SOMENTE JSON "
                  '{"operacao":"pedido|coleta|separacao|expedicao|entrega",'
                  '"urgencia":"Alta|Média|Baixa",'
                  '"proxima_acao":"distribuir|antecipar|reforcar_equipe|pedir_prazo|'
                  'aguardar_coleta","motivos":["..."]}: ' + descricao)
        status, dados = http_json(
            conn, "gemini",
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-2.0-flash:generateContent",
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"responseMimeType": "application/json"}},
            {"x-goog-api-key": chave})
        try:
            obj = json.loads(dados["candidates"][0]["content"]["parts"][0]["text"])
            if validar_classificacao(obj):
                return obj, "gemini"
        except Exception:
            pass
    return classificar_regras(descricao), "regras"


def calcular_score(prioridade, urgencia, esforco_horas, prazo, hoje, bloqueada=False):
    pontos, motivos = 0, []
    base = {"critica": 40, "alta": 30, "media": 18, "baixa": 8}[prioridade]
    pontos += base
    motivos.append(f"prioridade {prioridade} (+{base})")
    base_u = {"Alta": 25, "Média": 12, "Baixa": 4}[urgencia]
    pontos += base_u
    motivos.append(f"urgência {urgencia} (+{base_u})")
    dias = (prazo - hoje).days
    if dias < 0:
        pontos += 25
        motivos.append(f"prazo vencido há {-dias} dia(s) (+25)")
    elif dias <= 2:
        pontos += 20
        motivos.append(f"prazo em {dias} dia(s) (+20)")
    elif dias <= 5:
        pontos += 10
        motivos.append(f"prazo em {dias} dias (+10)")
    if esforco_horas >= 16:
        pontos += 10
        motivos.append(f"esforço grande: {esforco_horas:g}h (+10)")
    if bloqueada:
        pontos += 5
        motivos.append("bloqueada por dependência (+5)")
    return min(100, pontos), motivos


# --------------------------------------------------- motor de distribuição
def distribuir(demandas, equipes, feriados, inicio, custo_hora_feriado=50.0):
    """Dilui o esforço nos dias úteis respeitando capacidade e prazo.

    demandas: dicts com id, titulo, esforco_horas, prazo (date), score,
              equipe_id (preferida), excecao_feriado_aprovada.
    equipes:  dicts com id, nome, capacidade_horas_dia.
    feriados: dict data -> nome. Nunca aloca em feriado/fim de semana,
    exceto demanda com exceção aprovada por humano (custo calculado).
    Retorna alocações, estouro por demanda e a comparação de custo.
    """
    capacidade = {e["id"]: float(e["capacidade_horas_dia"]) for e in equipes}
    restante = {}  # (equipe_id, data) -> horas livres

    def livre(equipe_id, dia):
        return restante.get((equipe_id, dia), capacidade[equipe_id])

    alocacoes, estouros = [], []
    ordenadas = sorted(demandas, key=lambda d: (-d["score"], d["prazo"]))

    def alocar(demanda, dia, teto):
        """Aloca até `teto` horas da demanda num dia, equipe preferida primeiro."""
        feriado = dia in feriados
        ordem_equipes = sorted(
            equipes, key=lambda e: (e["id"] != demanda.get("equipe_id"),
                                    -livre(e["id"], dia)))
        feito = 0.0
        for equipe in ordem_equipes:
            if feito >= teto - 0.001:
                break
            horas = min(teto - feito, livre(equipe["id"], dia))
            if horas <= 0.001:
                continue
            restante[(equipe["id"], dia)] = livre(equipe["id"], dia) - horas
            alocacoes.append({
                "demanda_id": demanda["id"], "equipe_id": equipe["id"],
                "data": dia, "horas": round(horas, 2),
                "em_feriado": int(feriado),
                "custo_estimado": round(horas * custo_hora_feriado, 2)
                if feriado else 0.0})
            feito += horas
        return feito

    for demanda in ordenadas:
        faltam = float(demanda["esforco_horas"])
        # Diluir: espalha o esforço pelos dias úteis da janela até o prazo,
        # em vez de concentrar tudo no primeiro dia ou na véspera.
        janela = [dia for dia in dias_uteis_entre(inicio, demanda["prazo"], feriados)]
        if demanda.get("excecao_feriado_aprovada"):
            dia = inicio
            while dia <= demanda["prazo"]:
                if dia in feriados and dia not in janela:
                    janela.append(dia)
                dia += timedelta(days=1)
            janela.sort()
        if janela:
            meta_dia = faltam / len(janela)
            for dia in janela:
                if faltam <= 0.001:
                    break
                faltam -= alocar(demanda, dia, min(meta_dia, faltam))
            # segunda passada: o que não coube na meta entra onde sobrou espaço
            for dia in janela:
                if faltam <= 0.001:
                    break
                faltam -= alocar(demanda, dia, faltam)
        # Se ainda não coube, segue nos dias úteis após o prazo e o excesso
        # vira estouro visível (nunca feriado escondido).
        dia = max(demanda["prazo"], inicio) + timedelta(days=1)
        limite = dia + timedelta(days=60)
        while faltam > 0.001 and dia <= limite:
            if eh_dia_util(dia, feriados):
                faltam -= alocar(demanda, dia, faltam)
            dia += timedelta(days=1)
        atrasadas = sum(a["horas"] for a in alocacoes
                        if a["demanda_id"] == demanda["id"] and a["data"] > demanda["prazo"])
        if atrasadas > 0.001 or faltam > 0.001:
            estouros.append({
                "demanda_id": demanda["id"], "titulo": demanda["titulo"],
                "horas_apos_prazo": round(atrasadas, 1),
                "horas_sem_alocar": round(faltam, 1),
                "sugestao": "antecipar o início, reforçar a equipe ou renegociar o prazo"})
    horas_feriado = round(sum(a["horas"] for a in alocacoes if a["em_feriado"]), 1)
    custo_excecao = round(sum(a["custo_estimado"] for a in alocacoes), 2)

    # Cenário de comparação, com a conta aberta: executar tudo concentrado
    # nos últimos dias antes do prazo, ignorando feriado/fim de semana.
    # As horas que cairiam em feriado/fim de semana são as evitadas ao diluir.
    capacidade_dia = sum(capacidade.values()) or 1
    horas_evitadas = 0.0
    for demanda in ordenadas:
        faltam, dia = float(demanda["esforco_horas"]), demanda["prazo"]
        while faltam > 0.001:
            horas = min(faltam, capacidade_dia)
            if dia in feriados or dia.weekday() >= 5:
                horas_evitadas += horas
            faltam -= horas
            dia -= timedelta(days=1)
    horas_evitadas = round(horas_evitadas, 1)
    return {
        "alocacoes": alocacoes,
        "estouros": estouros,
        "horas_em_feriado": horas_feriado,
        "custo_excecao_feriado": custo_excecao,
        "comparacao": {
            "cenario": "executar concentrado nos últimos dias antes do prazo, "
                       "ignorando feriado e fim de semana",
            "horas_feriado_evitadas": horas_evitadas,
            "custo_hora_feriado": custo_hora_feriado,
            "economia_estimada": round(horas_evitadas * custo_hora_feriado, 2),
            "conta": f"{horas_evitadas:g}h evitadas x R$ {custo_hora_feriado:,.2f}/h "
                     f"= R$ {horas_evitadas * custo_hora_feriado:,.2f} (estimativa, "
                     "parâmetro configurável)"},
    }


def planejar(conn, inicio=None):
    """Roda o motor sobre as demandas abertas e grava as alocações."""
    inicio = inicio or date.today()
    demandas = linhas(conn, """SELECT d.*, EXISTS (
            SELECT 1 FROM dependencias dep JOIN demandas b ON b.id=dep.depende_de_id
            WHERE dep.demanda_id=d.id AND b.status<>'concluido') AS bloqueada
        FROM demandas d WHERE d.status<>'concluido'""")
    for demanda in demandas:
        demanda["prazo"] = date.fromisoformat(demanda["prazo"])
        demanda["score"], demanda["motivos"] = calcular_score(
            demanda["prioridade"], demanda["urgencia"], demanda["esforco_horas"],
            demanda["prazo"], inicio, bool(demanda["bloqueada"]))
    fim = max([d["prazo"] for d in demandas], default=inicio) + timedelta(days=30)
    feriados = feriados_conhecidos(conn, inicio - timedelta(days=7), fim)
    equipes = linhas(conn, "SELECT * FROM equipes ORDER BY id")
    custo = float(config(conn, "custo_hora_feriado", "50") or 50)
    resultado = distribuir(demandas, equipes, feriados, inicio, custo)
    conn.execute("DELETE FROM alocacoes")
    conn.executemany(
        "INSERT INTO alocacoes (demanda_id,equipe_id,data,horas,em_feriado,custo_estimado)"
        " VALUES (?,?,?,?,?,?)",
        [(a["demanda_id"], a["equipe_id"], a["data"].isoformat(), a["horas"],
          a["em_feriado"], a["custo_estimado"]) for a in resultado["alocacoes"]])
    for demanda in demandas:
        conn.execute("UPDATE demandas SET score=?, motivos=? WHERE id=?",
                     (demanda["score"], json.dumps(demanda["motivos"], ensure_ascii=False),
                      demanda["id"]))
    conn.commit()
    resultado["feriados"] = {d.isoformat(): nome for d, nome in sorted(feriados.items())}
    resultado["inicio"] = inicio.isoformat()
    return resultado


# ------------------------------------------------------------ relatórios
def calendario(conn, inicio, dias=14):
    """Próximos dias com tipo, capacidade e carga alocada (SQL + feriados)."""
    fim = inicio + timedelta(days=dias - 1)
    feriados = feriados_conhecidos(conn, inicio, fim)
    carga = {r["data"]: r for r in linhas(conn, """SELECT data,
        ROUND(SUM(horas),1) horas, ROUND(SUM(custo_estimado),2) custo
        FROM alocacoes GROUP BY data""")}
    capacidade = conn.execute(
        "SELECT COALESCE(SUM(capacidade_horas_dia),0) FROM equipes").fetchone()[0]
    resultado = []
    for i in range(dias):
        dia = inicio + timedelta(days=i)
        resultado.append({
            "data": dia.isoformat(),
            "dia_semana": ["seg", "ter", "qua", "qui", "sex", "sáb", "dom"][dia.weekday()],
            "tipo": ("feriado" if dia in feriados else
                     "fim_de_semana" if dia.weekday() >= 5 else "util"),
            "feriado": feriados.get(dia),
            "capacidade_horas": capacidade if eh_dia_util(dia, feriados) else 0,
            "horas_alocadas": carga.get(dia.isoformat(), {}).get("horas", 0),
            "custo_excecao": carga.get(dia.isoformat(), {}).get("custo", 0)})
    return resultado


def dashboard(conn, plano=None):
    hoje = date.today()
    plano = plano or planejar(conn, hoje)
    sprint = linhas(conn, """SELECT s.nome, s.meta, s.inicio, s.fim,
        COUNT(d.id) demandas,
        SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) concluidas
        FROM sprints s LEFT JOIN demandas d ON d.sprint_id=s.id
        WHERE s.status='ativa' GROUP BY s.id""")
    sprint = sprint[0] if sprint else {}
    if sprint:
        feriados = feriados_conhecidos(
            conn, date.fromisoformat(sprint["inicio"]), date.fromisoformat(sprint["fim"]))
        uteis = dias_uteis_entre(date.fromisoformat(sprint["inicio"]),
                                 date.fromisoformat(sprint["fim"]), feriados)
        capacidade_dia = conn.execute(
            "SELECT COALESCE(SUM(capacidade_horas_dia),0) FROM equipes").fetchone()[0]
        sprint["dias_uteis"] = len(uteis)
        sprint["capacidade_horas"] = round(len(uteis) * capacidade_dia, 1)
    log_feriados = linhas(conn, """SELECT url, status_http, duracao_ms, criado_em
        FROM logs_integracao WHERE servico='brasilapi-feriados'
        ORDER BY id DESC LIMIT 1""")
    return {
        "feriados_status": {
            "fonte": "BrasilAPI (brasilapi.com.br/api/feriados/v1/{ano})",
            "anos_consultados": sorted({hoje.year, hoje.year + 1}),
            "ultima_sincronizacao": log_feriados[0] if log_feriados else None,
            "usando_cache": bool(log_feriados and log_feriados[0]["status_http"] != 200)},
        "sprint_ativa": sprint,
        "demandas_abertas": conn.execute(
            "SELECT COUNT(*) FROM demandas WHERE status<>'concluido'").fetchone()[0],
        "incidentes_criticos_abertos": conn.execute(
            "SELECT COUNT(*) FROM demandas WHERE tipo='incidente'"
            " AND prioridade='critica' AND status<>'concluido'").fetchone()[0],
        "bloqueadas": linhas(conn, """SELECT d.titulo FROM demandas d WHERE EXISTS (
            SELECT 1 FROM dependencias dep JOIN demandas b ON b.id=dep.depende_de_id
            WHERE dep.demanda_id=d.id AND b.status<>'concluido')"""),
        "horas_em_feriado": plano["horas_em_feriado"],
        "custo_excecao_feriado": plano["custo_excecao_feriado"],
        "comparacao": plano["comparacao"],
        "estouros": plano["estouros"],
        "calendario": calendario(conn, hoje, 14),
        "carga_equipe": linhas(conn, """SELECT e.nome, e.habilidade,
            e.capacidade_horas_dia, COUNT(d.id) demandas,
            COALESCE(ROUND(SUM(d.esforco_horas),1),0) esforco_aberto
            FROM equipes e LEFT JOIN demandas d
              ON d.equipe_id=e.id AND d.status<>'concluido'
            GROUP BY e.id ORDER BY esforco_aberto DESC"""),
    }


def relatorios(conn):
    return {
        "carga_por_dia": linhas(conn, """SELECT a.data,
            CASE WHEN f.id IS NOT NULL THEN 'feriado'
                 WHEN CAST(strftime('%w',a.data) AS INTEGER) IN (0,6) THEN 'fim de semana'
                 ELSE 'dia útil' END AS tipo_dia,
            ROUND(SUM(a.horas),1) horas_alocadas,
            (SELECT ROUND(SUM(capacidade_horas_dia),1) FROM equipes) capacidade_dia,
            ROUND(SUM(a.custo_estimado),2) custo_excecao
            FROM alocacoes a LEFT JOIN feriados f ON f.data=a.data
            GROUP BY a.data ORDER BY a.data"""),
        "acima_da_capacidade": linhas(conn, """SELECT e.nome equipe,
            ROUND(SUM(d.esforco_horas),1) esforco, e.capacidade_horas_dia
            FROM equipes e JOIN demandas d
              ON d.equipe_id=e.id AND d.status<>'concluido'
            GROUP BY e.id HAVING SUM(d.esforco_horas) > e.capacidade_horas_dia*3"""),
        "em_risco_de_prazo": linhas(conn, """SELECT d.titulo, d.prioridade,
            d.esforco_horas, d.prazo, d.score, e.nome equipe
            FROM demandas d LEFT JOIN equipes e ON e.id=d.equipe_id
            WHERE d.status<>'concluido' AND d.prazo<=date('now','+3 days')
            ORDER BY d.prazo, d.score DESC"""),
        "horas_feriado_excecao": linhas(conn, """SELECT COUNT(*) alocacoes,
            COALESCE(ROUND(SUM(horas),1),0) horas,
            COALESCE(ROUND(SUM(custo_estimado),2),0) custo
            FROM alocacoes WHERE em_feriado=1""")[0],
        "erro_integracoes": linhas(conn, """SELECT date(criado_em) dia, servico,
            COUNT(*) chamadas,
            SUM(CASE WHEN status_http>=400 OR status_http=0 THEN 1 ELSE 0 END) erros,
            ROUND(AVG(duracao_ms),0) duracao_media_ms
            FROM logs_integracao GROUP BY date(criado_em), servico
            ORDER BY dia DESC, servico"""),
        "proximos_feriados": linhas(conn, """SELECT data, nome, tipo, fonte
            FROM feriados WHERE data>=date('now') ORDER BY data LIMIT 10"""),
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
        SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) concluidas,
        COALESCE(ROUND(SUM(d.esforco_horas),1),0) esforco_horas
        FROM sprints s LEFT JOIN demandas d ON d.sprint_id=s.id
        GROUP BY s.id ORDER BY s.inicio""")
    capacidade_dia = conn.execute(
        "SELECT COALESCE(SUM(capacidade_horas_dia),0) FROM equipes").fetchone()[0]
    for sprint in sprints:
        feriados = feriados_conhecidos(
            conn, date.fromisoformat(sprint["inicio"]), date.fromisoformat(sprint["fim"]))
        uteis = dias_uteis_entre(date.fromisoformat(sprint["inicio"]),
                                 date.fromisoformat(sprint["fim"]), feriados)
        sprint["dias_uteis"] = len(uteis)
        sprint["capacidade_horas"] = round(len(uteis) * capacidade_dia, 1)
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


def mover_demanda(conn, demanda_id, novo_status, quem="web"):
    if novo_status not in COLUNAS:
        return {"ok": False, "erro": "status inválido"}, 400
    atual = conn.execute("SELECT status FROM demandas WHERE id=?", (demanda_id,)).fetchone()
    if not atual:
        return {"ok": False, "erro": "demanda não encontrada"}, 404
    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn.execute("UPDATE demandas SET status=?, concluido_em=? WHERE id=?",
                 (novo_status, agora if novo_status == "concluido" else None, demanda_id))
    conn.execute(
        "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por)"
        " VALUES (?,?,?,?)", (demanda_id, atual[0], novo_status, quem))
    conn.commit()
    return {"ok": True, "de": atual[0], "para": novo_status}, 200


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, status=200):
        body = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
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
            if rota == "/api/dashboard":
                return self._json(dashboard(conn))
            if rota == "/api/demandas":
                demandas = linhas(conn, """SELECT d.*, e.nome equipe, s.nome sprint
                    FROM demandas d LEFT JOIN equipes e ON e.id=d.equipe_id
                    LEFT JOIN sprints s ON s.id=d.sprint_id
                    ORDER BY (d.status='concluido'), d.score DESC, d.prazo""")
                for demanda in demandas:
                    demanda["motivos"] = json.loads(demanda["motivos"] or "[]")
                return self._json(demandas)
            if rota == "/api/distribuicao":
                plano = planejar(conn)
                plano["alocacoes"] = linhas(conn, """SELECT a.*, d.titulo, e.nome equipe
                    FROM alocacoes a JOIN demandas d ON d.id=a.demanda_id
                    JOIN equipes e ON e.id=a.equipe_id ORDER BY a.data, d.score DESC""")
                return self._json(plano)
            if rota == "/api/feriados":
                hoje = date.today()
                feriados_conhecidos(conn, hoje, hoje + timedelta(days=370))
                return self._json(linhas(
                    conn, "SELECT * FROM feriados WHERE data>=date('now','-7 days')"
                          " ORDER BY data"))
            if rota == "/api/equipes":
                return self._json(linhas(conn, "SELECT * FROM equipes ORDER BY id"))
            if rota == "/api/sprints":
                return self._json(sprints_com_cerimonias(conn))
            if rota == "/api/riscos":
                return self._json(linhas(conn, "SELECT * FROM riscos ORDER BY id"))
            if rota == "/api/requisitos":
                return self._json(requisitos_com_rastreio(conn))
            if rota == "/api/relatorios":
                planejar(conn)
                return self._json(relatorios(conn))
            if rota == "/api/arquitetura":
                return self._json(arquitetura(conn))
            if rota == "/api/config":
                return self._json(linhas(conn, "SELECT * FROM configuracoes"))
            if rota == "/api/auditoria":
                return self._json(linhas(conn, """SELECT h.*, d.titulo
                    FROM historico_status h JOIN demandas d ON d.id=h.demanda_id
                    ORDER BY h.id DESC LIMIT 30"""))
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
            if rota == "/api/demandas":
                if not (dados.get("titulo") or "").strip():
                    return self._json({"erro": "título é obrigatório"}, 400)
                descricao = dados.get("descricao") or dados["titulo"]
                classe, origem = classificar(conn, descricao)
                prazo = dados.get("prazo") or (date.today() + timedelta(days=7)).isoformat()
                esforco = float(dados.get("esforco_horas") or 4)
                score, motivos = calcular_score(
                    dados.get("prioridade", "media"), classe["urgencia"], esforco,
                    date.fromisoformat(prazo), date.today())
                cur = conn.execute(
                    """INSERT INTO demandas (projeto_id,sprint_id,equipe_id,responsavel_id,
                       tipo,operacao,titulo,descricao,criterio_aceite,prioridade,urgencia,
                       origem_classificacao,proxima_acao,score,motivos,pontos,esforco_horas,prazo)
                       VALUES (1,1,?,1,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (dados.get("equipe_id") or 2, dados.get("tipo", "tarefa"),
                     classe["operacao"], dados["titulo"].strip(), descricao,
                     dados.get("criterio_aceite", "Alocado em dia útil ou exceção aprovada."),
                     dados.get("prioridade", "media"), classe["urgencia"], origem,
                     classe["proxima_acao"], score,
                     json.dumps(motivos + classe.get("motivos", []), ensure_ascii=False),
                     int(dados.get("pontos", 3)), esforco, prazo))
                conn.execute(
                    "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por)"
                    " VALUES (?,NULL,'backlog','web')", (cur.lastrowid,))
                if dados.get("requisito_id"):
                    conn.execute(
                        "INSERT OR IGNORE INTO rastreabilidade"
                        " (requisito_id,demanda_id,teste,entrega) VALUES (?,?,?,?)",
                        (int(dados["requisito_id"]), cur.lastrowid,
                         dados.get("teste", "teste a definir"), dados.get("entrega", "")))
                conn.commit()
                plano = planejar(conn)
                return self._json({"id": cur.lastrowid, "classificacao": classe,
                                   "origem_classificacao": origem, "score": score,
                                   "estouros": plano["estouros"]}, 201)
            if rota.startswith("/api/demandas/") and rota.endswith("/excecao-feriado"):
                demanda_id = int(rota.split("/")[3])
                if not (dados.get("aprovado_por") or "").strip():
                    return self._json(
                        {"erro": "exceção em feriado exige quem aprovou"}, 400)
                cur = conn.execute(
                    "UPDATE demandas SET excecao_feriado_aprovada=1,"
                    " excecao_aprovada_por=? WHERE id=?",
                    (dados["aprovado_por"].strip(), demanda_id))
                if cur.rowcount == 0:
                    return self._json({"erro": "demanda não encontrada"}, 404)
                conn.commit()
                plano = planejar(conn)
                return self._json({"ok": True, "demanda_id": demanda_id,
                                   "horas_em_feriado": plano["horas_em_feriado"],
                                   "custo_excecao_feriado": plano["custo_excecao_feriado"]})
            if rota == "/api/feriados":
                conn.execute(
                    "INSERT INTO feriados (data,nome,tipo,fonte,ano) VALUES (?,?,?,'manual',?)"
                    " ON CONFLICT(data) DO UPDATE SET nome=excluded.nome, tipo=excluded.tipo",
                    (dados["data"], dados["nome"], dados.get("tipo", "local"),
                     int(dados["data"][:4])))
                conn.commit()
                plano = planejar(conn)
                return self._json({"ok": True, "estouros": plano["estouros"]}, 201)
            if rota == "/api/feriados/sincronizar":
                ano = int(dados.get("ano") or date.today().year)
                return self._json(sincronizar_feriados(conn, ano))
            if rota == "/api/config":
                conn.execute(
                    "INSERT INTO configuracoes (chave,valor,descricao) VALUES (?,?,?)"
                    " ON CONFLICT(chave) DO UPDATE SET valor=excluded.valor",
                    ("custo_hora_feriado", str(float(dados["custo_hora_feriado"])),
                     "Custo estimado da hora em feriado (parâmetro configurável)"))
                conn.commit()
                plano = planejar(conn)
                return self._json({"ok": True, "comparacao": plano["comparacao"]})
            if rota == "/api/cerimonias":
                cur = conn.execute(
                    "INSERT INTO cerimonias (sprint_id,tipo,data,participantes,decisao,impedimento)"
                    " VALUES (?,?,?,?,?,?)",
                    (int(dados.get("sprint_id") or 1), dados.get("tipo"),
                     dados.get("data") or date.today().isoformat(),
                     dados.get("participantes", ""), dados.get("decisao", ""),
                     dados.get("impedimento", "")))
                conn.commit()
                return self._json({"id": cur.lastrowid}, 201)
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
        except (sqlite3.IntegrityError, ValueError, KeyError) as exc:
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
