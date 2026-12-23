"""Deterministic summary of complete paired performance windows and native counters."""
import argparse
from collections import defaultdict
import csv
from pathlib import Path
from statistics import median

REVISIONS=("r13","r14","r16")
PAGES=("Apps","Processor")


def load(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def write(path,header,rows):
    with path.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


def summary(directory):
    raw=load(directory/"samples.csv")
    pairs={int(r["pair"]) for r in raw}
    wanted={(p,r,g) for p in pairs for r in REVISIONS for g in PAGES}
    keys=[(int(r["pair"]),r["revision"],r["page"]) for r in raw]
    assert len(keys)==len(set(keys)) and set(keys)==wanted
    assert len({r["sleepers"] for r in raw})==1
    apps=defaultdict(list)
    for r in raw:
        wall=int(r["elapsed_ns"])/1e9
        hz=int(r["hz"])
        u=int(r["user_ticks"]); s=int(r["system_ticks"])
        r["cpu"]=100*(u+s)/hz/wall
        r["xserver"]=100*(int(r["xserver_user_ticks"])+int(r["xserver_system_ticks"]))/hz/wall if r["xserver_user_ticks"] else None
        apps[r["revision"],r["page"]].append(r)
    results=[]
    for rev in REVISIONS:
        for page in PAGES:
            rs=apps[rev,page]; cpus=[r["cpu"] for r in rs]
            x=[r["xserver"] for r in rs if r["xserver"] is not None]
            results.append([rev,page,len(rs),rs[0]["sleepers"],
                            f"{median(cpus):.6f}",f"{min(cpus):.6f}",f"{max(cpus):.6f}",
                            sum(c<1 for c in cpus),f"{median(float(r['startup_ms']) for r in rs):.3f}",
                            f"{median(int(r['rss_KiB']) for r in rs)/1024:.6f}",
                            f"{median(int(r['pss_KiB']) for r in rs)/1024:.6f}",
                            int(rs[0]["executable_bytes"]),f"{median(x):.6f}" if x else ""])
    write(directory/"summary.csv",
          "revision page trials sleepers median_cpu_pct min_cpu_pct max_cpu_pct below_1pct median_startup_ms median_RSS_MiB median_PSS_MiB executable_bytes median_xserver_cpu_pct".split(),results)
    paired=[]
    for p in sorted(pairs):
        for page in PAGES:
            found={r["revision"]:r for r in raw if int(r["pair"])==p and r["page"]==page}
            a,b,c=(found[r]["cpu"] for r in REVISIONS)
            paired.append([p,page,f"{a:.6f}",f"{b:.6f}",f"{c:.6f}",f"{b-c:.6f}",f"{a-c:.6f}"])
    write(directory/"paired.csv","pair page r13_cpu_pct r14_cpu_pct r16_cpu_pct r14_minus_r16_pp r13_minus_r16_pp".split(),paired)


def counts(path):
    raw=load(path)
    metrics=("label_attempt","label_set","cell_attempt","cell_set","plot_attempt","plot_queue",
             "status_update","live_tick","process_scan","draw_callback")
    groups=defaultdict(list)
    for r in raw:
        groups[r["revision"],r["page"]].append(r)
    assert set(groups)=={(r,g) for r in ("r14","r16") for g in PAGES}
    result=[]
    for (rev,page),rs in sorted(groups.items()):
        assert len(rs)==len(groups["r14","Apps"])
        assert all(int(r["sample_delta"])==int(r["live_tick"])==1 for r in rs)
        totals=[sum(int(r[k]) for r in rs) for k in metrics]
        result.append([rev,page,len(rs),*totals,
                       totals[0]-totals[1],totals[2]-totals[3],totals[4]-totals[5]])
    write(path.with_name("counter-summary.csv"),["revision","page","intervals",*metrics,
          "label_skipped","cell_skipped","plot_skipped"],result)


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory",type=Path)
    ap.add_argument("--counters",type=Path)
    a=ap.parse_args()
    summary(a.directory)
    if a.counters:
        counts(a.counters)
