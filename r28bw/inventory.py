"""External metadata/byte audit for an exact isolated candidate, not runtime."""
import base64
import csv
import io
import hashlib
import importlib.metadata as md
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r28bt"))
from qualify import snapshot, identity, regular
sys.path.insert(0,str(ROOT/"r28br"))
import closure

def need(ok,msg):
    if not ok: raise ValueError(msg)

def read(name):
    return json.loads((ROOT/name).read_bytes())

def sha(b): return hashlib.sha256(b).hexdigest()

def dependency_edges(ds,expected):
    # Evaluate the frozen host closure extras, including base requirements.
    extras={p["name"]:p["extras"] for p in expected["packages"]}
    edges=set()
    for n,d in ds.items():
        for line in d.requires or []:
            r=Requirement(line)
            if r.marker and not any(r.marker.evaluate({"extra":e}) for e in ["",*extras[n]]):continue
            dep=canonicalize_name(r.name)
            need(not r.url and dep in ds and r.specifier.contains(ds[dep].version,prereleases=True),"dependency mismatch")
            edges.add((n,dep,str(r.specifier)))
    frozen={(r["from"],r["to"],r["specifier"]) for r in read("r28r/dependency-evidence.json")["optional_mcp"]["edges"]}
    need(edges==frozen and len(edges)==47,"edge inventory changed")
    return [dict(source=a,target=b,specifier=c) for a,b,c in sorted(edges)]

def elf_info(path,b):
    need(len(b)>=64 and b[4:6]==b"\x02\x01","ELF format")
    need(int.from_bytes(b[18:20],"little")==62,"ELF architecture")
    p=subprocess.run(["readelf","-dW",str(path)],capture_output=True,text=True,check=True,timeout=10,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    deps=re.findall(r"\(NEEDED\)\s+Shared library: \[([^\]]+)\]",p.stdout)
    need(len(deps)==p.stdout.count("(NEEDED)") and all(re.fullmatch(r"[A-Za-z0-9_.+-]+",x) for x in deps),"ELF NEEDED parse")
    return dict(bytes=len(b),sha256=sha(b),direct_needed=sorted(set(deps)),has_rpath_or_runpath=bool(re.search(r"\((?:RPATH|RUNPATH)\)",p.stdout)))

def inventory(site):
    expected=read("r28br/closure.json")
    materialized=read("r28br/materialized.json")
    pinned=read("r28bt/observation.json")
    rows=snapshot(site)
    need(identity(rows)==pinned["identity"],"candidate tree identity mismatch")
    need(closure.close(site)==expected,"closure mismatch")
    actual={r[0]:r for r in rows if r[1]=="file"}
    ds={}
    for d in md.distributions(path=[str(site)]):
        name=canonicalize_name(d.metadata["Name"])
        need(name not in ds,"duplicate distribution")
        ds[name]=d
    edges=dependency_edges(ds,expected)
    by_name={p["name"]:p for p in materialized["packages"]}
    seen=set();out=[]
    for name,d in sorted(ds.items()):
        files=[];licenses=[];elf=[];omitted=0;record=0
        m=d.metadata
        # importlib.metadata.files can filter absent external paths; parse
        # the original RECORD bytes so excluded rows remain visible.
        records=list(csv.reader(io.StringIO(d.read_text("RECORD"))))
        need(all(len(row)==3 for row in records) and len({row[0] for row in records})==len(records),"RECORD shape")
        for n,record_hash,record_size in records:
            if ".." in PurePosixPath(n).parts:
                omitted+=bool(record_hash)
                continue
            if not record_hash and not n.endswith(".dist-info/RECORD"):continue
            need(n in actual and n not in seen,"unmapped or duplicate member")
            seen.add(n)
            b=regular(site/n)
            need(actual[n][3:]==[len(b),sha(b)],"member drift")
            if record_hash:
                need(record_hash=="sha256="+base64.urlsafe_b64encode(hashlib.sha256(b).digest()).decode().rstrip("=") and record_size==str(len(b)),"RECORD mismatch")
            else:
                need(record_size=="","unhashed RECORD size")
                record+=1
            files.append([n,len(b),sha(b)])
            lower=PurePosixPath(n).name.lower()
            if lower.startswith(("license","copying","notice","authors")):
                # Only aggregate digest and relative package file name; no contents.
                licenses.append(dict(path=n,bytes=len(b),sha256=sha(b)))
            if b.startswith(b"\x7fELF"):
                elf.append(dict(path=n,**elf_info(site/n,b)))
        p=by_name[name]
        need(record==1 and len(files)==p["copied_files"] and omitted==p["excluded_external_hashed"],"materialized counts")
        decl=sorted(m.get_all("License-File",[]))
        unmatched=[x for x in decl if not any(y["path"].endswith("/licenses/"+x) or y["path"].endswith(".dist-info/"+x) for y in licenses)]
        out.append(dict(name=name,version=d.version,purl="pkg:pypi/"+name+"@"+d.version,source=p["source"],
                        file_count=len(files),bytes=sum(x[1] for x in files),file_inventory_sha256=sha(json.dumps(sorted(files),separators=(",",":")).encode()),
                        excluded_external_hashed=omitted,license_expression=m.get("License-Expression"),legacy_license=m.get("License"),
                        license_classifiers=sorted(x for x in m.get_all("Classifier",[]) if x.startswith("License ::")),
                        declared_license_files=decl,unmatched_declared_license_files=unmatched,
                        notice_files=sorted(licenses,key=lambda x:x["path"]),elf_files=sorted(elf,key=lambda x:x["path"])))
    need(seen==set(actual) and len(seen)==973 and len(out)==29,"tree attribution incomplete")
    need(identity(snapshot(site))==pinned["identity"],"candidate drift")
    return dict(schema="PZDBES-CANDIDATE-SBOM-1",package_tree_identity=pinned["identity"],
                scope="EXACT_SAME_HOST_ISOLATED_PYTHON_PACKAGE_TREE_ONLY",
                package_count=len(out),file_count=len(seen),logical_file_bytes=sum(p["bytes"] for p in out),
                dependency_edge_count=len(edges),edges=edges,packages=out,
                license_expression_count=sum(bool(p["license_expression"]) for p in out),
                legacy_only_license_count=sum(not p["license_expression"] and bool(p["legacy_license"]) for p in out),
                notice_file_count=sum(len(p["notice_files"]) for p in out),
                unmatched_declared_license_files=sum(len(p["unmatched_declared_license_files"]) for p in out),
                native_elf_count=sum(len(p["elf_files"]) for p in out),native_elf_bytes=sum(e["bytes"] for p in out for e in p["elf_files"]),
                excluded_external_hashed=sum(p["excluded_external_hashed"] for p in out),
                legal_review="NOT_PERFORMED",security_certification=False,production="NOT_ACCEPTED",gate_promoted=False)

def cdx(data):
    # CycloneDX-shaped 1.5 JSON exchange inventory. No formal schema claim.
    # License assertions are retained as raw metadata properties, not a concluded license.
    components=[]
    for p in data["packages"]:
        props=[{"name":"pz:source","value":p["source"]},
               {"name":"pz:package-file-inventory-sha256","value":p["file_inventory_sha256"]},
               {"name":"pz:logical-file-bytes","value":str(p["bytes"])}]
        for field in ("license_expression","legacy_license"):
            if p[field]:props.append({"name":"pz:declared-"+field.replace("_","-"),"value":p[field]})
        components.append(dict(type="library",name=p["name"],version=p["version"],purl=p["purl"],**{"bom-ref":p["purl"]},properties=props))
    refs={p["name"]:p["purl"] for p in data["packages"]}
    deps=[dict(ref=refs[n],dependsOn=sorted({refs[e["target"]] for e in data["edges"] if e["source"]==n})) for n in sorted(refs)]
    return dict(bomFormat="CycloneDX",specVersion="1.5",version=1,components=components,dependencies=deps)

def dump(path,value):path.write_text(json.dumps(value,sort_keys=True,indent=2)+"\n")

if __name__=="__main__":
    site,out=map(Path,sys.argv[1:]);data=inventory(site)
    dump(out/"sbom.json",data);dump(out/"cyclonedx.json",cdx(data))
    print(data["package_count"],"packages",data["file_count"],"files",data["dependency_edge_count"],"edges",data["logical_file_bytes"],"bytes")
