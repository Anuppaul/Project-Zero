"""External Unicode 15.1.0 data packing; no generated runtime instructions."""
import hashlib,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
PROFILE="AL HL NU ID CM ZWJ SP ZW WJ GL BK CR LF NL RI EB EM".split()
CLASSES=PROFILE+sorted(set("AI AK AL AP AS B2 BA BB BK CB CJ CL CM CP CR EB EM EX GL H2 H3 HL HY ID IN IS JL JT JV LF NL NS NU OP PO PR QU RI SA SG SP SY VF VI WJ XX ZW ZWJ".split())-set(PROFILE))
ID={v:i for i,v in enumerate(CLASSES)}
NOTICE="# Normalized Unicode 15.1.0 data. Copyright 2023 Unicode, Inc. See ../UNICODE-LICENSE.txt.\n"
def rows(p):
    for line in p.read_text().splitlines():
        line=line.split("#")[0].strip()
        if line:yield [x.strip() for x in line.split(";")]
SOURCES={
    "LineBreak.txt":"a55cdc118493491e0a9c885b48eda953a6258a1e218f6050a11891231c79683f",
    "auxiliary/LineBreakTest.txt":"ae7af38ceb2d34e8382b43f08abce0835b1d44aba3b98a1d17ea8f5252284376",
    "extracted/DerivedGeneralCategory.txt":"760720ac034f96b630a3055879a744e0907184e8aa811e89ba34583a7a487e85",
}
def extract(root):
    for p,h in SOURCES.items():assert hashlib.sha256((root/p).read_bytes()).hexdigest()==h,p
    for src,out,filter_ in [("LineBreak.txt","line-break.txt",lambda x:True),("extracted/DerivedGeneralCategory.txt","unassigned.txt",lambda x:x[1]=="Cn")]:
        (HERE/"ucd"/out).write_text(NOTICE+"\n".join(";".join(x) for x in rows(root/src) if filter_(x))+"\n")
    raw=(root/"auxiliary/LineBreakTest.txt").read_text()
    (HERE/"ucd"/"line-break-test.txt").write_text(NOTICE+"\n".join(" ".join(l.split("#")[0].split()) for l in raw.splitlines() if l.split("#")[0].strip())+"\n")
def range_(s):
    r=s.split("..");return int(r[0],16),int(r[-1],16)
def properties():
    a=bytearray([ID["XX"]])*0x110000
    for r,c in rows(HERE/"ucd/line-break.txt"):
        lo,hi=range_(r);a[lo:hi+1]=bytes([ID[c]])*(hi-lo+1)
    cn=bytearray(len(a))
    for r,c in rows(HERE/"ucd/unassigned.txt"):
        assert c=="Cn";lo,hi=range_(r);cn[lo:hi+1]=b"\1"*(hi-lo+1)
    for r,c in rows(HERE.parent/"r30cb/ucd/ep.txt"):
        assert c=="Extended_Pictographic"
        lo,hi=range_(r)
        for i in range(lo,hi+1):
            if cn[i]:a[i]|=64
    return a
def asset():
    a=properties();r=[(0,a[0])]
    for i in range(1,len(a)):
        if a[i]!=a[i-1]:r.append((i,a[i]))
    return struct.pack("<8sII",b"PZLB151\0",len(r),0)+b"".join(struct.pack("<II",*q) for q in r)
if __name__=="__main__":extract(Path(sys.argv[1]))
