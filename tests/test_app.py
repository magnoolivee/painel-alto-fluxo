import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402

EQUIPES = [{"id": 1, "nome": "Separação", "capacidade_horas_dia": 16},
           {"id": 2, "nome": "Expedição", "capacidade_horas_dia": 16}]
# 2026-12-28 é segunda; 2027-01-01 sexta é feriado de exemplo do teste
INICIO = date(2026, 12, 28)
FERIADOS = {date(2027, 1, 1): "Confraternização mundial"}


def demanda(id_, esforco, prazo, score=50, excecao=False):
    return {"id": id_, "titulo": f"Demanda {id_}", "esforco_horas": esforco,
            "prazo": prazo, "score": score, "equipe_id": 1,
            "excecao_feriado_aprovada": int(excecao)}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.conn = app.init_db(self.tmp.name)

    def tearDown(self):
        self.conn.close()


class TestMotorDistribuicao(unittest.TestCase):
    def test_motor_nao_aloca_em_feriado_nem_fim_de_semana(self):
        resultado = app.distribuir(
            [demanda(1, 40, date(2027, 1, 6))], EQUIPES, FERIADOS, INICIO)
        dias = {a["data"] for a in resultado["alocacoes"]}
        self.assertNotIn(date(2027, 1, 1), dias)   # feriado
        self.assertNotIn(date(2027, 1, 2), dias)   # sábado
        self.assertNotIn(date(2027, 1, 3), dias)   # domingo
        self.assertEqual(resultado["horas_em_feriado"], 0)

    def test_motor_dilui_em_vez_de_concentrar(self):
        resultado = app.distribuir(
            [demanda(1, 40, date(2027, 1, 6))], EQUIPES, FERIADOS, INICIO)
        por_dia = {}
        for alocacao in resultado["alocacoes"]:
            por_dia[alocacao["data"]] = por_dia.get(alocacao["data"], 0) + alocacao["horas"]
        self.assertGreaterEqual(len(por_dia), 4)          # espalhado
        self.assertLess(max(por_dia.values()), 32)         # não concentrou tudo

    def test_capacidade_por_equipe_respeitada(self):
        demandas = [demanda(i, 32, date(2026, 12, 29), score=90 - i) for i in range(1, 5)]
        resultado = app.distribuir(demandas, EQUIPES, FERIADOS, INICIO)
        por_equipe_dia = {}
        for alocacao in resultado["alocacoes"]:
            chave = (alocacao["equipe_id"], alocacao["data"])
            por_equipe_dia[chave] = por_equipe_dia.get(chave, 0) + alocacao["horas"]
        self.assertTrue(all(horas <= 16.001 for horas in por_equipe_dia.values()))

    def test_estouro_quando_nao_cabe(self):
        # 200h até amanhã com 32h/dia de capacidade: não cabe, estoura visível
        resultado = app.distribuir(
            [demanda(1, 200, date(2026, 12, 29))], EQUIPES, FERIADOS, INICIO)
        self.assertTrue(resultado["estouros"])
        self.assertGreater(resultado["estouros"][0]["horas_apos_prazo"], 0)
        self.assertIn("antecipar", resultado["estouros"][0]["sugestao"])

    def test_excecao_feriado_com_custo(self):
        # Janela só com o feriado no meio e exceção aprovada: aloca com custo
        resultado = app.distribuir(
            [demanda(1, 80, date(2027, 1, 1), excecao=True)],
            EQUIPES, FERIADOS, date(2026, 12, 31), custo_hora_feriado=50)
        self.assertGreater(resultado["horas_em_feriado"], 0)
        self.assertAlmostEqual(
            resultado["custo_excecao_feriado"],
            resultado["horas_em_feriado"] * 50, places=1)

    def test_economia_comparacao_mostra_a_conta(self):
        resultado = app.distribuir(
            [demanda(1, 40, date(2027, 1, 4))], EQUIPES, FERIADOS, INICIO,
            custo_hora_feriado=50)
        comparacao = resultado["comparacao"]
        self.assertGreater(comparacao["horas_feriado_evitadas"], 0)
        self.assertAlmostEqual(
            comparacao["economia_estimada"],
            comparacao["horas_feriado_evitadas"] * 50, places=1)
        self.assertIn("x R$", comparacao["conta"])


class TestClassificacao(unittest.TestCase):
    def test_contrato_json_classificacao(self):
        valido = {"operacao": "expedicao", "urgencia": "Alta",
                  "proxima_acao": "antecipar", "motivos": ["prazo curto"]}
        self.assertTrue(app.validar_classificacao(valido))
        self.assertFalse(app.validar_classificacao({"operacao": "texto solto"}))
        self.assertFalse(app.validar_classificacao("expedição urgente"))

    def test_classificador_regras(self):
        classe = app.classificar_regras("expedir pedidos urgentes da rota sul")
        self.assertEqual(classe["operacao"], "pedido")
        self.assertEqual(classe["urgencia"], "Alta")
        self.assertEqual(classe["proxima_acao"], "antecipar")

    def test_score_explicavel_tem_motivos(self):
        score, motivos = app.calcular_score(
            "critica", "Alta", 24, date.today() + timedelta(days=1), date.today())
        self.assertGreater(score, 80)
        self.assertTrue(all("+" in m for m in motivos))


class TestFeriados(Base):
    def test_feriado_api_e_cache(self):
        resposta = [{"date": "2027-01-01", "name": "Confraternização mundial",
                     "type": "national", "weekday": "sexta-feira"}]
        with mock.patch.object(app, "http_json", return_value=(200, resposta)):
            resultado = app.sincronizar_feriados(self.conn, 2027)
        self.assertTrue(resultado["ok"])
        self.assertEqual(resultado["fonte"], "brasilapi")
        # API caiu: cache continua e o aviso diz que é cache
        with mock.patch.object(app, "http_json", return_value=(0, None)):
            resultado = app.sincronizar_feriados(self.conn, 2027)
        self.assertFalse(resultado["ok"])
        self.assertEqual(resultado["fonte"], "cache")
        self.assertGreater(resultado["feriados"], 0)

    def test_feriado_manual_entra_na_conta(self):
        amanha = date.today() + timedelta(days=1)
        self.conn.execute(
            "INSERT INTO feriados (data,nome,tipo,fonte,ano) VALUES (?,?,?,'manual',?)",
            (amanha.isoformat(), "Aniversário da cidade", "local", amanha.year))
        self.conn.commit()
        feriados = app.feriados_conhecidos(self.conn, date.today(),
                                           date.today() + timedelta(days=7))
        self.assertIn(amanha, feriados)
        self.assertFalse(app.eh_dia_util(amanha, feriados))


class TestSistema(Base):
    def test_seed_dashboard_e_calendario(self):
        with mock.patch.object(app, "sincronizar_feriados",
                               return_value={"ok": True, "feriados": 0}):
            dash = app.dashboard(self.conn)
        self.assertGreater(dash["demandas_abertas"], 0)
        self.assertEqual(len(dash["calendario"]), 14)
        self.assertIn("conta", dash["comparacao"])
        self.assertIn("fonte", dash["feriados_status"])

    def test_criar_e_mover_demanda(self):
        resultado, status = app.mover_demanda(self.conn, 4, "fazendo", "Gestor da expedição")
        self.assertEqual(status, 200)
        historico = app.linhas(
            self.conn, "SELECT * FROM historico_status WHERE demanda_id=4")
        self.assertEqual(historico[-1]["status_para"], "fazendo")

    def test_cerimonias_e_capacidade_sprint(self):
        with mock.patch.object(app, "sincronizar_feriados",
                               return_value={"ok": True, "feriados": 0}):
            sprints = app.sprints_com_cerimonias(self.conn)
        tipos = {c["tipo"] for c in sprints[0]["cerimonias"]}
        self.assertEqual(tipos, {"planejamento", "refinamento", "diaria",
                                 "revisao", "retrospectiva"})
        self.assertGreater(sprints[0]["dias_uteis"], 0)
        self.assertGreater(sprints[0]["capacidade_horas"], 0)

    def test_rastreabilidade_e_versao(self):
        reqs = {r["codigo"]: r for r in app.requisitos_com_rastreio(self.conn)}
        self.assertEqual(reqs["RF03"]["versao_atual"], 2)
        self.assertEqual(len(reqs["RF03"]["versoes"]), 2)
        self.assertTrue(reqs["RF03"]["rastreio"][0]["teste"])

    def test_queries_sql_executam(self):
        with mock.patch.object(app, "sincronizar_feriados",
                               return_value={"ok": True, "feriados": 0}):
            app.planejar(self.conn)
        sql = (app.BASE / "database" / "queries.sql").read_text(encoding="utf-8")
        consultas = [c for c in sql.split(";") if "SELECT" in c.upper()]
        self.assertGreaterEqual(len(consultas), 10)
        for consulta in consultas:
            self.conn.execute(consulta).fetchall()

    def test_arquitetura_em_camadas(self):
        camadas = app.arquitetura(self.conn)
        self.assertEqual([c["camada"] for c in camadas],
                         ["estrategia", "processo", "dados", "aplicacao", "tecnologia"])
        self.assertTrue(all(c["componentes"] for c in camadas))


if __name__ == "__main__":
    unittest.main()
