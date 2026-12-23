"""Read native counters from probe-only ELFs; collect matched live intervals."""
import argparse
import csv
import os
import select
import struct
import subprocess as sp
import time
from pathlib import Path
import tempfile

from benchmark import xdo
FRAME=struct.Struct("<12Q")
FIELDS=("label_attempt","label_set","cell_attempt","cell_set","plot_attempt","plot_queue",
        "status_update","live_tick","process_scan","draw_callback")
ROOT=Path(__file__).resolve().parent


def record(p):
    deadline=time.monotonic()+5
    data=bytearray()
    while len(data)<FRAME.size:
        left=deadline-time.monotonic()
        if left<=0 or not select.select([p.stdout],[],[],left)[0]:
            raise RuntimeError("Missing counter frame")
        b=os.read(p.stdout.fileno(),FRAME.size-len(data))
        if not b:
            raise RuntimeError("Probe exited")
        data.extend(b)
    return time.monotonic_ns(),FRAME.unpack(data)


def observe(exe,rev,n,wr):
    p=sp.Popen([exe],stdout=sp.PIPE,bufsize=0)
    try:
        window=xdo("search","--sync","--onlyvisible","--pid",p.pid,"--name","^Resources$").splitlines()[0].decode()
        xdo("windowsize","--sync",window,1100,800)
        xdo("windowfocus",window)
        for page,index,y in (("Apps",0,85),("Processor",2,188)):
            if index:
                xdo("mousemove","--window",window,70,y,"click",1)
                xdo("mousemove","--window",window,1080,65)
            for _ in range(4):
                previous=record(p)
            assert previous[1][-1]==index
            for i in range(n):
                current=record(p)
                t=current[0]-previous[0]
                assert 750_000_000<=t<=1_300_000_000, t
                assert current[1][-1]==index
                delta=[a-b for a,b in zip(current[1][:-1],previous[1][:-1])]
                assert min(delta)>=0 and delta[-1]==1 and delta[7]==1
                assert delta[8]==(index==0)
                assert delta[0]>=delta[1] and delta[2]>=delta[3] and delta[4]>=delta[5]
                wr.writerow([rev,page,i+1,t,*delta[:-1],delta[-1]])
                previous=current
    finally:
        if p.poll() is None:
            p.terminate()
        p.wait(3)
        p.stdout.close()


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--intervals",type=int,default=10)
    ap.add_argument("--sleepers",type=int,default=40)
    a=ap.parse_args()
    if a.intervals<2 or not 0<=a.sleepers<=128:
        ap.error("Invalid workload")
    import sys
    wr=csv.writer(sys.stdout,lineterminator="\n")
    wr.writerow(["revision","page","interval","elapsed_ns",*FIELDS,"sample_delta"])
    with tempfile.TemporaryDirectory() as tmp:
        fixture=[]
        try:
            for i in range(a.sleepers):
                f=Path(tmp)/f"pz-fixture-{i%8}"
                if not f.exists():
                    f.symlink_to("/usr/bin/sleep")
                fixture.append(sp.Popen([f,"3600"]))
            for rev in ("r14","r16"):
                folder=Path(tmp)/rev
                folder.mkdir()
                exe=folder/"resources"
                with exe.open("wb") as f:
                    sp.run(["python3",ROOT/"build_probe.py",rev],stdout=f,check=True)
                exe.chmod(0o700)
                observe(exe,rev,a.intervals,wr)
        finally:
            for p in fixture:
                if p.poll() is None:
                    p.terminate()
                p.wait()


if __name__=="__main__":
    main()
