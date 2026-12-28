"""External exact-source derivation of inline verifier plus atomic publication."""
import hashlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def derive():
    b=(ROOT/"r28cc/layout.py").read_bytes()
    assert hashlib.sha256(b).hexdigest()=="a9da0ceae82e71116b8a71331dacb7154782f36403f3dd15d1dcf2c3d4e42cd2"
    s=b.decode()
    block=(ROOT/"r28ce/publish_block.pyfrag").read_text()
    old='    L("ok");h("31ff");go("exit")\n'
    assert s.count(old)==1
    s=s.replace(old,block)
    old='    L("magic");a.b.extend(b"PZRSUP01")'
    assert s.count(old)==1
    s=s.replace(old,old+'\n    L("stage.name");a.b.extend(b".pz-receipt.stage\\0")\n    L("final.name");a.b.extend(b"receipt.pzrsup\\0")')
    assert s.count("dbes-receipt-verify")==2
    s=s.replace("dbes-receipt-verify","dbes-receipt-publish")
    return s
if __name__=="__main__":
    out=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent
    (out/"layout.py").write_text(derive())
