"""Exercise instrumented GUIs in an isolated X11 session; never use a personal profile."""
import argparse
import os
from pathlib import Path
import struct
import subprocess as sp
import tempfile
import time

from profile import HERE, wait_window, xdo, FRAME


def latest(file):
    d = file.read_bytes()
    e = len(d)//FRAME.size*FRAME.size
    assert e >= FRAME.size, "No complete native probe snapshot"
    return FRAME.unpack(d[e-FRAME.size:e])


def exercise(rev, out):
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        env = dict(os.environ, XDG_DATA_HOME=str(d/"data"),
                   G_DEBUG="fatal-warnings", GSETTINGS_BACKEND="memory",
                   LC_ALL="C.UTF-8", NO_AT_BRIDGE="1")
        raw = d/"native.bin"
        with raw.open("wb") as output, (d/"errors").open("wb") as err:
            p = sp.Popen([HERE/f"profile-{rev}"],env=env,stdout=output,stderr=err)
            try:
                w = wait_window(p)
                xdo("windowfocus",w)
                xdo("windowsize","--sync",w,1100,800)
                time.sleep(2.5)
                a = latest(raw)
                assert a[45] > 0 and a[36] > 0 # scan, process
                xdo("mousemove","--window",w,70,188,"click",1)
                time.sleep(3.2)
                b = latest(raw)
                if out:
                    sp.check_call(["import","-window",w,"-strip",str(out/f"{rev}-processor.png")])
                assert b[41] > a[41], "Plot never rendered"
                assert b[36] >= a[36]
                xdo("mousemove","--window",w,70,130,"click",1)
                time.sleep(1.4)
                xdo("key","ctrl+f")
                time.sleep(.6)
                xdo("type","resources")
                time.sleep(1.6)
                xdo("key","ctrl+f")
                time.sleep(.8)
                xdo("key","F6")
                time.sleep(.6)
                paused = latest(raw)[49]
                time.sleep(2.2)
                assert latest(raw)[49] == paused, "Sample number increased while paused"
                xdo("key","F6")
                time.sleep(2.2)
                assert latest(raw)[49] > paused, "Sample number did not resume"
                xdo("key","F9")
                time.sleep(.4)
                xdo("key","F10")
                time.sleep(.6)
                csv = d/"data/project-zero/latest.csv"
                assert len(csv.read_text().splitlines()) == 2
                assert p.poll() is None
            finally:
                if p.poll() is None:
                    p.terminate()
                    try:
                        p.wait(3)
                    except sp.TimeoutExpired:
                        p.kill()
                        p.wait()
        assert not (d/"errors").read_bytes(), (d/"errors").read_text()
        print(f"{rev}: live process scan, search interaction, Processor draw, pause/resume, save/export, fatal GTK warnings PASS")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--screenshots",type=Path)
    a = ap.parse_args()
    if a.screenshots:
        a.screenshots.mkdir(parents=True,exist_ok=True)
    for rev in ("r13","r14"):
        exercise(rev,a.screenshots)
