"""Use synthetic responses only for runner behavior. Never publish them as measurements."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks/ollama"))
import pilot


class PilotTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        self.reply = dict(model="test:1", done=True, done_reason="stop", response="sample",
                          prompt_eval_count=10, eval_count=4, eval_duration=500000000,
                          load_duration=1, total_duration=500000005, prompt_eval_duration=4)

    def api(self, path, body=None):
        if path == "tags":
            return {"models": [{"name": "test:1", "digest": "abc"}]}
        if path == "show":
            return {}
        if path == "version":
            return {"version": "mock"}
        self.assertEqual(path, "generate")
        self.calls.append(body)
        return self.reply.copy()

    def test_counters_and_incomplete(self):
        req = pilot.request("test:1", "test")
        row, _ = pilot.measure(req, self.api)
        self.assertEqual((row["total_tokens"], row["tokens_s"], row["generation_s"]), (14, 8, .5))
        self.reply["done_reason"] = "length"
        self.assertEqual(pilot.measure(req, self.api)[0]["status"], "incomplete")
        del self.reply["eval_count"]
        with self.assertRaises(ValueError):
            pilot.measure(req, self.api)

    def test_private_pair_then_probes(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), \
                patch.object(pilot.runner, "evaluator") as check:
            path = Path(tmp) / "run"
            rows = pilot.run("test:1", path, api=self.api)
            check.assert_not_called()
            self.assertEqual([r["name"] for r in rows[:2]], ["source", "binary"])
            self.assertEqual(len(self.calls), 8)
            self.assertTrue(all(c["raw"] and c["options"]["num_predict"] == 1
                                for c in self.calls[3:]))
            self.assertTrue(all(not c["raw"] and c["prompt"].startswith(pilot.TASK)
                                for c in self.calls[1:3]))
            self.assertEqual(json.loads((path/"results.json").read_text())["rows"], rows)
            self.assertIn("untested", (path/"report.md").read_text())
            with self.assertRaises(FileExistsError):
                pilot.run("test:1", path, api=self.api)

    def test_interrupt_saves_no_invented_usage(self):
        def interrupted(path, body=None):
            if path == "generate" and self.calls:
                raise KeyboardInterrupt
            return self.api(path, body)

        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            dest = Path(tmp) / "run"
            with self.assertRaises(KeyboardInterrupt):
                pilot.run("test:1", dest, api=interrupted)
            row = json.loads((dest/"results.json").read_text())["rows"][0]
            self.assertEqual(row["status"], "interrupted")
            self.assertNotIn("total_tokens", row)

    def test_reject_model_change(self):
        self.reply["model"] = "different"
        with self.assertRaises(ValueError):
            pilot.measure(pilot.request("test:1", "x"), self.api)
        with self.assertRaises(ValueError):
            pilot.fingerprint("absent", self.api)


if __name__ == "__main__":
    unittest.main()
