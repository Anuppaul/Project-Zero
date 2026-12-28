"""External pinned byte-layout derivation of consolidated control bootstrap."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def derive():
    b=(ROOT/"r28cl/layout.py").read_bytes();assert hashlib.sha256(b).hexdigest()=="0197dd7681fbe907b56af181d527385db53d35af324dc58202e71390f4ffd01e";s=b.decode()
    a=s.index("    for i,(name,src,dst,ack,sync) in enumerate(OPS):");e=s.index('    L("absent");')
    c=s.index('    for n,c in (("usage",1)')
    pre=s[:a]
    pre=once(pre,"PINS=(","RUNTIME=(")
    anchor='STATES=(".pz-candidate.stage","candidate.disabled","candidate.active")'
    pre=once(pre,anchor,'''PINS=(
 ("r28cm/dbes-lifetime-release-manager",62486,"e6fd0015cb0cddfbabcafcf949ddc54755077ea7f7b039838afae9ce9df89591"),
 ("r28cm/dbes-active-release-dispatch",66152,"2ecdb9e99e8d2d92a5fac5cfd539330def5e16971d1fcdf15cc8c88f35cfaac9"),
 ("r28cm/dbes-release-intent-quarantine",1656,"66b6150588ed71dae6334c5fa95c7c658654000ecb54583aa5d92cb98d1f0db5"),
)
STATES=(".pz-control.stage","control.ready")''')
    pre=once(pre,"    a=Image();h,L,j=a.h,a.label,a.rel",'''    runtime=[]
    for p,n,d in RUNTIME:
        b=(ROOT/p).read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==d;runtime.append(b)
    assert blobs[0].endswith(b"".join(runtime)) and blobs[1].endswith(b"".join(runtime))
    a=Image();h,L,j=a.h,a.label,a.rel''')
    pre=once(pre,"640,1024,49152","640,1024,73728").replace("4881ec00e00000","4881ec00500100")
    pre=once(pre,'ja=lambda l:j("0f87",l);go=','ja=lambda l:j("0f87",l);jae=lambda l:j("0f83",l);go=')
    core=s[e:c]
    tail='''    for n,c in (("usage",1),("conflict",2),("tree",3),("io",4),("busy",40),("lease.error",41),("release.block",54)):
        L(n);h("bf"+imm(c));go("fail")
    L("fail");cmp(COMMIT,0);z("exit");h("bf05000000")
    L("exit");sc(60);h("0f0b")
    for i,n in enumerate(("install","verify","resync","handoff-disabled","handoff-active")):L("arg."+str(i));a.b.extend(n.encode()+b"\\0")
    for i,n in enumerate(STATES):L("state."+str(i));a.b.extend(n.encode()+b"\\0")
    for n,v in (("ack",ACK.encode()+b"\\0"),("dot",b".\\0"),("release.marker",b".pz-release.intent\\0"),("runtime.stage",b".pz-candidate.stage\\0"),("runtime.disabled",b"candidate.disabled\\0"),("runtime.active",b"candidate.active\\0"),("magic",b"PZCNHAND")):L(n);a.b.extend(v)
    for i,(p,_,_) in enumerate(PINS):L("file."+str(i));a.b.extend(Path(p).name.encode()+b"\\0")
    for i,(p,_,_) in enumerate(RUNTIME):L("runtime.file."+str(i));a.b.extend(Path(p).name.encode()+b"\\0")
    L("pins")
    for _,n,d in (*PINS,*RUNTIME):a.b.extend(n.to_bytes(8,"little")+bytes.fromhex(d))
    for i,b in enumerate(blobs):
        L("data."+str(i))
        if i==0:
            a.b.extend(b[:-sum(map(len,runtime))])
            for k,v in enumerate(runtime):L("runtime.data."+str(k));a.b.extend(v)
        else:a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-compatible-release-bootstrap";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\\n");print(len(b),hashlib.sha256(b).hexdigest())
'''
    return pre+(ROOT/"r28cn/control_main.pyfrag").read_text()+core+tail
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    (d/"layout.py").write_text(derive())
