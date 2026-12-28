import sys, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
import app

class TestMotor(unittest.TestCase):
    def test_sla_pula_fim_de_semana_e_feriado(self):
        # sexta 2026-12-25; feriado segunda 2026-12-28; 2 dias úteis -> quarta 30
        r = app.somar_dias_uteis(date(2026, 12, 25), 2, {date(2026, 12, 28)})
        self.assertEqual(r, date(2026, 12, 30))

    def test_contrato_json_classificacao(self):
        self.assertTrue(app.validar_classificacao({"categoria": "Bug", "urgencia": "Alta"}))
        self.assertFalse(app.validar_classificacao({"categoria": "texto solto"}))
        self.assertFalse(app.validar_classificacao("Bug urgente"))

    def test_classificador_regras(self):
        self.assertEqual(app.classificar_regras("erro urgente, sistema parado"),
                         {"categoria": "Bug", "urgencia": "Alta"})

    def test_schema_e_relatorios_executam(self):
        conn = app.db()
        sql = (app.BASE / "database/relatorios.sql").read_text(encoding="utf-8")
        for consulta in [c for c in sql.split(";") if "SELECT" in c]:
            conn.execute(consulta).fetchall()  # não pode quebrar

if __name__ == "__main__":
    unittest.main()
