"""Actual local recovery rehearsal with pinned R28-BT candidate."""
import json
import os
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch

from recovery import Rehearsal, SCOPE
from qualify import Lab, DISABLED, snapshot, identity

ROOT = Path(__file__).resolve().parent.parent

def refused(fn):
    try:
        fn()
    except (OSError, ValueError):
        return
    raise AssertionError("unexpected acceptance")

def run(source, work, report):
    pinned = json.loads((ROOT / "r28bt/observation.json").read_bytes())["identity"]
    assert identity(snapshot(source)) == pinned
    original = Lab.create(work / "original", pinned)
    original.distribute(source)
    original.install()
    r = Rehearsal(work, pinned)
    checks = []
    initial = original.state()
    def check(label, condition):
        assert condition, label
        checks.append(label)
    check("production scope denied", r.decision("PRODUCTION", initial) == "DENY_SCOPE")
    refused(lambda: r.backup_create("PRODUCTION", initial))
    check("production backup refused", not r.backup.exists())
    check("missing backup denies readiness", r.decision(SCOPE, initial) == "DENY_INTEGRITY")
    refused(lambda: r.restore(SCOPE, initial))
    check("missing backup denies restore", not (work/"restored").exists())
    r.backup_create(SCOPE, initial)
    check("exact independent backup", identity(snapshot(r.backup, True)) == pinned)
    refused(lambda: r.backup_create(SCOPE, initial))
    check("backup overwrite refused", identity(snapshot(r.backup, True)) == pinned)
    check("exact disabled lab preflight", r.decision(SCOPE, initial) == "LAB_PREFLIGHT_READY")
    check("state mismatch denies readiness", r.decision(SCOPE, {"epoch": 1, "selected": DISABLED}) == "DENY_STATE")
    member = next(row[0] for row in snapshot(r.backup, True) if row[1] == "file" and row[3] > 0)
    original_file = original.site() / member
    backup_file = r.backup / member
    clean = backup_file.read_bytes()
    check("backup is independent inode", original_file.stat().st_ino != backup_file.stat().st_ino)
    backup_file.write_bytes(b"damaged backup")
    check("damaged backup denies readiness", r.decision(SCOPE, initial) == "DENY_INTEGRITY")
    refused(lambda: r.restore(SCOPE, initial))
    check("damaged backup denies restore", not (work/"restored").exists())
    backup_file.write_bytes(clean)
    selected = original.switch(initial, pinned)
    check("selected lab denies readiness", r.decision(SCOPE, selected) == "DENY_STATE")
    refused(lambda: r.restore(SCOPE, selected))
    check("selected lab denies restore", not (work/"restored").exists())
    original_file.write_bytes(b"damaged installation")
    (original.root / "bundle" / member).write_bytes(b"damaged distribution")
    refused(original.verify)
    check("original installation corruption detected", original_file.read_bytes() != clean)
    disabled = original.switch(selected, DISABLED)
    check("damaged original disabled", disabled == {"epoch": 2, "selected": DISABLED})
    check("damaged original denies readiness", r.decision(SCOPE, disabled) == "DENY_INTEGRITY")
    refused(lambda: r.restore(SCOPE, initial))
    check("stale restore denied", not (work/"restored").exists())
    refused(lambda: r.restore("PRODUCTION", disabled))
    check("production restore denied", not (work/"restored").exists())
    restored = r.restore(SCOPE, disabled)
    check("backup-only fresh restore exact", identity(snapshot(restored.site(), True)) == pinned)
    check("original remains disabled and damaged", original.state() == disabled and original_file.read_bytes() != clean)
    refused(lambda: r.restore(SCOPE, disabled))
    check("restore overwrite refused", restored.state() == {"epoch": 0, "selected": DISABLED})
    # Separate failure rehearsal: interruption after new root creation leaves
    # no selection and no reusable restore target.
    failed = work/"failure"
    failed.mkdir(mode=0o700)
    lab = Lab.create(failed/"original", pinned)
    lab.distribute(source)
    lab.install()
    rr = Rehearsal(failed, pinned)
    rr.backup_create(SCOPE, lab.state())
    with patch.object(Lab, "install", side_effect=OSError("injected before install")):
        refused(lambda: rr.restore(SCOPE, lab.state()))
    partial = Lab(failed/"restored", pinned)
    check("interrupted restore disabled", partial.state() == {"epoch": 0, "selected": DISABLED})
    refused(lambda: rr.restore(SCOPE, lab.state()))
    check("partial restore not reusable", not (partial.root/"slot").exists())
    # Actual restored candidate tests, no production launcher.
    py = restored.root/"slot/venv/bin/python"
    with (work/"closure.json").open("wb") as f:
        subprocess.run([sys.executable,"-B",str(ROOT/"r28br/closure.py"),str(restored.site())],check=True,stdout=f)
    check("restored dependency closure", (work/"closure.json").read_bytes() == (ROOT/"r28br/closure.json").read_bytes())
    with (work/"claims.json").open("wb") as f:
        subprocess.run(["unshare","-Urn",str(py),"-I","-B",str(ROOT/"r28bs-b/claims_matrix.py"),"candidate"],check=True,stdout=f)
    check("112 restored JWT cases", (work/"claims.json").read_bytes() == (ROOT/"r28bs-b/candidate.json").read_bytes())
    fixture = work/"fixture"
    subprocess.run([sys.executable,"-B",str(ROOT/"r28r/lab_setup.py"),str(fixture)],check=True)
    with (work/"wire.json").open("wb") as f:
        subprocess.run(["unshare","-Urn","node",str(ROOT/"r28r/wire-client.mjs"),str(fixture),str(fixture/"node-out"),str(py)],check=True,stdout=f)
    check("63 restored stdio cases", json.loads((work/"wire.json").read_bytes())["results"] == json.loads((ROOT/"r28br/wire-observation.json").read_bytes())["cases"])
    sys.path.insert(0,str(ROOT/"r28r"))
    import lab_setup
    lab_setup.exact(fixture)
    restored.verify()
    check("final exact backup and disabled restoration", identity(snapshot(r.backup,True)) == pinned and restored.state() == {"epoch":0,"selected":DISABLED})
    result = dict(schema="PZDBES-LAB-RECOVERY-1",identity=pinned,checks=checks,
                  original_state=original.state(),restored_state=restored.state(),
                  production="NOT_ACCEPTED",authority="SYNTHETIC_LAB_ONLY",managed_modified=False)
    report.write_text(json.dumps(result,sort_keys=True,indent=2)+"\n")
    print(len(checks),"recovery checks passed; production NOT_ACCEPTED")

if __name__ == "__main__":
    os.umask(0o077)
    run(*map(Path,sys.argv[1:]))
