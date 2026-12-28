import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

from matrix import ROOT, load_pinned, reconcile, prior

def run():
    d=load_pinned(); h=prior.matrix()
    out=reconcile(d,h)
    assert out==json.loads((ROOT/"r28bv/readiness.json").read_bytes())
    assert out["status_counts"]==h["historical_status_counts"]
    assert sum(out["category_counts"].values())==27 and out["project_complete"] is False
    checks=["27 exact gates and frozen dispositions"]
    def reject(label,path,mutate):
        bad=copy.deepcopy(d); mutate(bad[path])
        try:reconcile(bad,h)
        except ValueError:checks.append(label);return
        raise AssertionError(label)
    reject("CA wheel identity substitution refused","r28bp/ca-observation.json",lambda j:j.update(upstream_wheel_sha256="0"*64))
    reject("unverified tag promotion refused","r28bv/tag-recheck.json",lambda j:j.update(github_tag_signature_verified=True))
    reject("candidate version mismatch refused","r28bs/observation.json",lambda j:j["packages"][0].update(version="0"))
    reject("OSV security overclaim refused","r28bs/observation.json",lambda j:j.update(comprehensive_security_verified=True))
    reject("missing fixed-event obligation refused","r28bs-a/observation.json",lambda j:j.update(groups_no_complete_recorded_fixed_event=0))
    reject("recovery identity drift refused","r28bu/observation.json",lambda j:j.update(identity="0"*64))
    reject("active restored slot refused","r28bu/observation.json",lambda j:j["restored_state"].update(selected="ACTIVE"))
    reject("managed change refused","r28bu/observation.json",lambda j:j.update(managed_modified=True))
    reject("dependency gate promotion refused","r28br/closure.json",lambda j:j.update(dependency_gate="PASS"))
    reject("historical status rewrite refused","r28bl/readiness.json",lambda j:j["gates"][0].update(status="PASS"))
    path="r28bl/readiness.json"
    pins=json.loads((ROOT/"r28bv/pins.json").read_bytes())
    with tempfile.TemporaryDirectory(dir=ROOT,prefix=".r28bv-test-") as tmp:
        root=Path(tmp); f=root/path; f.parent.mkdir()
        f.write_bytes((ROOT/path).read_bytes())
        assert prior.repo_read(root,path,pins[path])==f.read_bytes()
        f.write_bytes(b"changed")
        try:prior.repo_read(root,path,pins[path])
        except ValueError:checks.append("actual changed pinned file refused")
        else:raise AssertionError("changed file admitted")
        f.unlink(); f.symlink_to(ROOT/path)
        try:prior.repo_read(root,path,pins[path])
        except (ValueError,OSError):checks.append("actual symlink refused")
        else:raise AssertionError("symlink admitted")
    p=subprocess.run([sys.executable,"-B",str(ROOT/"r28bv/matrix.py"),"--require-production"],capture_output=True)
    assert p.returncode==3 and json.loads(p.stdout)==out
    checks.append("strict production exit 3")
    for label in checks:print(label+": PASS")
    print(len(checks),"evidence groups passed")
if __name__=="__main__":run()
