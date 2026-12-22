"""Exercise a disposable X11 session. Records counts only, never process names."""
import csv
import subprocess as sp
import sys
from time import sleep, monotonic
from statistics import median
from select import select

p = sp.Popen([sys.argv[1]], stdout=sp.PIPE, bufsize=0)
events = []
names = {1: "sample", 2: "filter", 3: "pause", 4: "resume"}


def until(kind, condition=lambda raw, visible: True):
    deadline = monotonic() + 12
    while monotonic() < deadline and select([p.stdout], [], [], max(0, deadline-monotonic()))[0]:
        event, timestamp, raw, visible = map(int, p.stdout.readline().split(b","))
        events.append((names[event], timestamp, raw, visible))
        if event == kind and condition(raw, visible):
            return timestamp
    raise AssertionError((kind, events))


def xd(*args):
    return sp.check_output(["xdotool", *args], timeout=12).decode().strip()


try:
    until(1)
    win = xd("search", "--sync", "--onlyvisible", "--all", "--pid", str(p.pid),
             "--name", "^Resources$").splitlines()[0]
    xd("windowfocus", win)
    for _ in range(5):
        until(1)
    xd("key", "F6")
    paused = until(3)
    xd("mousemove", "--window", win, "70", "130", "click", "1")
    sleep(.6)
    xd("key", "ctrl+f")
    sleep(.5)
    xd("type", "--delay", "0", "no-such-r14-process-xyz")
    until(2, lambda r, v: r > 0 and v == 0)
    sleep(1.5)
    xd("key", "ctrl+a", "BackSpace")
    until(2, lambda r, v: v == r and r > 0)
    xd("type", "--delay", "0", "ReSoUrCeS")
    until(2, lambda r, v: 0 < v < r)
    sleep(.6)
    xd("key", "F6")
    resumed = until(4)
    for _ in range(5):
        until(1)
finally:
    p.terminate()
    p.wait(timeout=5)

samples = [t for kind,t,_,_ in events if kind == "sample"]
assert not any(paused < t < resumed for t in samples)
assert len({r for _,t,r,_ in events if paused <= t <= resumed}) == 1
assert resumed - paused >= 2500000
for label, stamps in [("active", [t for t in samples if t < paused]),
                       ("resumed", [t for t in samples if t > resumed])]:
    intervals = [(b-a)/1000 for a,b in zip(stamps, stamps[1:])]
    print(label, "median ms", median(intervals), "range", min(intervals), max(intervals), file=sys.stderr)
    assert len(intervals) >= 4 and 850 < median(intervals) < 1250
print("Pause duration ms", (resumed-paused)/1000, "no samples, frozen filter, resume PASS", file=sys.stderr)
out = csv.writer(sys.stdout, lineterminator="\n")
out.writerow(["event", "elapsed_us", "raw_process_rows", "visible_process_rows"])
for kind,t,r,v in events:
    out.writerow([kind,t-events[0][1],r,v])
