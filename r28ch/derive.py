"""External exact-source derivation of cooperative inode lease variants."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
CONFIG=(
 ("r28cf/layout.py","4ac8b1030c9489ec57eac9e25a67b1099918b340ed028272be7d73a093f4b005","dbes-supervised-publish","dbes-leased-supervised-publish","writer_layout.py",6,360,344,352),
 ("r28cg/quarantine.py","a12756db2f0b5c23a75b81bfcfa396e7318b6d0348766d8464dfa8230bc4e540","dbes-receipt-quarantine","dbes-leased-receipt-quarantine","quarantine_layout.py",3,192,200,208),
 ("r28cg/confirm_layout.py","cd0c05e0be75d2b518b12f73561cfd00309c07f937e0e3cac018602f441d8f78","dbes-receipt-confirm","dbes-leased-receipt-confirm","confirm_layout.py",3,172,240,248))
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
def derive(cfg):
    path,pin,oldname,newname,name,dirfd,lock,dev,ino=cfg
    b=(ROOT/path).read_bytes();assert hashlib.sha256(b).hexdigest()==pin
    s=b.decode()
    if dirfd==6:
        anchor='    h("bf07000000 beffffffff 31d2");sc(436);zero("setup")'
    elif "quarantine" in path:
        anchor='    h("bf04000000 beffffffff 31d2");sc(436);zero("io")'
        orig='    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")'
        s=once(s,orig,f'    loadq(ST);storeq({dev});loadq(ST+8);storeq({ino})\n'+orig)
    else:
        anchor='    h("bf04000000 beffffffff 31d2");sc(436);h("4885c0");nz("io")'
        orig='    h("bf03000000 be03000000 31d2");sc(72);h("4885c0");neg("usage");h("a900002000");nz("usage")'
        s=once(s,orig,f'    loadq(ST);h("49898424"+imm({dev}));loadq(ST+8);h("49898424"+imm({ino}))\n'+orig)
        s=once(s,'    call("identity")\n'+anchor,anchor) # move name check under lease
    block=f'''
    # Independently OPEN "." through admitted directory FD: never flock the
    # caller-supplied open-file-description (could be shared across processes).
    h("bf"+imm({dirfd}));j("488d35","lease.dot");h("ba00000b00 4531d2");sc(257);h("4885c0");neg("lease.error");store({lock})
    h("418bbc24"+imm({lock}));addr("rsi",ST);sc(5);h("4885c0");nz("lease.error")
    loadq({dev});h("493b8424"+imm(ST));nz("lease.error")
    loadq({ino});h("493b8424"+imm(ST+8));nz("lease.error")
    cmp(ST+24,0o40700);nz("lease.error");load(UID);h("413b8424"+imm(ST+28));nz("lease.error")
    h("418bbc24"+imm({lock})+" be06000000");sc(73);h("4883f8f5");z("lease.busy");h("4885c0");nz("lease.error")
    # Keep independently opened CLOEXEC fd in this process until terminal exit.
'''
    if "confirm" in path:block+='    call("identity")\n'
    s=once(s,anchor,anchor+block)
    # Early terminal exits do not explicitly unlock; closing last OFD ref releases lock.
    exitmark='    L("exit");sc(60);h("0f0b")'
    s=once(s,exitmark,'''    L("lease.busy");h("bf28000000");go("exit")
    L("lease.error");h("bf29000000");go("exit")
'''+exitmark+'\n    L("lease.dot");a.b.extend(b".\\0")')
    # In CF output name appears once in argv? exact spelling dbes-supervised-publish only output.
    assert s.count(oldname)==2
    return s.replace(oldname,newname)
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    for cfg in CONFIG:(out/cfg[4]).write_text(derive(cfg))
