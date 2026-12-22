"""End-to-end orchestration smoke test with real container validation.

Fixture responses and artificial token counters are synthetic and never research data.
"""
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
from engine import reporting, runner, study
from test_benchmark import CONFIG, response

image = runner.image_id(sys.argv[1])
config = {**CONFIG, "image_id": image, "pairs": 1, "seconds": 240}
fixtures = {"source": (ROOT/"tests/benchmark_fixture.c").read_text(),
            "binary": (ROOT/"pz001/calculator.hex").read_text()}

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    study.save(root/"plan.json", {"config":config, "synthetic":True})
    seen = {"source":0,"binary":0}
    def mock(req, timeout):
        arm = req["input"][0]["content"]
        seen[arm] += 1
        return response("invalid" if seen[arm] == 1 else fixtures[arm]), 10, None
    study.run_study(root, config, {a:a for a in fixtures}, mock, runner.evaluator)
    result = reporting.export(root)
    print((root/"report.md").read_text())
    for arm in fixtures:
        row = study.load(root/"pair-001"/arm/"final.json")
        if row["status"] != "passed":
            print(row)
            raise SystemExit(f"{arm} failed")
        assert len(row["attempts"]) == 2
        final = row["attempts"][-1]["validation"]
        assert final["terminal_passed"] == 127 and final["gui_passed"]
    assert result["complete_pairs"] == 1
