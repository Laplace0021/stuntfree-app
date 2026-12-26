import json
import unittest
from unittest.mock import patch

from app.services.gemma_service import gemma_service


class ScreeningSummaryTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "ringkasan": "Hasil skrining perlu dipantau.",
            "saran": ["Pantau pertumbuhan.", "Catat hasilnya.", "Kunjungi posyandu."],
            "kapan_ke_tenaga_kesehatan": "Konsultasikan bila ada keluhan.",
            "batasan": "Skrining bukan diagnosis.",
            "menu": [{"waktu": time, "menu": "Nasi dan telur", "tekstur": "Lunak"}
                     for time in ("Pagi", "Siang", "Malam")],
            "catatan": "Sesuaikan dengan alergi anak.",
        }

    def generate(self, age):
        with patch.object(gemma_service, "_generate_with_model",
                          return_value=(json.dumps(self.data), "test-model")) as model:
            result = gemma_service.screening_summary(age, "Normal")
        self.assertEqual(model.call_args.args[1], {"usia_bulan": age, "official_category": "Normal"})
        return result

    def test_summary_includes_menu_and_actual_model(self):
        result = self.generate(18)
        self.assertFalse(result["degraded"])
        self.assertEqual(result["model"], "test-model")
        self.assertEqual(result["menu"], self.data["menu"])

    def test_infant_ignores_generated_menu(self):
        result = self.generate(5)
        self.assertFalse(result["degraded"])
        self.assertEqual(result["menu"], [])
        self.assertIn("ASI", result["catatan"])

    def test_incomplete_menu_rejected(self):
        self.data["menu"].pop()
        self.assertTrue(self.generate(18)["degraded"])

    def test_invalid_ai_response(self):
        with patch.object(gemma_service, "_generate_with_model", return_value=("oops", "test")):
            self.assertTrue(gemma_service.screening_summary(18, "Normal")["degraded"])
