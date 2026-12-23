"""External, paired X11 observer. Launch only in a disposable private display."""
import argparse
import csv
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

ROOT = Path(__file__).resolve().parent.parent
HZ = os.sysconf("SC_CLK_TCK")
REVISIONS = ("r13","r14","r16")
PAGES = (("Apps",85),("Processor",188))


def stats(pid):
    fields = Path(f"/proc/{pid}/stat").read_text().rsplit(") ",1)[1].split()
    return int(fields[11]), int(fields[12])


def mem(pid):
    fields = {}
    for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
        k,_,v = line.partition(":")
        if k in ("Rss","Pss"):
            fields[k] = int(v.split()[0])
    return fields["Rss"],fields["Pss"]


def xdo(*a):
    return sp.check_output(["xdotool",*map(str,a)],timeout=10)


def launch(rev,pair,pos,seconds,writer,log,sleepers,observer_pid):
    path = ROOT/rev/"resources"
    start = time.monotonic_ns()
    p = sp.Popen([path],stdout=sp.DEVNULL,stderr=log)
    try:
        while True:
            if p.poll() is not None or (time.monotonic_ns()-start)>30_000_000_000:
                raise RuntimeError(f"No visible {rev} window")
            f = sp.run(["xdotool","search","--all","--onlyvisible","--pid",str(p.pid),
                        "--name","^Resources$"],capture_output=True)
            if f.stdout.strip():
                startup = (time.monotonic_ns()-start)/1e6
                w = f.stdout.split()[0].decode()
                break
            time.sleep(.02)
        xdo("windowsize","--sync",w,1100,800)
        xdo("windowfocus",w)
        geom = xdo("getwindowgeometry","--shell",w)
        assert b"WIDTH=1100" in geom and b"HEIGHT=800" in geom
        for page,y in PAGES:
            if page!="Apps":
                xdo("mousemove","--window",w,70,y,"click",1)
                xdo("mousemove","--window",w,1080,65)
            time.sleep(3)
            b = time.monotonic_ns()
            u,s = stats(p.pid)
            x0 = stats(observer_pid) if observer_pid else (0,0)
            time.sleep(seconds)
            u2,s2 = stats(p.pid)
            x1 = stats(observer_pid) if observer_pid else (0,0)
            e = time.monotonic_ns()
            rss,pss = mem(p.pid)
            assert p.poll() is None
            writer.writerow([sleepers,pair,pos,rev,page,f"{startup:.3f}",e-b,HZ,u2-u,s2-s,
                             rss,pss,path.stat().st_size,
                             x1[0]-x0[0] if observer_pid else "",x1[1]-x0[1] if observer_pid else ""])
            cpu = (u2-u+s2-s)/HZ/((e-b)/1e9)*100
            print(sleepers,pair,pos,rev,page,f"{cpu:.3f}% CPU",f"{startup:.1f}ms",flush=True)
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(3)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()
    time.sleep(.3)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--pairs",type=int,default=3)
    ap.add_argument("--seconds",type=float,default=15)
    ap.add_argument("--sleepers",type=int,default=40)
    ap.add_argument("--xserver-pid",type=int)
    a = ap.parse_args()
    if a.pairs<1 or a.seconds<5 or not 0<=a.sleepers<=128:
        ap.error("Invalid workload")
    a.out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        fixture=[]
        try:
            for i in range(a.sleepers):
                f=Path(temp)/f"pz-fixture-{i%8}"
                if not f.exists():
                    f.symlink_to("/usr/bin/sleep")
                fixture.append(sp.Popen([f,"3600"]))
            with (a.out/"samples.csv").open("x",newline="") as out, (a.out/"stderr.log").open("xb") as log:
                wr=csv.writer(out,lineterminator="\n")
                wr.writerow("sleepers pair position revision page startup_ms elapsed_ns hz user_ticks system_ticks rss_KiB pss_KiB executable_bytes xserver_user_ticks xserver_system_ticks".split())
                for pair in range(1,a.pairs+1):
                    # Three rotations: each revision appears once in each launch position.
                    q=(pair-1)%3
                    order=REVISIONS[q:]+REVISIONS[:q]
                    for pos,rev in enumerate(order,1):
                        launch(rev,pair,pos,a.seconds,wr,log,a.sleepers,a.xserver_pid)
                        out.flush()
                        if os.fstat(log.fileno()).st_size:
                            raise RuntimeError("GTK stderr not empty")
        finally:
            for p in fixture:
                if p.poll() is None:
                    p.terminate()
                p.wait()


if __name__=="__main__":
    main()
