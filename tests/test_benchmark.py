"""Deterministic orchestration tests. No live model calls."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks"))
from engine import reporting, study

CONFIG = {"model": "snapshot", "expected_model": "snapshot", "image_id": "sha256:test",
          "pairs": 2, "attempts": 3, "seconds": 120, "tokens": 500, "output_tokens": 120,
          "temperature": None, "reasoning": None}


def response(text="artifact", total=50, model="snapshot"):
    return {"model": model, "status": "completed", "output": [
        {"type":"message", "role":"assistant", "content":[{"type":"output_text","text":text}]}],
        "usage": {"input_tokens": total-20, "output_tokens": 20, "total_tokens": total,
                  "input_tokens_details":{"cached_tokens":5},
                  "output_tokens_details":{"reasoning_tokens":10}}}


def valid(*args):
    return {"passed": True, "artifact_bytes": 100}


class EngineTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def provider(self, req, timeout):
        return response(), 4, None

    def arm(self, provider=None, evaluator=valid, **settings):
        return study.run_arm(self.root / "arm", {**CONFIG, **settings}, "binary",
                             "task", provider or self.provider, evaluator)

    def test_usage(self):
        self.assertEqual(study.usage(response())["total"], 50)
        self.assertEqual(study.usage(response())["reasoning"], 10)
        bad = response()
        bad["usage"]["total_tokens"] = 60
        self.assertIsNone(study.usage(bad))
        self.assertEqual(study.artifact_text(response("```hex\n00: ff\n```")), "00: ff")

    def test_retry_and_accounting(self):
        seen = []
        def provide(req, timeout):
            seen.append(req)
            return response(), 4, None
        def validate(*args):
            return valid() if len(seen) == 2 else {"passed": False, "diagnostic": "failure"}
        result = self.arm(provide, validate)
        self.assertEqual(result["status"], "passed")
        self.assertEqual(result["tokens"], 100)
        self.assertEqual(result["ai_ms"], 8)
        self.assertIn("failure", seen[1]["input"][-1]["content"])
        self.assertEqual(len(seen[0]["input"]), 1)
        self.assertEqual(len(seen[1]["input"]), 3)
        self.assertEqual(self.arm()["tokens"], 100)  # resume does not call provider

    def test_budget_limit(self):
        result = self.arm(lambda *_: (response(total=250), 4, None), tokens=200)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["tokens"], 250)
        self.assertNotIn("validation", result["attempts"][0])

    def test_missing_usage(self):
        self.assertEqual(self.arm(lambda *_: (None, 100, "timeout"))["status"], "incomplete")

    def test_wrong_model(self):
        self.assertEqual(self.arm(lambda *_: (response(model="different"), 4, None))["status"], "incomplete")

    def test_attempt_exhaustion(self):
        result = self.arm(evaluator=lambda *_: {"passed":False})
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["tokens"], 150)
        self.assertEqual(len(result["attempts"]), 3)

    def test_infrastructure_error(self):
        self.assertEqual(self.arm(evaluator=lambda *_: {"infrastructure_error":"Docker down"})["status"], "incomplete")

    def test_interrupted(self):
        study.save(self.root / "arm/started.json", {"arm": "binary"})
        self.assertEqual(self.arm()["status"], "incomplete")

    def test_order_report_and_exclusions(self):
        order = []
        def evaluate(image, arm, text, timeout):
            order.append(arm)
            return valid()
        study.save(self.root / "plan.json", {"config": CONFIG})
        study.run_study(self.root, CONFIG, {"source":"s","binary":"b"}, self.provider, evaluate)
        self.assertEqual(order, ["source","binary","binary","source"])
        result = reporting.export(self.root)
        self.assertEqual(result["complete_pairs"], 2)
        self.assertEqual(result["primary_metrics"]["token_reduction_pct"], 0)
        self.assertEqual(result["primary_metrics"]["ai_speedup"], 1)
        self.assertEqual(result["arms"]["source"]["cached_tokens"], 10)
        study.save(self.root / "pair-002/binary/final.json", {"status":"incomplete","reason":"usage"})
        result = reporting.export(self.root)
        self.assertEqual(result["complete_pairs"], 1)
        self.assertEqual(len(result["excluded_pairs"]), 1)
        self.assertEqual(len((self.root/"trials.csv").read_text().splitlines()), 3)

    def test_zero_success_and_cost_of_failures(self):
        def row(status, tokens):
            return {"status":status,"tokens":tokens,"ai_ms":4,"elapsed_ms":6,
                    "attempts":[{"usage":study.usage(response(total=tokens))}]}
        pairs = [{"source":row("passed",100),"binary":row("passed",50)},
                 {"source":row("passed",100),"binary":row("failed",100)}]
        result = reporting.summary(pairs, [], 2, bootstrap=200)
        self.assertEqual(result["primary_metrics"]["token_reduction_pct"], -50)
        self.assertEqual(result["arms"]["binary"]["pass_rate"], .5)
        pairs[0]["binary"]["status"] = "failed"
        self.assertIsNone(reporting.summary(pairs, [], 2, bootstrap=0)["primary_metrics"]["ai_speedup"])


if __name__ == "__main__":
    unittest.main()
