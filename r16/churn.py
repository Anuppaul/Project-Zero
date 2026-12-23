"""Check live appearance and removal of eight disposable processes."""
import csv
import os
from pathlib import Path
import select
import subprocess as sp
import sys
import tempfile
import time

from benchmark import xdo
ROOT=Path(__file__).resolve().parent
wr=csv.writer(sys.stdout,lineterminator="\n")
wr.writerow(["stage","sample_timestamp_us","raw_rows"])
with tempfile.TemporaryDirectory() as tmp:
    exe=Path(tmp)/"resources"
    with exe.open("wb") as f:
        sp.run(["python3",ROOT/"build_probe.py","r16","--mode","events"],stdout=f,check=True)
    exe.chmod(0o700)
    p=sp.Popen([exe],stdout=sp.PIPE,bufsize=0)
    fixture=[]
    def until(stage,condition):
        deadline=time.monotonic()+10
        while time.monotonic()<deadline and select.select([p.stdout],[],[],max(0,deadline-time.monotonic()))[0]:
            data=p.stdout.readline()
            if not data:
                break
            event,t,raw,visible=map(int,data.split(b","))
            if event==1:
                wr.writerow([stage,t,raw])
                if condition(raw):
                    return raw
        raise AssertionError(stage)
    try:
        w=xdo("search","--sync","--onlyvisible","--pid",p.pid,"--name","^Resources$").splitlines()[0].decode()
        xdo("windowfocus",w)
        xdo("mousemove","--window",w,70,130,"click",1)
        for _ in range(4):
            baseline=until("baseline",lambda n:n>0)
        for i in range(8):
            name=Path(tmp)/f"pz-churn-{i}"
            name.symlink_to("/usr/bin/sleep")
            fixture.append(sp.Popen([name,"3600"]))
        live=until("created",lambda n:n>=baseline+8)
        for child in fixture:
            child.terminate()
            child.wait()
        until("removed",lambda n:n==baseline)
        print(f"Live process churn PASS: {baseline} -> {live} -> {baseline}",file=sys.stderr)
    finally:
        for child in fixture:
            if child.poll() is None:
                child.terminate()
                child.wait()
        if p.poll() is None:
            p.terminate()
        p.wait(3)
        p.stdout.close()
