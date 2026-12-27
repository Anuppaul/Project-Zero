import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
from qualify import Lab, DISABLED, snapshot, identity

ROOT = Path(__file__).resolve().parent.parent

def refused(fn):
    try:
        fn()
    except (ValueError, OSError):
        return
    raise AssertionError("unexpected acceptance")

def main(source, work, out):
    rows = snapshot(source)
    ident = identity(rows)
    recorded = ROOT / "r28bt/observation.json"
    if recorded.exists():
        assert ident == json.loads(recorded.read_bytes())["identity"], "pinned identity mismatch"
    lab = Lab.create(work / "lab", ident)
    checks = []
    def check(name, test):
        test()
        checks.append(name)
    check("exact distribution", lambda: lab.distribute(source))
    check("distribution overwrite refused", lambda: refused(lambda: lab.distribute(source)))
    bundle_file = next(lab.root / "bundle" / r[0] for r in rows if r[1] == "file" and r[3] > 0)
    bundle_original = bundle_file.read_bytes()
    bundle_file.write_bytes(b"tamper")
    check("damaged bundle refused before slot creation", lambda: refused(lab.install))
    assert not (lab.root / "slot").exists()
    bundle_file.write_bytes(bundle_original)
    check("exact installation", lab.install)
    check("installation overwrite refused", lambda: refused(lab.install))
    check("byte identity", lab.verify)
    start = lab.state()
    active = lab.switch(start, ident)
    assert active == {"epoch": 1, "selected": ident}
    checks.append("verified selection")
    check("stale state refused", lambda: refused(lambda: lab.switch(start, DISABLED)))
    check("same target refused", lambda: refused(lambda: lab.switch(active, ident)))
    # Interrupt before replace: no state change, no leaked temporary file.
    with patch("qualify.os.replace", side_effect=OSError("injected before replace")):
        check("pre-replace failure refused", lambda: refused(lambda: lab.switch(active, DISABLED)))
    assert lab.state() == active and not list(lab.root.glob(".state-*"))
    checks.append("failed update preserves selection")
    disabled = lab.switch(active, DISABLED)
    assert disabled == {"epoch": 2, "selected": DISABLED}
    checks.append("rollback to disabled")
    check("ABA stale state refused", lambda: refused(lambda: lab.switch(start, ident)))
    file = next(lab.site() / r[0] for r in rows if r[1] == "file" and r[3] > 0)
    original = file.read_bytes()
    try:
        file.write_bytes(b"tamper")
        check("modified bytes refused", lambda: refused(lambda: lab.switch(disabled, ident)))
        file.unlink()
        check("missing file refused", lambda: refused(lambda: lab.switch(disabled, ident)))
        file.symlink_to(source / file.relative_to(lab.site()))
        check("symlink refused", lambda: refused(lambda: lab.switch(disabled, ident)))
        file.unlink()
        file.write_bytes(original)
        file.chmod(0o644)
        check("unsafe mode refused", lambda: refused(lambda: lab.switch(disabled, ident)))
    finally:
        if file.is_symlink():
            file.unlink()
        file.write_bytes(original)
        file.chmod(0o600)
    extra = lab.site() / "unlisted"
    extra.write_bytes(b"x")
    extra.chmod(0o600)
    check("extra file refused", lambda: refused(lambda: lab.switch(disabled, ident)))
    extra.unlink()
    extra.mkdir(mode=0o700)
    check("extra directory refused", lambda: refused(lambda: lab.switch(disabled, ident)))
    extra.rmdir()
    os.link(file, extra)
    check("hardlink refused", lambda: refused(lambda: lab.switch(disabled, ident)))
    extra.unlink()
    state_file = lab.root / "state.json"
    saved_state = state_file.read_bytes()
    state_file.write_bytes(b'{"epoch":2,"selected":"DISABLED","extra":true}\n')
    check("malformed selection state refused", lambda: refused(lambda: lab.switch(disabled, ident)))
    state_file.write_bytes(saved_state)
    active2 = lab.switch(disabled, ident)
    assert active2["epoch"] == 3
    checks.append("requalification after exact repair")
    file.write_bytes(b"tamper")
    assert lab.switch(active2, DISABLED)["epoch"] == 4
    checks.append("damaged candidate can be disabled")
    file.write_bytes(original)
    lab.verify()
    # The installed venv is exercised directly by the external harness, not a
    # launcher or a managed deployment. Selection is disabled before/after.
    py = lab.root / "slot/venv/bin/python"
    with (work/"closure.json").open("wb") as f:
        subprocess.run([sys.executable, "-B", str(ROOT/"r28br/closure.py"), str(lab.site())], check=True, stdout=f)
    assert (work/"closure.json").read_bytes() == (ROOT/"r28br/closure.json").read_bytes()
    checks.append("installed exact dependency closure")
    with (work/"claims.json").open("wb") as f:
        subprocess.run(["unshare", "-Urn", str(py), "-I", "-B", str(ROOT/"r28bs-b/claims_matrix.py"), "candidate"], check=True, stdout=f)
    assert (work/"claims.json").read_bytes() == (ROOT/"r28bs-b/candidate.json").read_bytes()
    checks.append("112 installed candidate JWT cases")
    fixture = work / "fixture"
    subprocess.run([sys.executable, "-B", str(ROOT/"r28r/lab_setup.py"), str(fixture)], check=True)
    with (work/"wire.json").open("wb") as f:
        subprocess.run(["unshare", "-Urn", "node", str(ROOT/"r28r/wire-client.mjs"), str(fixture), str(fixture/"node-out"), str(py)], check=True, stdout=f)
    assert json.loads((work/"wire.json").read_bytes())["results"] == json.loads((ROOT/"r28br/wire-observation.json").read_bytes())["cases"]
    sys.path.insert(0, str(ROOT/"r28r"))
    import lab_setup
    lab_setup.exact(fixture)
    checks.append("63 installed candidate stdio cases")
    lab.verify()
    assert lab.state() == {"epoch": 4, "selected": DISABLED}
    checks.append("final disabled state and exact installed payload")
    result = dict(schema="PZDBES-LAB-DISTRIBUTION-1", identity=ident,
                  files=sum(r[1]=="file" for r in rows), directories=sum(r[1]=="directory" for r in rows),
                  bytes=sum(r[3] for r in rows if r[1]=="file"), checks=checks,
                  final_state=lab.state(), managed_modified=False, production="NOT_ACCEPTED")
    out.write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")
    print(len(checks), "checks passed; final DISABLED")

if __name__ == "__main__":
    os.umask(0o077)
    main(*map(Path, sys.argv[1:]))
