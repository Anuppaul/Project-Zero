"""External exact-source derivation: pinned CC receipt checks + owner final resync."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def derive():
    b=(ROOT/"r28cc/layout.py").read_bytes()
    assert hashlib.sha256(b).hexdigest()=="a9da0ceae82e71116b8a71331dacb7154782f36403f3dd15d1dcf2c3d4e42cd2"
    s=b.decode()
    replacements=[
      ('    h("49833f03");nz("usage")','    h("49833f04");nz("usage")\n    h("498b7720");j("488d3d","ack");h("b910000000 f3a6");nz("usage")\n    put(168,0)'),
      ('    go("usage")\n    # Regular FD0 only','    h("498b7718");j("488d3d","unknown");h("b90d000000 f3a6");nz("usage")\n    put(168,1);go("read")\n    # Regular FD0 only'),
      ('    L("read");h("31ff");addr("rsi",ST);sc(5);h("4885c0");nz("io")', (ROOT/"r28cg/confirm_admit.pyfrag").read_text()+'    h("31ff");addr("rsi",ST);sc(5);h("4885c0");nz("io")'),
      ('    # Deadline comparison unsigned (u64 elapsed); no overflow in constant multiplication.','''    # Unknown observed exit: derive comparison value only for structural consistency.
    # Return code 8 later explicitly refuses to claim observed-exit binding.
    cmp(UNBOUND,0);z("bound.exit")
    cmp(O,0);z("derived.zero");cmp(O,2);z("derived.dead");cmp(O,1);z("derived.fail");cmp(O,3);nz("bad")
    L("derived.fail");put(EXIT,10);go("bound.exit")
    L("derived.zero");put(EXIT,0);go("bound.exit")
    L("derived.dead");put(EXIT,11)
    L("bound.exit")
    # Deadline comparison unsigned (u64 elapsed); no overflow in constant multiplication.'''),
      ('    L("ok");h("31ff");go("exit")\n',(ROOT/"r28cg/confirm_finish.pyfrag").read_text()),
      ('    L("magic");a.b.extend(b"PZRSUP01")','    L("magic");a.b.extend(b"PZRSUP01")\n    L("ack");a.b.extend(b"owner-quiescent\\0")\n    L("unknown");a.b.extend(b"unknown-exit\\0")\n    L("final");a.b.extend(b"receipt.pzrsup\\0")')]
    for old,new in replacements:
        assert s.count(old)==1,old;s=s.replace(old,new)
    assert s.count("dbes-receipt-verify")==2
    return s.replace("dbes-receipt-verify","dbes-receipt-confirm")
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    (out/"confirm_layout.py").write_text(derive())
