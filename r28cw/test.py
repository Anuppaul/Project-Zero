"""External test only: installed native lifecycle across actual filesystem devices."""
import contextlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "r28cn"))
spec = importlib.util.spec_from_file_location("frozen_cn", ROOT / "r28cn/test.py")
cn = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cn)
cm, ci = cn.cm, cn.ci

def check(condition, explanation):
    if not condition:
        raise RuntimeError(explanation)

def filesystem(path):
    return subprocess.check_output(
        ["stat", "-f", "-c", "%T", str(path)], text=True
    ).strip()

def run(base, disk, ram):
    req, literal = cn.large_request(base)
    rows = []
    expected_image = expected_report = None
    for ckind, cbase in (("ext4", disk), ("tmpfs", ram)):
        for rkind, rbase in (("ext4", disk), ("tmpfs", ram)):
            for dkind, dbase in (("ext4", disk), ("tmpfs", ram)):
                with contextlib.ExitStack() as stack:
                    def directory(parent, label):
                        p = Path(stack.enter_context(tempfile.TemporaryDirectory(
                            prefix="pz-cw-" + label + "-", dir=parent)))
                        check(p.stat().st_mode == 0o40700, "private directory")
                        fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
                        stack.callback(os.close, fd)
                        return p, fd
                    c, cf = directory(cbase, "control")
                    r, rf = directory(rbase, "runtime")
                    check((c.stat().st_dev == r.stat().st_dev) == (ckind == rkind),
                          "actual control/runtime device relation")
                    def boot(command):
                        return cn.invoke(base, cn.B, [command], {3: cf})
                    def manager(command, ack=False):
                        return cn.invoke(base, cm.M, [command, *([cn.ACK] if ack else [])], {3: rf})
                    def hand(state, expected=0):
                        code, raw = cn.execute(base, cf, rf, [
                            "handoff-active" if state == 2 else "handoff-disabled"])
                        check(code == expected, "handoff exit")
                        if not code:
                            check(raw == cn.record(c, r, state), "exact dual-device record")
                            decoded = cn.decode(raw)
                            check(decoded["production"] == "NOT_ACCEPTED" and
                                  decoded["authenticity"] == "NOT_ESTABLISHED" and
                                  decoded["state"] == ("active" if state == 2 else "disabled"),
                                  "handoff scope")
                        else:
                            check(not raw, "refusal must emit no report")
                    def data(label):
                        p, fd = directory(dbase, label)
                        check((p.stat().st_dev == r.stat().st_dev) == (dkind == rkind),
                              "actual data/runtime device relation")
                        return p, fd
                    check(boot("install") == 0 and boot("verify") == 0 and
                          boot("install") == 2, "bootstrap lifecycle")
                    control_id = cn.exact(c / cn.C, cn.PINS)
                    cm.M, cm.D, cm.Q = [c / cn.C / Path(p).name for p, _, _ in cn.PINS]
                    check(manager("install") == 0 and manager("verify-disabled") == 0,
                          "runtime install")
                    runtime_id = cn.exact(r / cn.D, cn.RUNTIME)
                    hand(1); hand(2, 2)
                    denied, df = data("disabled")
                    check(cm.run(base, rf, df, ["guard", "build-v2"], req) == (61, b"")
                          and not list(denied.iterdir()), "disabled dispatch")
                    check(manager("activate", True) == 0 and manager("verify-active") == 0,
                          "activate")
                    check(cn.exact(r / cn.A, cn.RUNTIME) == runtime_id, "activate identity")
                    hand(2); hand(1, 2)
                    build, bf = data("build")
                    check(cm.run(base, rf, bf, ["guard", "build-v2"], req) == (0, b""),
                          "native build")
                    image = ci.verify(build / ci.FINAL, "build-v2", 0)
                    check(len(image) == 1048576 and image[288:] == literal, "image exact literal")
                    check(cm.run(base, rf, bf, ["confirm", "build-v2", "0", "owner-quiescent"],
                                 source=build / ci.FINAL) == (0, b""), "native confirm")
                    inspect, inf = data("inspect")
                    check(cm.run(base, rf, inf, ["guard", "inspect"], image) == (0, b""),
                          "native inspect")
                    report = ci.verify(inspect / ci.FINAL, "inspect", 0)
                    check(report[:8] == b"PZINSP01", "native inspect report")
                    if expected_image is None:
                        expected_image, expected_report = image, report
                    check(image == expected_image and report == expected_report,
                          "exact cross-filesystem payload equality")
                    check(manager("rollback", True) == 0 and manager("verify-disabled") == 0,
                          "rollback")
                    check(cn.exact(r / cn.D, cn.RUNTIME) == runtime_id, "rollback identity")
                    hand(1); hand(2, 2)
                    check(cm.run(base, rf, df, ["guard", "build-v2"], req) == (61, b"")
                          and not list(denied.iterdir()), "postrollback refusal")
                    check(manager("activate", True) == 0 and manager("verify-active") == 0,
                          "reactivate")
                    hand(2)
                    check(cn.exact(r / cn.A, cn.RUNTIME) == runtime_id and
                          cn.exact(c / cn.C, cn.PINS) == control_id, "final tree integrity")
                    check(manager("rollback", True) == 0, "final disable")
                    hand(1)
                    check(cn.exact(r / cn.D, cn.RUNTIME) == runtime_id, "final rollback identity")
                    rows.append(dict(control=ckind, runtime=rkind, data=dkind,
                                     lifecycle="PASS", exact_handoff=True,
                                     disabled_dispatch_refused=True, image_sha256=ci.sha(image),
                                     inspect_sha256=ci.sha(report), tree_identity_preserved=True))
                    print(ckind, rkind, dkind, "PASS", flush=True)
    return dict(schema="PZDBES-CROSS-FILESYSTEM-1", status="PASS",
                cases=rows, physical_witness=False, production="NOT_ACCEPTED",
                scope="actual cloud Linux filesystem behavior; no power-loss or durability qualification")

if __name__ == "__main__":
    os.umask(0o077)
    base, disk, ram, output = map(Path, sys.argv[1:])
    check(filesystem(disk) == "ext2/ext3" and filesystem(ram) == "tmpfs",
          "requires ext4-family and tmpfs; verify actual ext4 externally")
    check(disk.stat().st_dev != ram.stat().st_dev, "requires distinct devices")
    result = run(base, disk, ram)
    with output.open("x") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
