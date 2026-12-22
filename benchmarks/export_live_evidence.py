"""Export shareable R4 usage/timing evidence without raw provider responses."""
import argparse
import csv
import json
from pathlib import Path
import shutil

from engine.study import ARMS, load, save

VALIDATION_FIELDS = ("passed", "stage", "build_ms", "test_ms", "elapsed_ms",
                     "terminal_passed", "terminal_total", "gui_passed",
                     "artifact_bytes", "artifact_sha256")
MEASUREMENT_FIELDS = ("number", "requested_at", "received_at", "ai_ms", "usage",
                      "returned_model", "response_status", "response_id", "candidate_sha256")


def export(source, dest):
    dest.mkdir(parents=True, exist_ok=True)
    plan = load(source / "plan.json")
    for f in ("plan.json", "trials.csv", "summary.json", "report.md"):
        if (source / f).is_file():
            shutil.copyfile(source / f, dest / f)
    records = []
    for index in range(1, plan["config"]["pairs"] + 1):
        for arm in ARMS:
            path = source / f"pair-{index:03d}" / arm
            final_path = path / "final.json"
            final = load(final_path) if final_path.exists() else {"status": "unfinished"}
            attempts = []
            for file in sorted(path.glob("attempt-*/measurement.json")):
                measurement = load(file)
                public = {k: measurement[k] for k in MEASUREMENT_FIELDS if k in measurement}
                validation = measurement.get("validation")
                if isinstance(validation, dict):
                    public["validation"] = {k: validation[k] for k in VALIDATION_FIELDS
                                            if k in validation}
                    if validation.get("infrastructure_error"):
                        public["infrastructure_error"] = True
                if measurement.get("error"):
                    public["provider_error"] = True
                attempts.append(public)
            records.append({"pair": index, "arm": arm,
                            **{k: final[k] for k in ("status", "tokens", "ai_ms",
                                                      "elapsed_ms", "finished_at") if k in final},
                            "attempts": attempts})
    save(dest / "attempts.json", records)
    print(f"Exported measurement records for {len(records)} scheduled arms")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    export(args.source, args.destination)
