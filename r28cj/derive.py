"""External pinned source derivation of persistent marker-aware lifecycle and recovery."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def source(path,pin):
    b=(ROOT/path).read_bytes();assert hashlib.sha256(b).hexdigest()==pin;return b.decode()
def frag(n):return (ROOT/"r28cj"/n).read_text()
def absent(dirfd,err="marker.uncertain"):
    return f'''    h("bf"+imm({dirfd}));j("488d35","marker.name");addr("rdx",ST);h("41ba00010000");sc(262)
    h("4883f8fe");z("marker.absent");h("4885c0");z("marker.block");go("{err}")
    L("marker.absent")
'''
def guardian():
    s=source("r28ci/layout.py","e6cb17c662144e360f04aa9ecfdee6a77d21e073bb4f466de858470e2058f44b")
    s=once(s,'j("488d05","arg."+str(i));storeq(SELECT);go("admit")','j("488d05","arg."+str(i));storeq(SELECT);put(324,i);go("admit")')
    anchor='    edi(LOCK);h("be06000000");sc(73);h("4883f8f5");z("busy");zero("lease.error")\n'
    s=once(s,anchor,anchor+absent(6))
    anchor='    call("now");error("setup");h("48ba"+struct.pack("<Q",2000000000 if lab else 20000000000).hex()+" 4801d0");storeq(DEAD)\n    sc(57);error("setup");h("4885c0");z("child");store(ROOTPID)'
    s=once(s,anchor,frag("marker_create.pyfrag")+anchor.replace('error("setup")','error("marker.uncertain")'))
    anchor='    L("drain.error");h("4883f8fc");z("drain");h("4883f8f6");nz("hold") # -ECHILD = -10\n'
    s=once(s,anchor,anchor+frag("marker_clear.pyfrag"))
    anchor='    L("exit");sc(60);h("0f0b")'
    s=once(s,anchor,frag("marker_helpers.pyfrag")+anchor+'\n    L("marker.name");a.b.extend(b".pz-guardian.intent\\0")\n    L("marker.magic");a.b.extend(b"PZINTN01")\n    L("marker.pin");a.b.extend(bytes.fromhex(pin))')
    return s.replace("dbes-lifecycle-guardian","dbes-marked-lifecycle-guardian").replace("dbes-lab-lifecycle-guardian","dbes-lab-marked-lifecycle-guardian")
def recovery(confirm=False):
    if confirm:
        s=source("r28ch/confirm_layout.py","f7fbded806aab13a311615b5ebbe98906c73058bfcf79ba4b182a39c587eb3c7")
        anchor='    h("418bbc24"+imm(172)+" be06000000");sc(73);h("4883f8f5");z("lease.busy");h("4885c0");nz("lease.error")\n'
        s=once(s,anchor,anchor+absent(3))
        old,new="dbes-leased-receipt-confirm","dbes-marked-receipt-confirm"
    else:
        s=source("r28ch/quarantine_layout.py","fe9854963862505f4002e9f242d6e2248dc01585d6d7b0e75b31c8d51606e57f")
        s=once(s,'    h("498b7718") # argc 3 => argv[2] offset24 (argv0 at8)\n    j("488d3d","ack");h("b910000000 f3a6");nz("usage")\n','')
        s=once(s,'    for name in ("capture","stage"):', '    for name in ("capture","stage","intent"):')
        anchor='        j("488d05","src."+name);storeq(SRC);j("488d05","dst."+name);storeq(DST);go("admit")'
        s=once(s,anchor,'''        h("498b7718");j("488d3d","intent.ack" if name=="intent" else "ack");h("b9"+imm(len("owner-verified-quiescent" if name=="intent" else "owner-quiescent")+1)+" f3a6");nz("usage")
        h("41c78424"+imm(216)+imm(1 if name=="intent" else 0))
'''+anchor)
        anchor='    h("418bbc24"+imm(192)+" be06000000");sc(73);h("4883f8f5");z("lease.busy");h("4885c0");nz("lease.error")\n'
        s=once(s,anchor,anchor+'    cmp(216,1);z("marker.absent")\n'+absent(3))
        s=once(s,'    L("ack");a.b.extend(b"owner-quiescent\\0")','    L("ack");a.b.extend(b"owner-quiescent\\0")\n    L("intent.ack");a.b.extend(b"owner-verified-quiescent\\0")')
        s=once(s,'(("capture",".pz-supervised.capture"),("stage",".pz-receipt.stage"))','(("capture",".pz-supervised.capture"),("stage",".pz-receipt.stage"),("intent",".pz-guardian.intent"))')
        old,new="dbes-leased-receipt-quarantine","dbes-marked-receipt-quarantine"
    anchor='    L("exit");sc(60);h("0f0b")'
    s=once(s,anchor,'''    L("marker.block");h("bf36000000");go("exit")
    L("marker.uncertain");h("bf37000000");go("exit")
'''+anchor+'\n    L("marker.name");a.b.extend(b".pz-guardian.intent\\0")')
    return s.replace(old,new)
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    for n,s in (("guardian_layout.py",guardian()),("quarantine_layout.py",recovery()),("confirm_layout.py",recovery(True))):(out/n).write_text(s)
