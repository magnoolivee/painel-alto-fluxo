import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.conn = app.init_db(self.tmp.name)

    def tearDown(self):
        self.conn.close()


class TestQuadroEDashboard(Base):
    def test_seed_e_dashboard(self):
        dash = app.dashboard(self.conn)
        self.assertGreater(dash["sprint_ativa"]["total"], 0)
        self.assertEqual(dash["incidentes_criticos_abertos"], 1)
        self.assertTrue(dash["bloqueadas"])  # dependência não concluída
        self.assertEqual(dash["casos"]["abertos"], 3)
        self.assertIsNotNone(dash["casos"]["tmo_minutos"])

    def test_criar_e_mover_demanda_com_auditoria(self):
        resultado, status = app.mover_demanda(self.conn, 5, "fazendo", "Magno")
        self.assertEqual(status, 200)
        historico = app.linhas(
            self.conn, "SELECT * FROM historico_status WHERE demanda_id=5")
        self.assertEqual(historico[-1]["status_para"], "fazendo")
        self.assertEqual(historico[-1]["alterado_por"], "Magno")

    def test_integridade_referencial(self):
        with self.assertRaises(Exception):
            self.conn.execute(
                "INSERT INTO demandas (projeto_id, tipo, titulo) VALUES (999,'tarefa','X')")
            self.conn.commit()

    def test_subconsulta_acima_da_media(self):
        rows = app.linhas(self.conn, """SELECT titulo FROM demandas
            WHERE pontos > (SELECT AVG(pontos) FROM demandas)""")
        self.assertTrue(rows)

    def test_queries_sql_executam(self):
        sql = (app.BASE / "database" / "queries.sql").read_text(encoding="utf-8")
        consultas = [c for c in sql.split(";") if "SELECT" in c.upper()]
        self.assertGreaterEqual(len(consultas), 12)
        for consulta in consultas:
            self.conn.execute(consulta).fetchall()  # não pode quebrar


class TestPrazoEClassificacao(Base):
    def test_sla_pula_fim_de_semana_e_feriado(self):
        # sexta 2026-12-25; feriado segunda 2026-12-28; 2 dias úteis -> quarta 30
        resultado = app.somar_dias_uteis(date(2026, 12, 25), 2, {date(2026, 12, 28)})
        self.assertEqual(resultado, date(2026, 12, 30))

    def test_contrato_json_classificacao(self):
        valido = {"categoria": "Validação", "urgencia": "Alta",
                  "proxima_acao": "conferir_documento", "motivos": ["documento divergente"]}
        self.assertTrue(app.validar_classificacao(valido))
        self.assertFalse(app.validar_classificacao({"categoria": "texto solto"}))
        self.assertFalse(app.validar_classificacao("Validação urgente"))
        self.assertFalse(app.validar_classificacao({**valido, "proxima_acao": "decidir_sozinho"}))

    def test_classificador_regras(self):
        classe = app.classificar_regras(
            "cadastro novo, documento divergente, cliente aguardando liberação urgente", True)
        self.assertEqual(classe["categoria"], "Validação")
        self.assertEqual(classe["urgencia"], "Alta")
        self.assertEqual(classe["proxima_acao"], "conferir_documento")

    def test_score_explicavel_tem_motivos(self):
        score, motivos = app.calcular_score(
            "Alta", "BAIXADA", True, 3, date.today(), date.today())
        self.assertEqual(score, 100)  # teto, mesmo somando mais
        self.assertTrue(all("+" in m for m in motivos))
        self.assertTrue(any("documento divergente" in m for m in motivos))


class TestFluxoDoCaso(Base):
    def _abrir(self, situacao="ATIVA", chave=None):
        cliente = {"cnpj": "11222333000181", "razao_social": "Comércio Exemplo Alfa LTDA",
                   "situacao_cadastral": situacao, "municipio": "João Pessoa", "uf": "PB"}
        with mock.patch.object(app, "validar_empresa",
                               return_value=(cliente, None, False)), \
             mock.patch.object(app, "feriados_nacionais", return_value=set()):
            return app.abrir_caso(self.conn, {
                "cnpj": cliente["cnpj"],
                "descricao": "cadastro novo urgente, documento divergente",
                "documento_divergente": True,
                "chave_idempotencia": chave})

    def test_caso_entra_na_fila_com_score_e_responsavel(self):
        resultado, status = self._abrir()
        self.assertEqual(status, 201)
        self.assertGreater(resultado["score"], 50)
        self.assertTrue(resultado["motivos"])
        self.assertEqual(resultado["origem_classificacao"], "regras")

    def test_caso_empresa_baixada_e_rejeitado(self):
        resultado, status = self._abrir(situacao="BAIXADA")
        self.assertEqual(status, 422)
        self.assertFalse(resultado["ok"])
        caso = self.conn.execute(
            "SELECT concluido_em FROM casos_validacao WHERE id=?",
            (resultado["caso_id"],)).fetchone()
        self.assertIsNotNone(caso[0])  # rejeitado e auditado, fora da fila

    def test_idempotencia_nao_duplica(self):
        primeiro, _ = self._abrir(chave="teste-123")
        segundo, status = self._abrir(chave="teste-123")
        self.assertEqual(status, 200)
        self.assertTrue(segundo["duplicado"])
        self.assertEqual(primeiro["caso_id"], segundo["caso_id"])

    def test_decisao_humana_registra_feedback(self):
        resultado, _ = self._abrir()
        decisao, status = app.decidir_caso(
            self.conn, resultado["caso_id"], {"decisao": "pedir_correcao"})
        self.assertEqual(status, 200)
        self.assertEqual(decisao["status"], "a_fazer")
        caso = self.conn.execute(
            "SELECT retrabalho FROM casos_validacao WHERE id=?",
            (resultado["caso_id"],)).fetchone()
        self.assertEqual(caso[0], 1)  # correção conta retrabalho
        self.assertTrue(app.linhas(self.conn, "SELECT * FROM decisoes"))

    def test_distribuicao_respeita_wip(self):
        # Todo mundo no limite: ninguém recebe caso novo.
        self.conn.execute("UPDATE usuarios SET limite_wip=1")
        self.conn.commit()
        self.assertIsNone(app.escolher_responsavel(self.conn, "Validação"))


class TestScrumERastreabilidade(Base):
    def test_cerimonias_registradas_na_sprint(self):
        sprints = app.sprints_com_cerimonias(self.conn)
        tipos = {c["tipo"] for c in sprints[0]["cerimonias"]}
        self.assertEqual(tipos, {"planejamento", "refinamento", "diaria",
                                 "revisao", "retrospectiva"})
        self.assertTrue(all(c["decisao"] for c in sprints[0]["cerimonias"]))

    def test_rastreabilidade_e_versao_de_requisito(self):
        reqs = {r["codigo"]: r for r in app.requisitos_com_rastreio(self.conn)}
        self.assertEqual(reqs["RF04"]["versao_atual"], 2)
        self.assertEqual(len(reqs["RF04"]["versoes"]), 2)
        self.assertTrue(reqs["RF04"]["rastreio"][0]["teste"])

    def test_arquitetura_em_camadas(self):
        camadas = app.arquitetura(self.conn)
        self.assertEqual([c["camada"] for c in camadas],
                         ["estrategia", "processo", "dados", "aplicacao", "tecnologia"])
        self.assertTrue(all(c["componentes"] for c in camadas))

    def test_relatorios_do_gestor(self):
        rel = app.relatorios(self.conn)
        self.assertTrue(rel["tmo_por_analista"])
        self.assertTrue(rel["gargalo_por_etapa"])
        self.assertTrue(rel["sla_estourando"])  # caso vencendo hoje no seed


if __name__ == "__main__":
    unittest.main()
