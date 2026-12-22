"""Observer for probe.sh only. Separate from production measurements."""
import csv
from pathlib import Path
from select import select
import subprocess as sp
import sys
from time import monotonic_ns, sleep


def read_stamp(proc, expected):
    if not select([proc.stdout], [], [], 15)[0]:
        raise TimeoutError(expected)
    tag, value = proc.stdout.readline().split()
    assert tag.decode() == expected
    return int(value)


def run(app):
    start = monotonic_ns() / 1000
    proc = sp.Popen([str(Path(sys.argv[1]) / app)], stdout=sp.PIPE, bufsize=0)
    try:
        entry, setup, data = (read_stamp(proc, k) for k in ("entry", "setup", "data"))
        win = sp.check_output(["xdotool", "search", "--sync", "--all", "--onlyvisible",
                               "--pid", str(proc.pid), "--name", "^Resources$"],
                              timeout=15).splitlines()[0].decode()
        sleep(.35)
        sp.run(["xdotool", "mousemove", "--window", win, "70", "130", "click", "1"],
               check=True, timeout=10)
        mount = ""
        if app == "r13":
            begin = read_stamp(proc, "mount")
            mount = (read_stamp(proc, "mounted") - begin) / 1000
        assert start <= entry <= setup <= data and proc.poll() is None
        return [round((entry-start)/1000, 3), (setup-entry)/1000,
                (data-setup)/1000, round((data-start)/1000, 3), mount]
    finally:
        proc.terminate()
        proc.wait(timeout=5)


writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(["pair", "app", "pre_entry_ms", "setup_ms", "scan_ms", "launch_to_data_ms",
                 "deferred_build_ms"])
for pair in range(7):
    for app in (["r12", "r13"] if pair % 2 else ["r13", "r12"]):
        writer.writerow([pair, app, *run(app)])
        sys.stdout.flush()
