"""Exercise the frozen R16 ELF with live changes, then verify a native event trace."""
import argparse,csv,os,subprocess as sp,tempfile,time
from pathlib import Path
from native import stamp
from scale import population,window,xdo,ROOT,HZ,stats,mem

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--workers",type=int,default=256)
    ap.add_argument("--cycles",type=int,default=6)
    ap.add_argument("--screens",action="store_true",help="Capture test windows. Use only with disposable process data.")
    a=ap.parse_args()
    if not (32<=a.workers<=320 and a.cycles>=3):
        ap.error("32–320 workers, at least 3 cycles")
    a.out.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory() as tmp, population(a.workers) as check, (a.out/"interaction.log").open("xb") as log:
        exe=Path(tmp)/"resources"
        with exe.open("wb") as f:
            sp.run(["python3",ROOT/"r16/build_probe.py","r16","--mode","events"],stdout=f,check=True)
        exe.chmod(0o700)
        with (a.out/"interaction.csv").open("x") as f:
            wr=csv.writer(f,lineterminator="\n")
            wr.writerow("phase workers elapsed_ns user_ticks system_ticks hz rss_KiB pss_KiB tick_cpu_pct native_cpu_ns native_wall_ns native_cpu_pct".split())
            with window(ROOT/"r16/resources",log) as (p,w,startup):
                xdo("mousemove","--window",w,70,130,"click",1)
                time.sleep(3)
                def phase(name,action):
                    check()
                    u,s=stats(p.pid)
                    b=time.monotonic_ns()
                    c0,w0=stamp(p.pid)
                    action()
                    c1,w1=stamp(p.pid)
                    t=time.monotonic_ns()-b
                    u2,s2=stats(p.pid)
                    rss,pss=mem(p.pid)
                    check()
                    wr.writerow([name,a.workers,t,u2-u,s2-s,HZ,rss,pss,f"{(u2-u+s2-s)*1e11/HZ/t:.6f}",c1-c0,w1-w0,f"{100*(c1-c0)/(w1-w0):.6f}"])
                    f.flush()
                    if a.screens:
                        (a.out/"screens").mkdir(exist_ok=True)
                        sp.run(["import","-window",w,"-strip",a.out/"screens"/(name+".png")],check=True)
                def churn():
                    for i in range(a.cycles):
                        with population(12):
                            time.sleep(1.35)
                        time.sleep(1.35)
                def typing():
                    for i in range(a.cycles):
                        xdo("key","ctrl+a","BackSpace")
                        xdo("type","--delay",100,("pz17-00","resources","unknown-pz17")[i%3])
                        time.sleep(.9)
                phase("Processes",lambda: time.sleep(15))
                phase("Churn",churn)
                xdo("key","ctrl+f")
                time.sleep(.7)
                phase("Typing",typing)
                xdo("key","ctrl+a","BackSpace")
                time.sleep(.5)
                xdo("key","ctrl+f")
                time.sleep(.8)
                for page,y in (("Processor",188),("Memory",254),("GPU",328),("Drive",397),("Network",462),("Battery",532),("Snapshots",602)):
                    xdo("mousemove","--window",w,70,y,"click",1)
                    time.sleep(2)
                    phase(page,lambda:time.sleep(8))
                xdo("key","F9")
                time.sleep(1)
                xdo("key","F10")
                time.sleep(1)
                rows=(Path(os.environ["XDG_DATA_HOME"])/"project-zero/latest.csv").read_text().splitlines()
                assert len(rows)>=2 and len(rows[-1].split(","))==6
                print("Snapshot export PASS",flush=True)
        with (a.out/"events.csv").open("x") as f:
            sp.run(["python3",ROOT/"r14/trace_events.py",exe],stdout=f,stderr=log,check=True)
        records=list(csv.DictReader((a.out/"events.csv").open()))
        samples=[r for r in records if r["event"]=="sample"]
        assert min(int(r["raw_process_rows"]) for r in samples)>=a.workers
        print("High-population search, pause and resume PASS",flush=True)
if __name__=="__main__":
    main()
