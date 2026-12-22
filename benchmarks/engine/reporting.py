"""Paired descriptive results and pair-bootstrap confidence intervals."""
import csv
import json
import random
from pathlib import Path
from statistics import median

from .study import ARMS, load, save

METRICS = ("tokens", "ai_ms", "elapsed_ms")


def estimates(pairs):
    per_success = {}
    for arm in ARMS:
        rows = [p[arm] for p in pairs]
        wins = sum(r["status"] == "passed" for r in rows)
        per_success[arm] = {metric: sum(r[metric] for r in rows) / wins if wins else None
                            for metric in METRICS}
    s, b = per_success["source"], per_success["binary"]

    def ratio(key):
        return s[key] / b[key] if s[key] is not None and b[key] else None

    token_reduction = (100 * (1 - b["tokens"] / s["tokens"])
                       if s["tokens"] and b["tokens"] is not None else None)
    return per_success, {"token_reduction_pct": token_reduction,
                         "ai_speedup": ratio("ai_ms"), "delivery_speedup": ratio("elapsed_ms")}


def summary(pairs, exclusions, expected, bootstrap=2000):
    costs, metrics = estimates(pairs)
    arms = {}
    for arm in ARMS:
        rows = [p[arm] for p in pairs]
        wins = sum(r["status"] == "passed" for r in rows)
        counts = [len(r["attempts"]) for r in rows]
        attempts = [a for r in rows for a in r["attempts"]]
        usage = [a["usage"] for a in attempts if a.get("usage")]
        artifacts = [r["attempts"][-1]["validation"]["artifact_bytes"] for r in rows
                     if r["status"] == "passed" and r["attempts"][-1].get("validation", {}).get("artifact_bytes")]

        def usage_sum(key):
            return sum(u[key] for u in usage) if usage and all(u[key] is not None for u in usage) else None

        arms[arm] = {"passes": wins, "failures": len(rows) - wins,
                     "pass_rate": wins / len(rows) if rows else None,
                     "first_attempt_passes": sum(r["status"] == "passed" and n == 1
                                                 for r, n in zip(rows, counts)),
                     "attempts": sum(counts), "corrections": sum(max(0, n - 1) for n in counts),
                     "correction_tokens": sum(a["usage"]["total"] for r in rows for a in r["attempts"][1:]
                                              if a.get("usage")),
                     "totals": {m: sum(r[m] for r in rows) for m in METRICS},
                     "input_tokens": usage_sum("input"), "output_tokens": usage_sum("output"),
                     "cached_tokens": usage_sum("cached"), "reasoning_tokens": usage_sum("reasoning"),
                     "median_executable_bytes_on_pass": median(artifacts) if artifacts else None,
                     "per_success": costs[arm]}
    intervals = {}
    if len(pairs) >= 2 and bootstrap:
        rng = random.Random(20261222)
        samples = {m: [] for m in metrics}
        for _ in range(bootstrap):
            _, sample = estimates(rng.choices(pairs, k=len(pairs)))
            for m, value in sample.items():
                if value is not None:
                    samples[m].append(value)
        for m, values in samples.items():
            values.sort()
            intervals[m] = {"valid_resamples": len(values), "total_resamples": bootstrap,
                            "interval_95": [values[int(.025*(len(values)-1))],
                                            values[int(.975*(len(values)-1))]]
                            if len(values) >= .95 * bootstrap else None}
    both = [p for p in pairs if all(p[a]["status"] == "passed" for a in ARMS)]
    differences = {m: median([p["binary"][m]-p["source"][m] for p in both]) if both else None
                   for m in METRICS}
    return {"expected_pairs": expected, "complete_pairs": len(pairs), "excluded_pairs": exclusions,
            "arms": arms, "primary_metrics": metrics, "paired_both_passed": len(both),
            "median_paired_binary_minus_source_on_both_passed": differences,
            "pair_bootstrap": intervals}


def export(directory):
    plan = load(directory / "plan.json")
    pairs, exclusions = [], []
    export_rows = []
    for index in range(1, plan["config"]["pairs"] + 1):
        pair, missing = {}, {}
        for arm in ARMS:
            path = directory / f"pair-{index:03d}" / arm / "final.json"
            if not path.exists():
                missing[arm] = "not completed"
                continue
            row = load(path)
            if row["status"] not in ("passed", "failed"):
                missing[arm] = row.get("reason", "incomplete")
            pair[arm] = row
        if missing:
            exclusions.append({"pair": index, "reasons": missing,
                               "known_tokens": {a: r.get("tokens") for a, r in pair.items()}})
            continue
        pairs.append(pair)
        for arm, row in pair.items():
            export_rows.append({"pair": index, "arm": arm, **{m: row[m] for m in METRICS},
                                "passed": int(row["status"] == "passed")})
    result = summary(pairs, exclusions, plan["config"]["pairs"])
    save(directory / "summary.json", result)
    with (directory / "trials.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["pair", "arm", *METRICS, "passed"])
        writer.writeheader()
        writer.writerows(export_rows)
    def fmt(x):
        return "Unavailable" if x is None else f"{x:.3f}"
    lines = ["# Project Zero paired benchmark", "",
             f"Complete pairs: {len(pairs)}/{result['expected_pairs']}. Excluded or unfinished: {len(exclusions)}.",
             "", "| Metric | Source | Binary |", "| --- | ---: | ---: |"]
    for key in ("passes", "failures", "pass_rate", "attempts", "corrections", "correction_tokens"):
        lines.append(f"| {key} | {fmt(result['arms']['source'][key])} | {fmt(result['arms']['binary'][key])} |")
    for key in METRICS:
        lines.append(f"| {key} per successful build | {fmt(result['arms']['source']['per_success'][key])} | "
                     f"{fmt(result['arms']['binary']['per_success'][key])} |")
    lines.extend(["", "## Primary estimates", ""])
    for key, value in result["primary_metrics"].items():
        ci = result["pair_bootstrap"].get(key, {}).get("interval_95")
        lines.append(f"- {key}: {fmt(value)}" +
                     (f" (95% paired bootstrap interval {fmt(ci[0])}–{fmt(ci[1])})" if ci else ""))
    lines.extend(["", "Estimates include failed trials in complete pairs. Missing provider usage, "
                        "infrastructure errors and interrupted arms exclude the whole pair. "
                        "See summary.json for reasons and known costs. Trial records contain potentially "
                        "private model output; review before publishing. Small samples and unequal pass "
                        "rates limit conclusions.", ""])
    (directory / "report.md").write_text("\n".join(lines), encoding="utf-8")
    return result
