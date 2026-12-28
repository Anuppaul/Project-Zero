"""External pinned source derivation; literal packing, no assembler."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def src(p,d):
    b=(ROOT/p).read_bytes();assert hashlib.sha256(b).hexdigest()==d;return b.decode()
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
CL="0197dd7681fbe907b56af181d527385db53d35af324dc58202e71390f4ffd01e"
Q="f653a796848a35df503d5f7a1fe388d275c1a76cbd385e940f41ea6130f19db3"
def manager():
    s=src("r28cl/layout.py",CL)
    a='    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")\n'
    s=once(s,a,a+'''    h("bf03000000");j("488d35","release.marker");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("release.clear");h("4885c0");z("release.block");go("io")
    L("release.clear")
''')
    s=once(s,'    L("exit");sc(60);h("0f0b")','''    L("release.block");h("bf36000000");go("exit")
    L("exit");sc(60);h("0f0b")
    L("release.marker");a.b.extend(b".pz-release.intent\\0")''')
    return s.replace("dbes-marked-release-candidate","dbes-lifetime-release-manager")
def quarantine():
    s=src("r28cj/quarantine_layout.py",Q)
    s=once(s,'for name in ("capture","stage","intent"):','for name in ("intent",):')
    s=s.replace(".pz-guardian.intent",".pz-release.intent").replace("dbes-marked-receipt-quarantine","dbes-release-intent-quarantine")
    return s
def dispatcher():
    s=src("r28cl/layout.py",CL)
    a=s.index("    for i,(name,src,dst,ack,sync) in enumerate(OPS):")
    b=s.index('    L("absent");')
    c=s.index('    for n,c in (("usage",1)')
    pre=s[:a].replace('4881ec00e00000','4881ec00b00100').replace('"rdx":"498d9424"','"rdx":"498d9424","r10":"4d8d9424"')
    core=s[b:c].replace('h("bf03000000")','h("bf07000000")')
    anchor='        put(SIZE,n);ptr(NAME,"file."+str(i));ptr(DATA,"data."+str(i));call("file.verify")'
    core=once(core,anchor,anchor+'''
        cmp(SEL,i);nz("not.selected."+str(i));put(SLEN,n);addr("rsi",BUF);addr("rdi",SBUF);h("b9"+imm(n)+" f3a4");L("not.selected."+str(i))''')
    tail='''    for n,c in (("usage",60),("conflict",61),("tree",62),("io",63),("busy",64),("lease.error",65),("marker.block",66),("marker.uncertain",67),("marker.removal.uncertain",68),("child.bad",69)):
        L(n);h("bf"+imm(c));go("exit")
    L("exit");sc(60);h("0f0b")
    for i,top in enumerate(("guard","quarantine","confirm","state")):L("top."+str(i));a.b.extend(top.encode()+b"\\0")
    for i,groups in ((0,(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),)),(2,(("build-v2","inspect","authority-snapshot","lab-as2m","lab-fsize512k","lab-nofile128","lab-timeout"),("0","10","11","unknown-exit"),("owner-quiescent",)))):
        for k,g in enumerate(groups):
            for x,v in enumerate(g):L(f"v.{i}.{k}.{x}");a.b.extend(v.encode()+b"\\0")
    for k,(v,ack) in enumerate((("capture","owner-quiescent"),("stage","owner-quiescent"),("intent","owner-verified-quiescent"))):
        L("q."+str(k));a.b.extend(v.encode()+b"\\0");L("qack."+str(k));a.b.extend(ack.encode()+b"\\0")
    for n,v in (("snapshot",b"snapshot\\0"),("reconcile",b"reconcile\\0"),("owner",ACK.encode()+b"\\0"),("release.marker",b".pz-release.intent\\0"),("magic",b"PZRELINT"),("mem",b"pz-active-release-tool\\0"),("empty",b"\\0"),("dot",b".\\0")):L(n);a.b.extend(v)
    for i,n in enumerate(STATES):L("state."+str(i));a.b.extend(n.encode()+b"\\0")
    for i,(p,_,d) in enumerate(PINS):
        L("file."+str(i));a.b.extend(Path(p).name.encode()+b"\\0");L("pin."+str(i));a.b.extend(bytes.fromhex(d))
    for i,b in enumerate(blobs):L("data."+str(i));a.b.extend(b)
    return elf(a.finish())
if __name__=="__main__":
    d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    b=layout();p=d/"dbes-active-release-dispatch";p.write_bytes(b);p.chmod(0o755);p.with_suffix(".hex").write_text(b.hex(" ")+"\\n");print(len(b),hashlib.sha256(b).hexdigest())
'''
    return pre+(ROOT/"r28cm/dispatch_main.pyfrag").read_text()+core+tail
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    for n,s in (("manager_layout.py",manager()),("quarantine_layout.py",quarantine()),("dispatcher_layout.py",dispatcher())):(out/n).write_text(s)
