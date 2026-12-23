"""Validate CSV scope arithmetic and derive reproducible performance tables."""
import argparse
import csv
from collections import defaultdict
from pathlib import Path
from statistics import median

CATEGORIES = ("system_io", "hardware", "process_data", "model_rows", "core_detail",
              "display_calls", "other_tick", "between_ticks")
EXTRAS = ("tick", "draw", "cell", "scan", "aggregate", "filter", "dispatch")


def rows(path):
    with path.open(newline="") as f:
        return [{k: v if k in ("revision", "page") else int(v)
                 for k, v in r.items()} for r in csv.DictReader(f)]


def split(r):
    get = lambda k: r[k+"_ns"]
    parts = {
        "system_io": get("system") + get("io"),
        "hardware": get("hardware"),
        "process_data": get("process") - get("rows") - get("groups") - get("sweep"),
        "model_rows": get("rows") + get("groups") + get("sweep"),
        "core_detail": get("cores"),
        "display_calls": get("display"),
    }
    parts["other_tick"] = get("tick") - sum(parts.values())
    parts["between_ticks"] = r["thread_ns"] - get("tick")
    if min(parts.values()) < 0 or sum(parts.values()) != r["thread_ns"]:
        raise ValueError(f"Invalid partition {parts}")
    return parts


def total_cpu(rs):
    seconds = sum(r["elapsed_ns"] for r in rs)/1e9
    return [100 * sum(r[k]/r["hz"] for r in rs)/seconds for k in ("user_ticks", "system_ticks")]


def write(path, header, data):
    with path.open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(data)


def summarize(path):
    f = defaultdict(list)
    c = {}
    for r in rows(path/"frames.csv"):
        f[r["pair"],r["revision"],r["page"]].append(r)
    for r in rows(path/"controls.csv"):
        key = (r["pair"],r["revision"],r["page"])
        assert key not in c
        c[key] = r
    assert f.keys() == c.keys() and f
    pairs = sorted({k[0] for k in f})
    expected = {(p,r,g) for p in pairs for r in ("r13","r14") for g in ("Apps","Processor")}
    assert set(f) == expected
    trial_rows = []
    by_app = defaultdict(list)
    controls = defaultdict(list)
    profiles = defaultdict(list)
    for (pair, rev, page), rs in sorted(f.items()):
        assert [r["interval"] for r in rs] == list(range(1,len(rs)+1))
        assert all(r["tick_calls"] == 1 and r["scan_calls"] == (page == "Apps") for r in rs)
        assert all(r["process_calls"] == (page == "Apps") for r in rs)
        assert all(r["draw_calls"] == 0 if page == "Apps" else r["draw_calls"] >= 1 for r in rs)
        for r in rs:
            split(r)
        u,s = total_cpu([c[pair,rev,page]])
        pu,ps = total_cpu(rs)
        ms = sum(r["thread_ns"] for r in rs)/1e6/len(rs)
        wall = sum(r["elapsed_ns"] for r in rs)/1e9
        trial_rows.append([pair,rev,page,len(rs),f"{wall:.6f}",f"{u:.6f}",f"{s:.6f}",
                           f"{u+s:.6f}",f"{pu+ps:.6f}",f"{ms:.6f}"])
        key = (rev,page)
        by_app[key].extend(rs)
        controls[key].append((u,s))
        profiles[key].append(pu+ps)
    write(path/"trials.csv",
          "pair revision page intervals profile_wall_s control_user_pct control_kernel_pct control_cpu_pct profile_cpu_pct thread_ms_per_interval".split(),trial_rows)
    out = []
    for (rev,page),rs in sorted(by_app.items()):
        n = len(rs)
        fields = {k:sum(split(r)[k] for r in rs) for k in CATEGORIES}
        ns = sum(r["thread_ns"] for r in rs)
        med = median(u+s for u,s in controls[rev,page])
        prof = median(profiles[rev,page])
        u = median(u for u,s in controls[rev,page])
        s = median(s for u,s in controls[rev,page])
        out.append([rev,page,len(controls[rev,page]),n,f"{med:.6f}",f"{u:.6f}",f"{s:.6f}",
                    f"{prof:.6f}",f"{ns/n/1e6:.6f}",
                    *[f"{fields[k]/n/1e6:.6f}" for k in CATEGORIES],
                    *[f"{100*fields[k]/ns:.6f}" for k in CATEGORIES],
                    *[f"{sum(r[k+'_ns'] for r in rs)/n/1e6:.6f}" for k in EXTRAS]])
    write(path/"summary.csv",
          ["revision","page","pairs","intervals","median_control_cpu_pct","median_control_user_pct",
           "median_control_kernel_pct","median_profile_cpu_pct","mean_thread_ms",
           *[k+"_ms" for k in CATEGORIES],*[k+"_share_pct" for k in CATEGORIES],
           *[k+"_inclusive_ms" for k in EXTRAS]],out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",type=Path)
    summarize(ap.parse_args().directory)
