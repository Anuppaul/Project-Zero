"""Validate the full paired series and print per-launch and aggregate results."""
import csv
from pathlib import Path
from statistics import median
import sys

root = Path(sys.argv[1])
pairs, seconds = map(int, sys.argv[2:] or (6, 8))
with (root / "samples.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == (pairs + 1) * 2 * (seconds + 1)
values = {"ubuntu": [], "r11": []}
print("pair,app,startup_ms,pss_MiB,rss_MiB,cpu_one_core_pct")
for i in range(pairs + 1):
    for app in values:
        batch = [r for r in rows if int(r["pair"]) == i and r["app"] == app]
        assert [int(r["sample"]) for r in batch] == list(range(seconds + 1))
        first, last = batch[0], batch[-1]
        assert all(r["position"] == ("1" if (app == "ubuntu") == bool(i % 2) else "2")
                   for r in batch)
        assert all(len({r[key] for r in batch}) == 1 for key in
                   ["startup_ms", "processes", "hz"])
        elapsed = float(last["elapsed_s"]) - float(first["elapsed_s"])
        ticks = int(last["ticks"]) - int(first["ticks"])
        assert elapsed > 0 and ticks >= 0
        if i == 0:
            continue
        result = [float(first["startup_ms"]),
                  median(int(r["pss_KiB"]) for r in batch)/1024,
                  median(int(r["rss_KiB"]) for r in batch)/1024,
                  ticks * 100 / int(first["hz"]) / elapsed]
        values[app].append(result)
        print(i, app, *(f"{v:.4f}" for v in result), sep=",")
for op in (min, max, median):
    for app, records in values.items():
        print(op.__name__, app, *(f"{op(v):.4f}" for v in zip(*records)), sep=",")
