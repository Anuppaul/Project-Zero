"""External X11 workload driver. Operate only on windows owned by the test."""
import argparse, csv, os, subprocess as sp, sys, tempfile, time
from contextlib import contextmanager
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"r16"))
from benchmark import ROOT, HZ, REVISIONS, stats, mem, xdo

@contextmanager
def population(count):
    if not 0<=count<=384:
        raise ValueError(count)
    children=[]
    with tempfile.TemporaryDirectory() as tmp:
        try:
            for i in range(count):
                path=Path(tmp)/f"pz17-{i%32:02d}"
                if not path.exists():
                    path.symlink_to(HERE/"worker")
                children.append(sp.Popen([path]))
            time.sleep(.35)
            def check():
                if any(p.poll() is not None for p in children):
                    raise RuntimeError("Lost a fixture process")
            check()
            yield check
            check()
        finally:
            for p in children:
                if p.poll() is None:
                    p.terminate()
            for p in children:
                p.wait(timeout=3)

@contextmanager
def window(binary,log,output=sp.DEVNULL):
    start=time.monotonic_ns()
    p=sp.Popen([binary],stdout=output,stderr=log)
    try:
        while p.poll() is None and time.monotonic_ns()-start<30_000_000_000:
            result=sp.run(["xdotool","search","--all","--onlyvisible","--pid",str(p.pid),
                           "--name","^Resources$"],capture_output=True,timeout=5)
            if result.stdout.strip():
                startup=(time.monotonic_ns()-start)/1e6
                w=result.stdout.split()[0].decode()
                break
            time.sleep(.01)
        else:
            raise RuntimeError("No Resources window")
        xdo("windowsize","--sync",w,1100,800)
        xdo("windowfocus",w)
        geom=xdo("getwindowgeometry","--shell",w)
        if not (b"WIDTH=1100" in geom and b"HEIGHT=800" in geom):
            raise RuntimeError(geom)
        yield p,w,startup
        if p.poll() is not None or os.fstat(log.fileno()).st_size:
            raise RuntimeError("Check stderr and exit status")
    finally:
        if p.poll() is None:
            p.terminate()
            try:
                p.wait(3)
            except sp.TimeoutExpired:
                p.kill()
                p.wait()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--levels",type=int,nargs="+",default=[40,128,256])
    ap.add_argument("--rounds",type=int,default=3)
    ap.add_argument("--seconds",type=int,default=15)
    ap.add_argument("--display-pid",type=int)
    ap.add_argument("--compositor-pid",type=int)
    a=ap.parse_args()
    if a.rounds<1 or a.seconds<5 or len(set(a.levels))!=len(a.levels):
        ap.error("Use distinct levels, positive rounds, at least five seconds")
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/"samples.csv").open("x") as f,(a.out/"stderr.log").open("xb") as log:
        wr=csv.writer(f,lineterminator="\n")
        wr.writerow("workers round position revision startup_ms elapsed_ns hz user_ticks system_ticks rss_KiB pss_KiB peak_sampled_rss_KiB display_ticks compositor_ticks visible_pids".split())
        for i in range(a.rounds):
            for j in range(len(a.levels)):
                count=a.levels[(i+j)%len(a.levels)]
                with population(count) as check:
                    for k in range(3):
                        rev=REVISIONS[(k+i)%3]
                        with window(ROOT/rev/"resources",log) as (p,w,startup):
                            time.sleep(3)
                            check()
                            def extra():
                                return [sum(stats(pid)) if pid else None for pid in (a.display_pid,a.compositor_pid)]
                            first=extra()
                            u,s=stats(p.pid)
                            t=time.monotonic_ns()
                            peak=0
                            for sec in range(1,a.seconds+1):
                                time.sleep(max(0,sec-(time.monotonic_ns()-t)/1e9))
                                rss,pss=mem(p.pid)
                                peak=max(peak,rss)
                            u2,s2=stats(p.pid)
                            elapsed=time.monotonic_ns()-t
                            other=[b-a if a is not None else "" for a,b in zip(first,extra())]
                            check()
                            visible=len(list(Path("/proc").glob("[0-9]*/stat")))
                            wr.writerow([count,i+1,k+1,rev,f"{startup:.3f}",elapsed,HZ,u2-u,s2-s,rss,pss,peak,*other,visible])
                            f.flush()
                            print(count,i+1,rev,round((u2-u+s2-s)*1e11/HZ/elapsed,3),flush=True)
                        time.sleep(.2)
if __name__=="__main__":
    main()
