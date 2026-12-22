"""Run trusted reference fixtures only in the PZ-002 Docker evaluator."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "benchmarks"))
from engine import runner

image = runner.image_id(sys.argv[1])
for arm, file in [("source", "benchmarks/pz002-size/calculator.c"), ("binary", "pz002/calculator.hex")]:
    result = runner.evaluator(image, arm, (ROOT / file).read_text(), 180)
    print(arm, result)
    if not result.get("passed"):
        raise SystemExit("Fixture failed")
