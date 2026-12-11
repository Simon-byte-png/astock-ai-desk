import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import warnings
from http.server import ThreadingHTTPServer
from unittest.mock import patch

APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO_ROOT = os.path.dirname(APP_ROOT)
sys.path.insert(0, APP_ROOT)

from lib import agents, backtest, llm, market, portfolio  # noqa: E402
import server  # noqa: E402


def _localhost_json(url, timeout=5):
    """对 127.0.0.1 发请求时强制绕过 HTTP(S)_PROXY，避免本机代理干扰。"""
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(req, timeout=timeout) as resp:
        body = resp.read().decode("utf-8")
        return resp.status, json.loads(body)


class GateCheckTests(unittest.TestCase):
    def test_rejects_perfunctory_answers(self):
        result = agents.gate_check({
            "why_company": "想买",
            "evidence_against": "不知道",
            "loss_plan": "随便",
        })
        self.assertFalse(result["passed"])
        self.assertTrue(result["follow_up"])

    def test_accepts_specific_answers_without_model_key(self):
        answers = {
            "why_company": "我想核验公司最近三年的经营现金流是否持续改善",
            "evidence_against": "如果利润增长但经营现金流连续恶化，我会推翻判断",
            "loss_plan": "只用模拟资金的百分之十，并在复盘里记录证据错在哪里",
        }
        with patch.object(llm, "DEEPSEEK_KEY", ""), patch.object(llm, "STEP_KEY", ""):
            result = agents.gate_check(answers)
        self.assertTrue(result["passed"])


class PortfolioTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        portfolio.DATA_DIR = self.temp.name
        portfolio.DB_PATH = os.path.join(self.temp.name, "test.db")
        portfolio._INITIALIZED = False
        self.user_id = portfolio.ensure_user()
        self.quote = {
            "code": "600519", "name": "测试公司", "price": 10.0, "as_of": "2026-07-23",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_buy_and_sell_are_recorded(self):
        answers = {
            "why_company": "研究现金流",
            "evidence_against": "现金流恶化",
            "loss_plan": "限制模拟仓位",
        }
        with patch("lib.portfolio.market.quote", return_value=self.quote):
            after_buy = portfolio.place_order(
                self.user_id, "600519", "buy", 100, answers, "🙂"
            )
            self.assertEqual(after_buy["cash"], 99000.0)
            self.assertEqual(after_buy["positions"][0]["qty"], 100)

            after_sell = portfolio.place_order(
                self.user_id, "600519", "sell", 40, answers, "😌"
            )
            self.assertEqual(after_sell["cash"], 99400.0)
            self.assertEqual(after_sell["positions"][0]["qty"], 60)
            self.assertEqual(len(after_sell["decisions"]), 2)

    def test_buy_requires_board_lot(self):
        with patch("lib.portfolio.market.quote", return_value=self.quote):
            with self.assertRaisesRegex(ValueError, "100股"):
                portfolio.place_order(self.user_id, "600519", "buy", 1, {}, "")

    def test_now_uses_z_suffix_without_utcnow_warning(self):
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            stamp = portfolio._now()
        self.assertTrue(stamp.endswith("Z"))
        self.assertRegex(stamp, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        deprecations = [
            w for w in caught
            if issubclass(w.category, DeprecationWarning)
            and "utcnow" in str(w.message).lower()
        ]
        self.assertEqual(deprecations, [])


class LlmFallbackTests(unittest.TestCase):
    def test_primary_failure_falls_back_to_step(self):
        calls = []

        def fake_stream(provider, *args, **kwargs):
            calls.append(provider)
            if provider == "deepseek":
                raise RuntimeError("primary unavailable")
            return "备用通道正常"

        with patch.object(llm, "DEEPSEEK_KEY", "test"), \
                patch.object(llm, "STEP_KEY", "test"), \
                patch.object(llm, "_stream_chat", side_effect=fake_stream), \
                patch.object(llm.time, "sleep", return_value=None):
            text = llm.chat("system", "user", retries=1)
        self.assertEqual(text, "备用通道正常")
        self.assertEqual(calls, ["deepseek", "step"])

    def test_status_never_contains_api_key(self):
        status = str(llm.provider_status())
        self.assertNotIn("api_key", status.lower())
        self.assertNotIn("token", status.lower())


class SnapshotAndBacktestTests(unittest.TestCase):
    def test_classroom_snapshot_fallback_when_offline(self):
        with patch.object(market, "_get", return_value=None):
            quote = market.quote("600519")
        self.assertIsInstance(quote, dict)
        self.assertTrue(quote.get("classroom_mode"))
        self.assertEqual(quote.get("code"), "600519")
        self.assertGreater(float(quote.get("price") or 0), 0)

    def test_backtest_works_from_snapshot_klines(self):
        with patch.object(market, "_get", return_value=None):
            result = backtest.backtest("601318", "ma")
        self.assertNotIn("error", result)
        self.assertEqual(result["code"], "601318")
        self.assertIn("metrics", result)
        self.assertIn("total_return_pct", result["metrics"])
        self.assertGreaterEqual(result["bars"], 40)


class RunEntrypointTests(unittest.TestCase):
    def test_run_py_help(self):
        script = os.path.join(REPO_ROOT, "run.py")
        completed = subprocess.run(
            [sys.executable, script, "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        combined = completed.stdout + completed.stderr
        self.assertIn("--host", combined)
        self.assertIn("--port", combined)
        self.assertIn("--open", combined)


class ApiEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls._port = cls._httpd.server_address[1]
        cls._thread = threading.Thread(target=cls._httpd.serve_forever, daemon=True)
        cls._thread.start()
        cls._base = f"http://127.0.0.1:{cls._port}"

    @classmethod
    def tearDownClass(cls):
        cls._httpd.shutdown()
        cls._httpd.server_close()

    def test_diag_returns_json_without_keys(self):
        with patch.object(llm, "DEEPSEEK_KEY", ""), patch.object(llm, "STEP_KEY", ""), \
                patch.dict(llm.PROVIDERS, {
                    "deepseek": {"base": llm.DEEPSEEK_BASE, "key": ""},
                    "step": {"base": llm.STEP_BASE, "key": ""},
                }, clear=False):
            # provider_status 读模块级 KEY；同步清空以保证诊断走离线分支
            status, payload = _localhost_json(f"{self._base}/api/diag")
        self.assertEqual(status, 200)
        self.assertIn("providers", payload)
        self.assertFalse(payload.get("ok"))
        self.assertTrue(payload.get("offline_features_ok"))
        self.assertNotIn("sk-", json.dumps(payload))

    def test_health_and_backtest_endpoints(self):
        status, health = _localhost_json(f"{self._base}/health")
        self.assertEqual(status, 200)
        self.assertTrue(health.get("ok"))

        with patch.object(market, "_get", return_value=None):
            status, payload = _localhost_json(
                f"{self._base}/api/backtest?code=601318&strategy=ma"
            )
        self.assertEqual(status, 200)
        self.assertNotIn("error", payload)
        self.assertEqual(payload.get("strategy"), "ma")
        self.assertIn("metrics", payload)

    def test_quote_falls_back_to_classroom_snapshot(self):
        with patch.object(market, "_get", return_value=None):
            status, payload = _localhost_json(f"{self._base}/api/quote?code=600519")
        self.assertEqual(status, 200)
        self.assertEqual(payload["quote"]["code"], "600519")
        self.assertTrue(payload["quote"].get("classroom_mode"))


if __name__ == "__main__":
    unittest.main()
