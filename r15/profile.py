"""External benchmark observer. No compiler or assembler is used."""
import argparse
import csv
import os
from pathlib import Path
import select
import struct
import tempfile
import subprocess as sp
import time

HERE = Path(__file__).resolve().parent
HZ = os.sysconf("SC_CLK_TCK")
KEYS = ["tick", "system", "hardware", "io", "process", "rows", "groups",
        "aggregate", "sweep", "draw", "cell", "cores", "display", "scan",
        "filter", "dispatch"]
PAGES = {"Apps": 85, "Processor": 188}
FRAME = struct.Struct("<50Q")


def procstat(pid):
    f = Path(f"/proc/{pid}/stat").read_text().rsplit(") ", 1)[1].split()
    return int(f[11]), int(f[12])


def xdo(*args):
    return sp.check_output(["xdotool", *map(str, args)], timeout=10)


def read_frame(p):
    deadline = time.monotonic() + 5
    packet = bytearray()
    while len(packet) < FRAME.size:
        remaining = deadline - time.monotonic()
        if remaining <= 0 or not select.select([p.stdout], [], [], remaining)[0]:
            raise RuntimeError("Native probe timed out")
        data = os.read(p.stdout.fileno(), FRAME.size - len(packet))
        if not data:
            raise RuntimeError("Native probe terminated")
        packet.extend(data)
    v = FRAME.unpack(packet)
    return time.monotonic_ns(), *procstat(p.pid), v


def wait_window(p):
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and p.poll() is None:
        found = sp.run(["xdotool", "search", "--all", "--onlyvisible", "--pid",
                        str(p.pid), "--name", "^Resources$"], capture_output=True)
        if found.stdout.strip():
            return found.stdout.split()[0].decode()
        time.sleep(.025)
    raise RuntimeError("No visible window")


def launch(rev, mode, pair, position, intervals, frames, controls, errors):
    binary = HERE / (f"profile-{rev}" if mode == "profile" else f"../{rev}/resources")
    with errors.open("ab") as log:
        p = sp.Popen([str(binary)], stdout=sp.PIPE if mode == "profile" else sp.DEVNULL,
                     stderr=log, bufsize=0)
        try:
            w = wait_window(p)
            xdo("windowsize", "--sync", w, 1100, 800)
            xdo("windowfocus", w)
            assert b"WIDTH=1100" in xdo("getwindowgeometry", "--shell", w)
            assert b"HEIGHT=800" in xdo("getwindowgeometry", "--shell", w)
            for page, y in PAGES.items():
                if page != "Apps":
                    xdo("mousemove", "--window", w, 70, y, "click", 1)
                if mode == "profile":
                    # Consume transition/backlog plus two complete live intervals.
                    for _ in range(4):
                        begin = read_frame(p)
                    prior = begin
                    for i in range(intervals):
                        current = read_frame(p)
                        d = [n-o for n, o in zip(current[3], prior[3])]
                        if d[49] != 1 or d[32] != 1 or min(d[16:]) < 0:
                            raise RuntimeError(f"Invalid frame delta: {d}")
                        elapsed = current[0] - prior[0]
                        if not 750_000_000 <= elapsed <= 2_500_000_000:
                            raise RuntimeError(f"Unexpected live interval {elapsed}")
                        frames.writerow([pair, position, rev, page, i+1, elapsed,
                                         current[1]-prior[1], current[2]-prior[2], HZ,
                                         d[48], *d[16:32], *d[32:48]])
                        prior = current
                    wall = (prior[0]-begin[0])/1e9
                    cpu = 100 * (sum(prior[1:3])-sum(begin[1:3]))/HZ/wall
                else:
                    time.sleep(3.5)
                    start = time.monotonic_ns()
                    u, s = procstat(p.pid)
                    time.sleep(intervals * (1.1 if rev == "r14" else 1.0))
                    end = time.monotonic_ns()
                    u2, s2 = procstat(p.pid)
                    controls.writerow([pair, position, rev, page, end-start,u2-u,s2-s,HZ])
                    wall = (end-start)/1e9
                    cpu = 100*(u2-u+s2-s)/HZ/wall
                print(pair, position, mode, rev, page, f"{wall:.2f}s", f"{cpu:.3f}% CPU", flush=True)
            if p.poll() is not None:
                raise RuntimeError("Application exited during benchmark")
        finally:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(3)
                except sp.TimeoutExpired:
                    p.kill()
                    p.wait()
            if p.stdout is not None:
                p.stdout.close()
    time.sleep(.25)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pairs", type=int, default=4)
    ap.add_argument("--intervals", type=int, default=8)
    ap.add_argument("--sleepers", type=int, default=0, help="fixed sleeping process count (0–128)")
    a = ap.parse_args()
    if not 0 <= a.sleepers <= 128:
        ap.error("sleepers must be between 0 and 128")
    if a.pairs < 1 or a.intervals < 2:
        ap.error("Need at least one pair and two intervals")
    a.out.mkdir(parents=True, exist_ok=True)
    errors = a.out / "stderr.log"
    if errors.exists():
        raise FileExistsError(errors)
    with tempfile.TemporaryDirectory() as temp:
        sleepers = []
        try:
            for i in range(a.sleepers):
                name = Path(temp)/f"pz-fixture-{i%8}"
                if not name.exists():
                    name.symlink_to("/usr/bin/sleep")
                sleepers.append(sp.Popen([str(name), "3600"]))
            run(a, errors)
        finally:
            for p in sleepers:
                if p.poll() is None:
                    p.terminate()
                p.wait()


def run(a, errors):
    with (a.out/"frames.csv").open("x", newline="") as f, (a.out/"controls.csv").open("x", newline="") as c:
        frames = csv.writer(f, lineterminator="\n")
        controls = csv.writer(c, lineterminator="\n")
        frames.writerow(["pair","position","revision","page","interval","elapsed_ns",
                         "user_ticks","system_ticks","hz","thread_ns",
                         *[k+"_ns" for k in KEYS], *[k+"_calls" for k in KEYS]])
        controls.writerow(["pair","position","revision","page","elapsed_ns","user_ticks","system_ticks","hz"])
        for pair in range(1, a.pairs+1):
            order = [("r13","control"),("r14","profile"),("r14","control"),("r13","profile")]
            if pair % 2 == 0:
                order.reverse()
            for pos, (rev, mode) in enumerate(order, 1):
                launch(rev, mode, pair, pos, a.intervals, frames, controls, errors)
                f.flush()
                c.flush()
                if errors.stat().st_size:
                    raise RuntimeError(f"Application stderr not empty: {errors}")


if __name__ == "__main__":
    main()
