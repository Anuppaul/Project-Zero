"""Summarize completed paired trials, including failed attempts."""
import csv
import sys
from decimal import Decimal
from collections import defaultdict

arms = ("source", "binary")
trials = defaultdict(dict)
with open(sys.argv[1], newline="", encoding="utf-8") as stream:
    for row in csv.DictReader(stream):
        key, arm = row["pair"].strip(), row["arm"]
        if not key or arm not in arms or arm in trials[key] or row["passed"] not in ("0", "1"):
            raise ValueError(row)
        tokens = int(row["tokens"])
        ai, elapsed = map(Decimal, (row["ai_ms"], row["elapsed_ms"]))
        if not (tokens > 0 and ai.is_finite() and elapsed.is_finite() and 0 < ai <= elapsed):
            raise ValueError(row)
        trials[key][arm] = (tokens, ai, elapsed, int(row["passed"]))
if not trials or any(len(pair) != 2 for pair in trials.values()):
    sys.exit("Need complete source/binary pairs")
cost = {}
for arm in arms:
    totals = [sum(col) for col in zip(*(pair[arm] for pair in trials.values()))]
    wins = totals[-1]
    print(f"{arm}: {wins}/{len(trials)} passed, {totals[0]} tokens spent")
    if wins:
        cost[arm] = [Decimal(n)/wins for n in totals[:3]]
        print("Per success (tokens, AI ms, elapsed ms):", *(f"{v:.2f}" for v in cost[arm]))
if len(cost) != 2:
    sys.exit("No comparison with zero successful builds in either arm")
s, b = cost["source"], cost["binary"]
print(f"Token reduction: {100*(1-b[0]/s[0]):.2f}%")
print(f"AI speedup: {s[1]/b[1]:.2f}x")
print(f"End-to-end speedup: {s[2]/b[2]:.2f}x")
