#!/usr/bin/env python3
"""Motor de Regras e Integração de Demandas com Auditoria.

Fluxo: recebe CNPJ + descrição -> BrasilAPI valida empresa e feriados ->
Gemini (ou regras) classifica em JSON estruturado -> salva no banco ->
grava log de integração e histórico de status. Só biblioteca padrão.
"""
import json, os, re, sqlite3, urllib.request, urllib.error
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

BASE = Path(__file__).parent
DB = BASE / "motor.db"
SLA_DIAS_UTEIS = {"Alta": 2, "Média": 5, "Baixa": 10}
CATEGORIAS, URGENCIAS = {"Bug", "Melhoria", "Dúvida"}, {"Alta", "Média", "Baixa"}


def db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.executescript((BASE / "database/schema.sql").read_text(encoding="utf-8"))
    return conn


def log_integracao(conn, servico, url, status, payload, resposta):
    conn.execute(
        "INSERT INTO logs_integracao (servico,url,status_http,payload,resposta) VALUES (?,?,?,?,?)",
        (servico, url, status, payload, (resposta or "")[:4000]))


def http_json(conn, servico, url, payload=None, headers=None):
    """Chama API externa e SEMPRE grava log (RN04). Retorna (status, dados)."""
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, headers={
        "Content-Type": "application/json",
        "User-Agent": "painel-alto-fluxo/1.0", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            body, status = r.read().decode(), r.status
    except urllib.error.HTTPError as e:
        body, status = e.read().decode(errors="ignore"), e.code
    except Exception as e:  # rede caiu: status 0, erro rastreável no log
        body, status = str(e), 0
    log_integracao(conn, servico, url, status,
                   json.dumps(payload) if payload else None, body)
    try:
        return status, json.loads(body)
    except Exception:
        return status, None


def validar_cnpj(conn, cnpj):
    cnpj = re.sub(r"\D", "", cnpj)
    if len(cnpj) != 14:
        return None, "CNPJ deve ter 14 dígitos"
    status, dados = http_json(conn, "brasilapi-cnpj",
                              f"https://brasilapi.com.br/api/cnpj/v1/{cnpj}")
    if status != 200 or not dados:
        return None, f"BrasilAPI respondeu {status}: CNPJ não encontrado"
    if (dados.get("descricao_situacao_cadastral") or "").upper() != "ATIVA":
        return None, f"RN01: empresa não ativa ({dados.get('descricao_situacao_cadastral')})"
    return {"cnpj": cnpj, "razao_social": dados.get("razao_social", ""),
            "situacao_cadastral": "ATIVA", "municipio": dados.get("municipio"),
            "uf": dados.get("uf")}, None


def feriados(conn, ano):
    status, dados = http_json(conn, "brasilapi-feriados",
                              f"https://brasilapi.com.br/api/feriados/v1/{ano}")
    if status == 200 and dados:
        return {date.fromisoformat(f["date"]) for f in dados}
    return set()  # API caiu: log gravado, SLA segue só com fim de semana


def somar_dias_uteis(inicio, dias, feriados_set):
    d, restantes = inicio, dias
    while restantes > 0:
        d += timedelta(days=1)
        if d.weekday() < 5 and d not in feriados_set:
            restantes -= 1
    return d


def classificar_regras(descricao):
    t = descricao.lower()
    categoria = ("Bug" if any(p in t for p in ["erro", "bug", "quebrou", "falha", "não funciona", "caiu"])
                 else "Dúvida" if any(p in t for p in ["como", "dúvida", "duvida", "?"])
                 else "Melhoria")
    urgencia = ("Alta" if any(p in t for p in ["urgente", "parado", "produção", "critico", "crítico"])
                else "Baixa" if any(p in t for p in ["quando puder", "sem pressa"])
                else "Média")
    return {"categoria": categoria, "urgencia": urgencia}


def validar_classificacao(obj):
    """Contrato RN03: JSON estruturado ou nada."""
    return (isinstance(obj, dict) and obj.get("categoria") in CATEGORIAS
            and obj.get("urgencia") in URGENCIAS)


def classificar(conn, descricao):
    chave = os.environ.get("GEMINI_API_KEY")
    if chave:
        url = ("https://generativelanguage.googleapis.com/v1beta/models/"
               "gemini-2.0-flash:generateContent")
        prompt = ("Classifique a demanda e responda SOMENTE JSON "
                  '{"categoria":"Bug|Melhoria|Dúvida","urgencia":"Alta|Média|Baixa"}: '
                  + descricao)
        status, dados = http_json(conn, "gemini", url,
            {"contents": [{"parts": [{"text": prompt}]}],
             "generationConfig": {"responseMimeType": "application/json"}},
            {"x-goog-api-key": chave})
        try:
            texto = dados["candidates"][0]["content"]["parts"][0]["text"]
            obj = json.loads(texto)
            if validar_classificacao(obj):
                return obj, "gemini"
        except Exception:
            pass  # fora do contrato: cai para regras, sem quebrar o banco
    return classificar_regras(descricao), "regras"


def abrir_demanda(conn, cnpj, descricao, quem="api"):
    cliente, erro = validar_cnpj(conn, cnpj)
    if erro:
        conn.commit()
        return {"ok": False, "erro": erro}
    conn.execute(
        "INSERT INTO clientes (cnpj,razao_social,situacao_cadastral,municipio,uf) "
        "VALUES (?,?,?,?,?) ON CONFLICT(cnpj) DO UPDATE SET razao_social=excluded.razao_social",
        (cliente["cnpj"], cliente["razao_social"], cliente["situacao_cadastral"],
         cliente["municipio"], cliente["uf"]))
    cliente_id = conn.execute("SELECT id FROM clientes WHERE cnpj=?",
                              (cliente["cnpj"],)).fetchone()[0]
    classe, origem = classificar(conn, descricao)
    hoje = date.today()
    feriados_set = feriados(conn, hoje.year) | feriados(conn, hoje.year + 1)
    previsao = somar_dias_uteis(hoje, SLA_DIAS_UTEIS[classe["urgencia"]], feriados_set)
    cur = conn.execute(
        "INSERT INTO demandas (cliente_id,descricao,categoria,urgencia,"
        "origem_classificacao,data_previsao_entrega) VALUES (?,?,?,?,?,?)",
        (cliente_id, descricao, classe["categoria"], classe["urgencia"],
         origem, previsao.isoformat()))
    conn.execute(
        "INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por) "
        "VALUES (?,NULL,'ABERTA',?)", (cur.lastrowid, quem))
    conn.commit()
    return {"ok": True, "demanda_id": cur.lastrowid, "cliente": cliente["razao_social"],
            **classe, "origem_classificacao": origem,
            "data_previsao_entrega": previsao.isoformat()}


def mudar_status(conn, demanda_id, novo, quem):
    atual = conn.execute("SELECT status FROM demandas WHERE id=?", (demanda_id,)).fetchone()
    if not atual:
        return {"ok": False, "erro": "demanda não encontrada"}
    conn.execute("UPDATE demandas SET status=? WHERE id=?", (novo, demanda_id))
    conn.execute("INSERT INTO historico_status (demanda_id,status_de,status_para,alterado_por) "
                 "VALUES (?,?,?,?)", (demanda_id, atual[0], novo, quem))
    conn.commit()
    return {"ok": True, "de": atual[0], "para": novo}


class Handler(BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.end_headers(); self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            body = (BASE / "static/index.html").read_bytes()
            self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/demandas":
            conn = db()
            rows = conn.execute(
                "SELECT d.*, c.razao_social FROM demandas d JOIN clientes c "
                "ON c.id=d.cliente_id ORDER BY d.id DESC").fetchall()
            self._json([dict(r) for r in rows])
        else:
            self._json({"erro": "rota não encontrada"}, 404)

    def do_POST(self):
        dados = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        conn = db()
        if self.path == "/api/demandas":
            r = abrir_demanda(conn, dados.get("cnpj", ""), dados.get("descricao", ""))
            self._json(r, 201 if r["ok"] else 422)
        elif self.path == "/api/demandas/status":
            self._json(mudar_status(conn, dados["id"], dados["status"], dados.get("quem", "web")))
        else:
            self._json({"erro": "rota não encontrada"}, 404)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Motor de Regras em http://localhost:8000")
    HTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
