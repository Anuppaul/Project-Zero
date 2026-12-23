"""Independent integrity checks for the recorded R17 study."""
from pathlib import Path
import csv,statistics
root=Path(__file__).resolve().parent/"run"
def records(name):
    with (root/name).open() as f:
        return list(csv.DictReader(f))
raw=records("samples.csv")
assert len(raw)==27 and not (root/"stderr.log").read_bytes()
for n in (40,128,256):
    for rev in ("r13","r14","r16"):
        items=[r for r in raw if int(r["workers"])==n and r["revision"]==rev]
        assert sorted(int(r["position"]) for r in items)==[1,2,3]
        assert sorted(int(r["round"]) for r in items)==[1,2,3]
        for r in items:
            assert int(r["visible_pids"])>=n and int(r["elapsed_ns"])>=15_000_000_000
            assert int(r["peak_sampled_rss_KiB"])>=int(r["rss_KiB"])>=int(r["pss_KiB"])>0
            assert float(r["startup_ms"])>0
        summary=next(r for r in records("summary.csv") if int(r["workers"])==n and r["revision"]==rev)
        pct=[100*(int(r["user_ticks"])+int(r["system_ticks"]))/int(r["hz"])/(int(r["elapsed_ns"])/1e9) for r in items]
        assert abs(statistics.median(pct)-float(summary["median_cpu_pct"]))<=.000001
        assert int(summary["below_1pct"])==sum(x<1 for x in pct)
print("27 recorded Apps windows across three populations, matched order, CPU medians and memory bounds PASS")
phases=records("interaction.csv")
assert [r["phase"] for r in phases]==["Processes","Churn","Typing","Processor","Memory","GPU","Drive","Network","Battery","Snapshots"]
for r in phases:
    assert int(r["workers"])==256 and int(r["native_wall_ns"])>=7_900_000_000
    assert int(r["native_cpu_ns"])>0
    assert abs(float(r["native_cpu_pct"])-100*int(r["native_cpu_ns"])/int(r["native_wall_ns"]))<.000001
    assert int(r["rss_KiB"])>=int(r["pss_KiB"])>0
print("10 R16 interaction windows, native clock arithmetic and memory bounds PASS")
events=records("events.csv")
a,b=[int(next(r for r in events if r["event"]==e)["elapsed_us"]) for e in ("pause","resume")]
samples=[int(r["elapsed_us"]) for r in events if r["event"]=="sample"]
assert not any(a<t<b for t in samples)
assert all(int(r["raw_process_rows"])>=256 for r in events)
assert len({int(r["raw_process_rows"]) for r in events if a<=int(r["elapsed_us"])<=b})==1
filters=[int(r["visible_process_rows"]) for r in events if r["event"]=="filter"]
assert 0 in filters and max(filters)>=256 and any(0<v<256 for v in filters)
for times in ([t for t in samples if t<a],[t for t in samples if t>b]):
    gaps=[(y-x)/1000 for x,y in zip(times,times[1:])]
    assert len(gaps)>=4 and 850<statistics.median(gaps)<1250
    print(f"Median sample interval {statistics.median(gaps):.3f} ms")
print("Frozen search, row counts and refresh PASS")
