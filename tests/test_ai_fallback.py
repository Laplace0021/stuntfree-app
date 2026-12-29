import json
import os
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from ml_handoff.services.gemma_service import (
    CHAT_SYSTEM, SUMMARY_SYSTEM, GemmaService, GemmaUnavailable,
)


class Busy(Exception):
    code = 503


VALID = SimpleNamespace(text=json.dumps({
    "ringkasan": "Hasil mengikuti klasifikasi resmi.",
    "saran": ["Pantau pertumbuhan.", "Catat hasil.", "Kunjungi posyandu."],
    "kapan_ke_tenaga_kesehatan": "Konsultasikan bila ada keluhan.",
    "batasan": "Skrining bukan diagnosis.",
}))


class ModelFallbackTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ)
        env.start()
        self.addCleanup(env.stop)
        for key in ("GEMMA_MODEL", "GEMINI_MODEL", "GEMMA_FALLBACK_MODEL",
                    "GEMMA_LAST_RESORT_MODEL", "GEMMA_TIMEOUT_MS",
                    "CHAT_FALLBACK_MODEL", "SUMMARY_FALLBACK_MODEL"):
            os.environ.pop(key, None)
        self.svc = GemmaService()
        self.generate = Mock()
        self.svc._client = Mock(return_value=SimpleNamespace(
            models=SimpleNamespace(generate_content=self.generate)
        ))

    def recommend(self, *replies):
        self.generate.side_effect = replies
        return self.svc.generate_rekomendasi("Normal", 18, 82, 0, berat_kg=11)

    def test_primary_success(self):
        self.assertEqual(self.recommend(VALID)["model"], "gemma-4-26b-a4b-it")
        self.generate.assert_called_once()

    def test_transient_error_then_success(self):
        self.assertEqual(self.recommend(Busy(), VALID)["model"], "gemini-3.1-flash-lite")
        calls = self.generate.call_args_list
        self.assertEqual([c.kwargs["model"] for c in calls],
                         ["gemma-4-26b-a4b-it", "gemini-3.1-flash-lite"])
        for call in calls:
            options = call.kwargs["config"].http_options
            self.assertEqual(options.timeout, 10000)
            self.assertEqual(options.retry_options.attempts, 1)

    def test_validation_correction_only_uses_remaining_slot(self):
        bad = SimpleNamespace(text="invalid")
        self.assertEqual(self.recommend(bad, VALID)["model"], self.svc.fallback_model)
        self.assertIn("PERBAIKAN", self.generate.call_args.kwargs["config"].system_instruction)
        self.generate.reset_mock()
        self.assertTrue(self.recommend(TimeoutError(), bad)["degraded"])
        self.assertEqual(self.generate.call_count, 2)

    def test_503_does_not_loop(self):
        self.assertTrue(self.recommend(Busy(), Busy())["degraded"])
        self.assertEqual(self.generate.call_count, 2)

    def test_fallback_disabled_or_identical(self):
        for model in ("", self.svc.model_name):
            self.svc.fallback_model = model
            self.generate.reset_mock()
            self.assertTrue(self.recommend(Busy())["degraded"])
            self.generate.assert_called_once()

    def test_no_retry_on_permission_error(self):
        denied = Exception()
        denied.code = 403
        self.generate.side_effect = denied
        with self.assertRaises(GemmaUnavailable):
            self.svc._generate(CHAT_SYSTEM, {})
        self.generate.assert_called_once()

    def test_overrides_and_timeout_bounds(self):
        os.environ.update(GEMMA_TIMEOUT_MS="8000", CHAT_FALLBACK_MODEL="chat-test",
                          SUMMARY_FALLBACK_MODEL="summary-test")
        configured = GemmaService()
        configured._client = self.svc._client
        for system, expected in [(CHAT_SYSTEM, "chat-test"), (SUMMARY_SYSTEM, "summary-test")]:
            self.generate.side_effect = [Busy(), VALID]
            _, model = configured._generate_with_model(system, {}, system == SUMMARY_SYSTEM)
            self.assertEqual(model, expected)
            self.assertEqual(self.generate.call_args.kwargs["config"].http_options.timeout, 8000)
        for invalid in ("invalid", "0", "60000"):
            os.environ["GEMMA_TIMEOUT_MS"] = invalid
            self.assertEqual(GemmaService().timeout_ms, 10000)
