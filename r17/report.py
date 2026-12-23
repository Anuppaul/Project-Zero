"""Reproduce paired medians and the chart from the recorded Apps windows."""
import argparse,csv
from pathlib import Path
from statistics import median

def read(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))

def cpu(r,key=None):
    if key and not r[key]:
        return None
    ticks=int(r[key]) if key else int(r["user_ticks"])+int(r["system_ticks"])
    return ticks*1e11/int(r["hz"])/int(r["elapsed_ns"])

def summarize(path):
    data=read(path/"samples.csv")
    revisions=["r13","r14","r16"]
    levels=sorted({int(r["workers"]) for r in data})
    rounds=sorted({int(r["round"]) for r in data})
    if not data or rounds!=list(range(1,len(rounds)+1)):
        raise ValueError("Missing rounds")
    lookup={}
    for r in data:
        n,i,rev=int(r["workers"]),int(r["round"]),r["revision"]
        key=n,i,rev
        if key in lookup or rev!=revisions[(int(r["position"])+i-2)%3]:
            raise ValueError(key)
        if int(r["visible_pids"])<n+1 or int(r["elapsed_ns"])<4_990_000_000:
            raise ValueError("Invalid workload")
        if any(int(r[k])<0 for k in ("system_ticks","user_ticks","rss_KiB","pss_KiB")):
            raise ValueError("Invalid measurement")
        lookup[key]=r
    if len(data)!=len(levels)*len(rounds)*3:
        raise ValueError("Unpaired samples")
    rows=[]
    pairs=[]
    for n in levels:
        for i in rounds:
            cpus=[cpu(lookup[n,i,rev]) for rev in revisions]
            pairs.append([n,i,*[f"{v:.6f}" for v in (*cpus,cpus[2]-cpus[1],cpus[2]-cpus[0])]])
        for rev in revisions:
            rs=[lookup[n,i,rev] for i in rounds]
            c=[cpu(r) for r in rs]
            def med(k):
                return median(float(r[k]) for r in rs)
            def service(k):
                v=[cpu(r,k) for r in rs]
                return "" if None in v else f"{median(v):.6f}"
            rows.append([n,rev,len(rs),f"{median(c):.6f}",f"{min(c):.6f}",f"{max(c):.6f}",
                         sum(x<1 for x in c),f"{med('rss_KiB')/1024:.4f}",f"{med('pss_KiB')/1024:.4f}",
                         f"{med('startup_ms'):.3f}",sum(float(r["startup_ms"])<500 for r in rs),
                         service("display_ticks"),service("compositor_ticks")])
    for name,header,out in [
        ("summary","workers revision trials median_cpu_pct min_cpu_pct max_cpu_pct below_1pct median_RSS_MiB median_PSS_MiB median_startup_ms below_500ms display_median_cpu_pct compositor_median_cpu_pct",rows),
        ("paired","workers round r13_cpu_pct r14_cpu_pct r16_cpu_pct r16_minus_r14_pp r16_minus_r13_pp",pairs)]:
        with (path/(name+".csv")).open("w",newline="") as f:
            w=csv.writer(f,lineterminator="\n")
            w.writerow(header.split())
            w.writerows(out)
    draw(path,rows,levels)

def draw(path,rows,levels):
    bottom=108+len(levels)*104
    high=max(1.2,max(float(r[3]) for r in rows)*1.16)
    factor=510/high
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 {bottom}" width="940" height="{bottom}" role="img" aria-labelledby="title desc">',
         '<title id="title">Resources CPU scaling by process population</title>',
         '<desc id="desc">Median whole-process CPU of the Apps page. Bars share a zero baseline. One logical CPU equals 100 percent.</desc>',
         f'<rect width="940" height="{bottom}" rx="12" fill="white"/>',
         '<g font-family="system-ui,sans-serif" fill="#182437">',
         '<text x="22" y="31" font-size="20" font-weight="bold">R17 · Apps view under increasing process counts</text>',
         '<text x="22" y="55" font-size="14">Workers</text><text x="115" y="55" font-size="14">Build</text><text x="185" y="55" font-size="14">Median CPU (% of one core)</text>',
         '<text x="770" y="55" font-size="14">PSS (MiB)</text><text x="854" y="55" font-size="14">Start (ms)</text>']
    for i,r in enumerate(rows):
        y=72+(i//3)*104+(i%3)*27
        width=float(r[3])*factor
        color=("#64748b","#306cb7","#16805d")[i%3]
        if i%3==0:
            svg.append(f'<text x="24" y="{y+42}" font-size="17" font-weight="bold">{r[0]}</text>')
        svg.append(f'<text x="115" y="{y+14}" font-size="14">{r[1].upper()}</text><rect x="185" y="{y}" width="{width:.2f}" height="18" rx="3" fill="{color}"/><text x="{193+width:.2f}" y="{y+14}" font-size="13">{float(r[3]):.3f}%</text><text x="776" y="{y+14}" font-size="14">{float(r[8]):.2f}</text><text x="860" y="{y+14}" font-size="14">{float(r[9]):.1f}</text>')
    svg.extend([f'<path d="M{185+factor:.2f} 61 V{bottom-48}" stroke="#a52624" stroke-dasharray="4 4"/>',
                f'<text x="{185+factor:.2f}" y="{bottom-24}" fill="#a52624" text-anchor="middle" font-size="13">1% target</text></g></svg>'])
    (path/"scaling.svg").write_text("\n".join(svg)+"\n")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("directory",type=Path)
    summarize(ap.parse_args().directory)
