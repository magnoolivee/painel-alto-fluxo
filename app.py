#!/usr/bin/env python3
"""Sistema de Gestão de Demandas — projeto de estudo para a vaga
Stefanini 12835743 (Analista Desenvolvedor de Sistemas).

Sem dependências externas: só biblioteca padrão do Python.
- Backend: http.server servindo página web + API REST JSON
- Banco relacional: SQLite com schema em database/schema.sql
- Integração: consome a API pública do GitHub (sem chave)

Rodar:  python3 app.py        -> http://localhost:8000
Testar: python3 -m unittest discover tests
"""
import json
import os
import sqlite3
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE = Path(__file__).parent
DB_PATH = BASE / "demandas.db"
STATIC = BASE / "static"
GITHUB_USER = os.environ.get("GITHUB_USER", "magnoolivee")

SEED_USUARIOS = [
    ("Magno de Oliveira", "analista", "magnoolivee@outlook.com"),
    ("Ana Negócio", "product_owner", "ana@empresa.exemplo"),
    ("Bruno Scrum", "scrum_master", "bruno@empresa.exemplo"),
    ("Carla Dev", "desenvolvedor", "carla@empresa.exemplo"),
]
SEED_DEMANDAS = [
    # tipo, titulo, descricao, criterio, status, prioridade, pontos, responsavel(1-4), sprint(1-2)
    ("historia", "Como negócio, quero abrir demanda pelo portal",
     "Formulário com título, descrição e prioridade.",
     "Demanda aparece no backlog com código e data.", "concluido", "alta", 5, 1, 1),
    ("tarefa", "Modelar banco relacional de demandas e sprints",
     "Tabelas, chaves primárias/estrangeiras e dependências.",
     "Schema revisado e consultas de exemplo funcionando.", "concluido", "alta", 3, 1, 1),
    ("incidente", "API de integração retornando erro 500",
     "Serviço externo falha ao sincronizar status.",
     "Erro tratado, log registrado e usuário avisado.", "fazendo", "critica", 5, 4, 1),
    ("historia", "Como gestor, quero dashboard da sprint",
     "Totais por status, pontos e percentual concluído via SQL.",
     "Números batem com as consultas do banco.", "revisao", "media", 3, 1, 1),
    ("tarefa", "Documentar requisitos funcionais e não funcionais",
     "RF, RNF, regras de negócio e fluxo do processo.",
     "Documento aprovado pelo Product Owner.", "a_fazer", "media", 2, 1, 1),
    ("melhoria", "Sugerir prioridade com IA a partir do texto",
     "Classificação simples por palavras-chave + revisão humana.",
     "Sugestão aparece, humano confirma ou corrige.", "backlog", "baixa", 8, 4, 2),
    ("historia", "Como equipe, quero quadro Scrum arrastável",
     "Colunas backlog, a fazer, fazendo, revisão e concluído.",
     "Mover card atualiza status no banco.", "fazendo", "alta", 5, 4, 1),
    ("tarefa", "Mapear riscos e dependências da entrega",
     "Matriz probabilidade x impacto e plano de mitigação.",
     "Riscos registrados com dono e mitigação.", "a_fazer", "alta", 2, 3, 1),
]
SEED_RISCOS = [
    ("API externa fora do ar atrasa a integração", "media", "alto",
     "Cache local + fila de reenvio + aviso ao usuário"),
    ("Requisito muda no meio da sprint", "alta", "medio",
     "Refinamento semanal e congelar escopo da sprint ativa"),
    ("Equipe sobrecarregada com incidentes", "media", "alto",
     "Limitar trabalho em andamento (WIP) e priorizar críticos"),
]
SEED_REQUISITOS = [
    ("RF01", "funcional", "Cadastrar demanda com tipo, título, prioridade e responsável",
     "Toda demanda nasce no backlog"),
    ("RF02", "funcional", "Mover demanda entre colunas do quadro Scrum",
     "Status só avança com critério de aceite preenchido"),
    ("RF03", "funcional", "Exibir dashboard com agregações SQL da sprint ativa",
     "Números vêm do banco, nunca digitados na tela"),
    ("RF04", "funcional", "Consumir API pública do GitHub e listar repositórios",
     "Se a API falhar, mostrar aviso sem quebrar a página"),
    ("RNF01", "nao_funcional", "Página responsiva, tema escuro, carregar em menos de 2s local",
     "Sem dependências externas no backend"),
    ("RNF02", "nao_funcional", "Dados persistem em banco relacional com integridade referencial",
     "Chaves estrangeiras ativas (PRAGMA foreign_keys)"),
]


def conectar(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(db_path=DB_PATH):
    conn = conectar(db_path)
    conn.executescript((BASE / "database" / "schema.sql").read_text(encoding="utf-8"))
    if conn.execute("SELECT COUNT(*) FROM projetos").fetchone()[0] == 0:
        conn.execute(
            "INSERT INTO projetos (nome, objetivo_negocio) VALUES (?, ?)",
            ("Portal de Demandas", "Organizar demandas do negócio com Scrum, "
             "riscos e indicadores para decidir com dados."),
        )
        conn.executemany("INSERT INTO usuarios (nome, papel, email) VALUES (?,?,?)", SEED_USUARIOS)
        conn.executemany(
            "INSERT INTO sprints (projeto_id, nome, meta, inicio, fim, status) VALUES (1,?,?,?,?,?)",
            [("Sprint 1", "Quadro, banco e dashboard funcionando", "2026-12-28", "2027-01-11", "ativa"),
             ("Sprint 2", "IA de priorização e integrações", "2027-01-12", "2027-01-26", "planejada")],
        )
        conn.executemany(
            """INSERT INTO demandas (projeto_id, tipo, titulo, descricao, criterio_aceite,
               status, prioridade, pontos, responsavel_id, sprint_id, concluido_em)
               VALUES (1,?,?,?,?,?,?,?,?,?, CASE WHEN ?='concluido' THEN date('now') END)""",
            [(t, ti, d, c, s, p, pts, r, sp, s) for (t, ti, d, c, s, p, pts, r, sp) in SEED_DEMANDAS],
        )
        # Dashboard (4) depende do banco modelado (2); IA (6) depende do quadro (7)
        conn.executemany("INSERT INTO dependencias VALUES (?,?)", [(4, 2), (6, 7), (3, 2)])
        conn.executemany(
            "INSERT INTO riscos (projeto_id, descricao, probabilidade, impacto, mitigacao) VALUES (1,?,?,?,?)",
            SEED_RISCOS)
        conn.executemany(
            "INSERT INTO requisitos (projeto_id, codigo, tipo, descricao, regra_negocio) VALUES (1,?,?,?,?)",
            SEED_REQUISITOS)
        conn.commit()
    return conn


def linhas(conn, sql, params=()):
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def dashboard(conn):
    por_status = linhas(conn, "SELECT status, COUNT(*) total, SUM(pontos) pontos "
                              "FROM demandas GROUP BY status")
    carga = linhas(conn, """SELECT u.nome, COUNT(d.id) demandas, COALESCE(SUM(d.pontos),0) pontos
        FROM usuarios u LEFT JOIN demandas d ON d.responsavel_id=u.id AND d.status<>'concluido'
        GROUP BY u.nome ORDER BY pontos DESC""")
    sprint = linhas(conn, """SELECT COUNT(*) total,
        SUM(CASE WHEN d.status='concluido' THEN 1 ELSE 0 END) concluidas
        FROM demandas d JOIN sprints s ON s.id=d.sprint_id WHERE s.status='ativa'""")[0]
    bloqueadas = linhas(conn, """SELECT d.titulo FROM demandas d WHERE EXISTS (
        SELECT 1 FROM dependencias dep JOIN demandas b ON b.id=dep.depende_de_id
        WHERE dep.demanda_id=d.id AND b.status<>'concluido')""")
    criticos = conn.execute("""SELECT COUNT(*) FROM demandas WHERE tipo='incidente'
        AND prioridade='critica' AND status<>'concluido'""").fetchone()[0]
    total = sprint["total"] or 0
    return {
        "por_status": por_status, "carga_equipe": carga,
        "sprint_ativa": {**sprint, "percentual": round(100 * (sprint["concluidas"] or 0) / total, 1) if total else 0},
        "bloqueadas": bloqueadas, "incidentes_criticos_abertos": criticos,
    }


def github_repos(user=GITHUB_USER):
    """Integração real: API pública do GitHub, sem chave. Falha vira aviso."""
    req = urllib.request.Request(
        f"https://api.github.com/users/{user}/repos?sort=updated&per_page=6",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "gestao-demandas-estudo"})
    try:
        with urllib.request.urlopen(req, timeout=8) as resp:
            dados = json.loads(resp.read().decode("utf-8"))
        return {"fonte": "api.github.com", "usuario": user, "repositorios": [
            {"nome": r["name"], "descricao": r["description"], "linguagem": r["language"],
             "url": r["html_url"], "atualizado_em": r["updated_at"]} for r in dados]}
    except Exception as exc:  # rede fora, limite da API etc: não quebra a página
        return {"fonte": "api.github.com", "usuario": user, "repositorios": [],
                "aviso": f"API indisponível agora ({type(exc).__name__}). Tente de novo depois."}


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
            if rota == "/api/sprints":
                return self._json(linhas(conn, "SELECT * FROM sprints ORDER BY id"))
            if rota == "/api/riscos":
                return self._json(linhas(conn, "SELECT * FROM riscos ORDER BY id"))
            if rota == "/api/requisitos":
                return self._json(linhas(conn, "SELECT * FROM requisitos ORDER BY codigo"))
            if rota == "/api/github":
                return self._json(github_repos())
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
        if urlparse(self.path).path != "/api/demandas":
            return self._json({"erro": "rota não encontrada"}, 404)
        dados = self._corpo()
        if not dados.get("titulo", "").strip():
            return self._json({"erro": "título é obrigatório"}, 400)
        conn = init_db()
        try:
            cur = conn.execute(
                """INSERT INTO demandas (projeto_id, tipo, titulo, descricao, criterio_aceite,
                   prioridade, pontos, responsavel_id, sprint_id) VALUES (1,?,?,?,?,?,?,?,?)""",
                (dados.get("tipo", "tarefa"), dados["titulo"].strip(), dados.get("descricao", ""),
                 dados.get("criterio_aceite", ""), dados.get("prioridade", "media"),
                 int(dados.get("pontos", 1)), dados.get("responsavel_id") or 1,
                 dados.get("sprint_id") or 1))
            conn.commit()
            return self._json({"id": cur.lastrowid, "mensagem": "demanda criada no backlog"}, 201)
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
            cur = conn.execute(
                """UPDATE demandas SET status=?,
                   concluido_em=CASE WHEN ?='concluido' THEN date('now') ELSE NULL END
                   WHERE id=?""",
                (dados.get("status"), dados.get("status"), int(rota.rsplit("/", 1)[1])))
            conn.commit()
            if cur.rowcount == 0:
                return self._json({"erro": "demanda não encontrada"}, 404)
            return self._json({"mensagem": "status atualizado"})
        except (sqlite3.IntegrityError, ValueError) as exc:
            return self._json({"erro": str(exc)}, 400)
        finally:
            conn.close()

    def _arquivo(self, caminho, tipo):
        body = caminho.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    porta = int(os.environ.get("PORT", "8000"))
    init_db().close()
    print(f"Gestão de Demandas em http://localhost:{porta}  (Ctrl+C para parar)")
    ThreadingHTTPServer(("127.0.0.1", porta), Handler).serve_forever()
