"""Combine existing direct-byte sources with literal CPU-clock probes."""
import argparse
import pathlib
import subprocess

root = pathlib.Path(__file__).resolve().parent
ap = argparse.ArgumentParser()
ap.add_argument("revision", choices=["r13", "r14"])
ap.add_argument("--plain", action="store_true", help="reconstruct uninstrumented baseline")
a = ap.parse_args()
r = root.parent / "r11"
p = root.parent / "r12"
q = root.parent / "r13"
v = root.parent / a.revision


def read(path):
    return path.read_text()


def exact(s, old, new, count=1):
    if s.count(old) != count:
        raise ValueError(f"Expected {count} occurrence(s) of {old}")
    return s.replace(old, new)


def mark(s, call, key, count=1):
    return exact(s, call, f"/.a{key} {call} /.b{key}", count)


body = read(v / "resources.z")
proc = read((v if a.revision == "r14" else p) / "process.z")
groups = read(p / "groups.z")
plot = read(r / "lib/plot.z")
events = read(v / "events.z") if a.revision == "r14" else ""
if not a.plain:
    # The interval spans one TK callback. Exclusive costs are derived afterwards.
    body = exact(body, ":.TK ", ":.TK /.aA ")
    body = exact(body, ":.Ts ", ":.Ts /.bA /.zD ")
    i, end = body.index(":.TK "), body.index(":.FS ")
    tick = body[i:end]
    for call, key, count in [("/.SY", "B", 1), ("/.HW", "C", 1), ("/.IO", "D", 2),
                             ("/.FS", "E", 1)]:
        tick = mark(tick, call, key, count)
    # These calls are all non-nested in TK.
    for call in ("/.LB", "/.TX", "/.Rt", "/.Bl", ">.cq"):
        n = tick.count(call)
        if n:
            tick = mark(tick, call, "M", n)
    if "/.CP" in tick:
        tick = mark(tick, "/.CP", "L")
    body = body[:i] + tick + body[end:]
    body = mark(body, "/.PS", "N")
    body = mark(body, "/.GD", "H")
    body = mark(body, "/.Rj", "I")
    proc = mark(proc, "/.RU", "F")
    groups = mark(groups, "/.RG", "G")
    plot = exact(plot, ":.PG ", ":.PG /.aJ ")
    plot = exact(plot, "31C0 415E415D415C5D5B C3", "31C0 /.bJ 415E415D415C5D5B C3")
    body = exact(body, ":.XC ", ":.XC /.aK ")
    body = exact(body, ">.go 4C89E7 >.fr 4883C410", ">.go 4C89E7 >.fr /.bK 4883C410")
    if events:
        events = mark(events, "/.CP", "L")
        # Dispatch work beyond TK may run as a separate callback.
        events = mark(events, "/.Fy $.Vn >.eR $.Vo >.eR", "O")
        events = exact(events, ":.ED ", ":.ED /.aP ")
        events = exact(events, ":.Ed 31C0", ":.Ed /.bP 31C0")

inputs = [
    *(read(f) for f in sorted((r/"lib").glob("*.api"))),
    read(r/"app/resources.api"), read(p/"delta.api"), read(q/"lazy.api"),
    *([read(v/"events.api")] if events else []),
    read(v/"objects.z"), read(r/"lib/base.z"),
    read(v/"cpu.z" if events else r/"lib/cpu.z"), read(r/"lib/gpu.z"),
    groups, read(r/"lib/io.z"), plot, proc, read(p/"sensors.z"),
    read(r/"lib/store.z"), read(r/"lib/system.z"),
    read(p/"rows.z"), read(p/"metrics.z"), read(v/"lazy.z"), read(q/"pages.z"),
    *([read(v/"read.z"), events] if events else []),
    *([read(root/"clock.z"), read(root/"markers.z")] if not a.plain else []),
    body, read(r/"app/style.z"), read(v/"ui.xml")
]
subprocess.run([str(r/"zero")], input="".join(inputs).encode(), check=True)
