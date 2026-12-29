"""Offline normalization of pinned Unicode 15.1.0 segmentation data."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
SOURCES={
 "auxiliary/GraphemeBreakProperty.txt":"a7e52eee647e52dc210b8719b4d7037276f4b353810293d69377fc46374cec3f",
 "auxiliary/GraphemeBreakTest.txt":"ed9c5e92fd0911ccbeeb63c97cb19c519ea272ff1112ce843abd991582dd848f",
 "DerivedCoreProperties.txt":"f55d0db69123431a7317868725b1fcbf1eab6b265d756d1bd7f0f6d9f9ee108b",
 "emoji/emoji-data.txt":"d7aef489c8fe4c14f09ea5695200277c6b93ac82ac60845cdd2161b0d6835cc1"}
GCB={"Other":0,"CR":1,"LF":2,"Control":3,"Extend":4,"ZWJ":5,"Regional_Indicator":6,"Prepend":7,"SpacingMark":8,"L":9,"V":10,"T":11,"LV":12,"LVT":13}
INCB={"Consonant":1,"Extend":2,"Linker":3}
NOTICE="# Modified/normalized from Unicode 15.1.0 data. © 2023 Unicode, Inc. See ../UNICODE-LICENSE.txt.\n"
def extract(source,out):
    out.mkdir(parents=True,exist_ok=True)
    texts={}
    for p,pin in SOURCES.items():
        raw=(source/p).read_bytes();assert hashlib.sha256(raw).hexdigest()==pin,p;texts[p]=raw.decode()
    for name,p,filter_ in (
      ("gcb.txt","auxiliary/GraphemeBreakProperty.txt",lambda a:True),
      ("ep.txt","emoji/emoji-data.txt",lambda a:a[1]=="Extended_Pictographic"),
      ("incb.txt","DerivedCoreProperties.txt",lambda a:a[1]=="InCB")):
        rows=[]
        for line in texts[p].splitlines():
            line=line.split("#")[0].strip()
            if not line:continue
            parts=[x.strip() for x in line.split(";")]
            if filter_(parts):rows.append(";".join(parts))
        (out/name).write_text(NOTICE+"\n".join(rows)+"\n")
    vec=[l.split("#")[0].strip() for l in texts["auxiliary/GraphemeBreakTest.txt"].splitlines() if l.split("#")[0].strip()]
    (out/"break-test.txt").write_text(NOTICE+"\n".join(" ".join(v.split()) for v in vec)+"\n")
def properties(src=HERE/"ucd"):
    a=bytearray(0x110000)
    for name in ("gcb.txt","ep.txt","incb.txt"):
        for line in (src/name).read_text().splitlines():
            if not line or line.startswith("#"):continue
            fields=line.split(";");r=fields[0].split("..");lo,hi=int(r[0],16),int(r[-1],16)
            assert 0<=lo<=hi<len(a)
            if name=="gcb.txt":val=GCB[fields[1]];mask=15
            elif name=="ep.txt":assert fields[1]=="Extended_Pictographic";val=16;mask=16
            else:assert fields[1]=="InCB";val=INCB[fields[2]]<<5;mask=96
            for i in range(lo,hi+1):a[i]=(a[i]&~mask)|val
    return a
def asset(src=HERE/"ucd"):
    a=properties(src);rows=[(0,a[0])]
    for i in range(1,len(a)):
        if a[i]!=a[i-1]:rows.append((i,a[i]))
    return struct.pack("<8sII",b"PZGRP151",len(rows),0)+b"".join(struct.pack("<II",*r) for r in rows)
if __name__=="__main__":
    if len(sys.argv)==4 and sys.argv[1]=="extract":extract(Path(sys.argv[2]),Path(sys.argv[3]))
    elif len(sys.argv)==2:Path(sys.argv[1]).write_bytes(asset())
    else:raise SystemExit("extract SOURCE OUT or OUTPUT_ASSET")
