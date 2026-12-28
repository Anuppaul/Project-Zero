"""Actual candidate integrity and export checks against fresh materialization."""
import json
from pathlib import Path
import sys
from inventory import inventory,cdx,ROOT

def main(site):
    data=inventory(site)
    recorded=json.loads((ROOT/"r28bw/sbom.json").read_bytes())
    assert data==recorded
    export=cdx(data)
    assert export==json.loads((ROOT/"r28bw/cyclonedx.json").read_bytes())
    checks=["exact candidate replay and export"]
    def check(label,condition):
        assert condition,label
        checks.append(label)
    ps=data["packages"]; edges=data["edges"]
    check("all packages and files attributed",len(ps)==29 and sum(p["file_count"] for p in ps)==973)
    check("all bytes accounted",sum(p["bytes"] for p in ps)==data["logical_file_bytes"]==29218074)
    check("six external RECORD omissions retained",sum(p["excluded_external_hashed"] for p in ps)==6)
    check("all metadata declares a license",sum(bool(p["license_expression"] or p["legacy_license"]) for p in ps)==29)
    check("all declared notice files present",data["unmatched_declared_license_files"]==0 and all(p["notice_files"] for p in ps))
    check("four ELF files measured",sum(len(p["elf_files"]) for p in ps)==4 and sum(e["bytes"] for p in ps for e in p["elf_files"])==data["native_elf_bytes"])
    refs={p["name"]:p["purl"] for p in ps}
    check("export component refs unique",len({p["bom-ref"] for p in export["components"]})==29)
    check("export dependency graph exact",{(e["ref"],v) for e in export["dependencies"] for v in e["dependsOn"]}=={(refs[e["source"]],refs[e["target"]]) for e in edges} and len(edges)==47)
    check("no legal or security certification",data["legal_review"]=="NOT_PERFORMED" and data["security_certification"] is False and data["production"]=="NOT_ACCEPTED")
    # Mutation tests operate on isolated replay source only; restore exactly.
    def reject(label):
        try: inventory(site)
        except (ValueError,OSError): checks.append(label)
        else: raise AssertionError(label)
    member=site/ps[0]["notice_files"][0]["path"]
    b=member.read_bytes()
    member.write_bytes(b+b"altered")
    reject("altered notice rejected")
    member.unlink()
    reject("missing member rejected")
    member.symlink_to(site/ps[1]["notice_files"][0]["path"])
    reject("symlink rejected")
    member.unlink();member.write_bytes(b)
    ghost=site/"unexpected"
    ghost.write_bytes(b"x")
    reject("unattributed file rejected")
    ghost.unlink()
    check("exact restored candidate",inventory(site)==data)
    for label in checks: print(label+": PASS")
    print(len(checks),"inventory groups passed")

if __name__=="__main__":main(Path(sys.argv[1]))
