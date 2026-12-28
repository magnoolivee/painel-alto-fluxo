import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import app  # noqa: E402


class TestGestaoDemandas(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
        self.conn = app.init_db(self.tmp.name)

    def tearDown(self):
        self.conn.close()

    def test_seed_e_dashboard(self):
        dash = app.dashboard(self.conn)
        self.assertGreater(dash["sprint_ativa"]["total"], 0)
        self.assertEqual(dash["incidentes_criticos_abertos"], 1)
        self.assertTrue(dash["bloqueadas"])  # dependência não concluída

    def test_criar_e_mover_demanda(self):
        cur = self.conn.execute(
            "INSERT INTO demandas (projeto_id, tipo, titulo) VALUES (1,'tarefa','Nova')")
        self.conn.commit()
        self.conn.execute("UPDATE demandas SET status='concluido' WHERE id=?", (cur.lastrowid,))
        self.conn.commit()
        status = self.conn.execute(
            "SELECT status FROM demandas WHERE id=?", (cur.lastrowid,)).fetchone()[0]
        self.assertEqual(status, "concluido")

    def test_integridade_referencial(self):
        with self.assertRaises(Exception):
            self.conn.execute(
                "INSERT INTO demandas (projeto_id, tipo, titulo) VALUES (999,'tarefa','X')")
            self.conn.commit()

    def test_subconsulta_acima_da_media(self):
        rows = app.linhas(self.conn, """SELECT titulo FROM demandas
            WHERE pontos > (SELECT AVG(pontos) FROM demandas)""")
        self.assertTrue(rows)


if __name__ == "__main__":
    unittest.main()
