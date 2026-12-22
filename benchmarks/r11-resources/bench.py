"""External observer for an isolated X11 session. No changes to either ELF."""
import argparse
import csv
import os
from pathlib import Path
import signal
import subprocess as sp
import time

clock = time.monotonic
hz = os.sysconf("SC_CLK_TCK")


def sample(root):
    procs = {}
    for path in Path("/proc").glob("[0-9]*/stat"):
        try:
            fields = path.read_text().rsplit(") ", 1)[1].split()
            procs[int(path.parent.name)] = (int(fields[1]), sum(map(int, fields[11:15])))
        except (FileNotFoundError, ProcessLookupError, PermissionError):
            continue
    family = {root}
    while True:
        more = {pid for pid, (parent, _) in procs.items() if parent in family} - family
        if not more:
            break
        family.update(more)
    rss = pss = ticks = 0
    for pid in family:
        ticks += procs[pid][1]
        for line in Path(f"/proc/{pid}/smaps_rollup").read_text().splitlines():
            if line.startswith("Rss:"):
                rss += int(line.split()[1])
            if line.startswith("Pss:"):
                pss += int(line.split()[1])
    return sorted(family), ticks, rss, pss


def trial(args, app, pair, position, writer):
    cmd = args.prefix + [getattr(args, app)]
    start = clock()
    proc = sp.Popen(cmd, start_new_session=True)
    try:
        while True:
            if proc.poll() is not None or clock() - start > 30:
                raise RuntimeError("No visible Resources window")
            found = sp.run(["xdotool", "search", "--all", "--onlyvisible", "--pid", str(proc.pid),
                            "--name", "^Resources$"], capture_output=True)
            if found.stdout.strip():
                startup = (clock() - start) * 1000
                win = found.stdout.split()[0].decode()
                break
            time.sleep(.01)
        sp.check_call(["xdotool", "windowsize", "--sync", win, "1100", "800"], timeout=5)
        time.sleep(3)
        geom = sp.check_output(["xdotool", "getwindowgeometry", "--shell", win]).splitlines()
        assert b"WIDTH=1100" in geom and b"HEIGHT=800" in geom
        begin = clock()
        first = None
        for sec in range(args.seconds + 1):
            time.sleep(max(0, begin + sec - clock()))
            stamp = clock()
            family, ticks, rss, pss = sample(proc.pid)
            if first is None:
                first = ticks
                ids = family
            if family != ids or (app == "ubuntu" and len(ids) < 2):
                raise RuntimeError(f"Check helper processes: {ids} -> {family}")
            writer.writerow([pair, position, app, round(startup, 3), sec,
                             round(stamp - begin, 6), len(ids), ticks, hz, rss, pss])
        print(pair, position, app, round(startup, 2), len(ids), rss, pss,
              round((ticks-first)*100/hz/(stamp-begin), 2), flush=True)
        if pair == 0 and args.capture:
            sp.check_call(["import", "-window", win, "-strip", str(args.out / (app+".png"))])
    finally:
        if proc.poll() is None:
            os.killpg(proc.pid, signal.SIGTERM)
            try:
                proc.wait(3)
            except sp.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
        time.sleep(.4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ubuntu", required=True)
    ap.add_argument("--r11", required=True)
    ap.add_argument("--pairs", type=int, default=6)
    ap.add_argument("--seconds", type=int, default=8)
    ap.add_argument("--capture", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--prefix", nargs=argparse.REMAINDER, default=[])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "samples.csv").open("x", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("pair position app startup_ms sample elapsed_s processes ticks hz rss_KiB pss_KiB".split())
        for pair in range(args.pairs+1):
            order = ["ubuntu", "r11"] if pair % 2 else ["r11", "ubuntu"]
            for position, app in enumerate(order, 1):
                trial(args, app, pair, position, writer)
                f.flush()


if __name__ == "__main__":
    main()
