"""Compare repeated image bytes and reconcile test hashes with current layout."""
import hashlib,json,struct
from pathlib import Path
from layout import image,MODES
from fixtures import fixtures
def main():
    folder=Path(__file__).resolve().parent
    mod,ps=fixtures()
    keys=json.loads((folder/'boundary.json').read_text())['keys']
    records={}
    for mode in MODES:
        root=bytes.fromhex(keys[0]) if mode=='discover' else mod
        a,la=image(root,mode);b,lb=image(root,mode)
        assert a==b and la==lb
        assert all(blob not in a for blob in ps.values())
        assert root in a
        digest=hashlib.sha256(a).hexdigest()
        records[mode]=digest
        print(mode,len(a),digest,'identical repeats')
    for log in ('final_vm.log','boundary.log','crash.log'):
        rows=[r.split() for r in (folder/log).read_text().splitlines() if r.startswith('boot ')]
        for _,mode,ram,digest in rows:assert records[mode]==digest
        print(log,len(rows),'boot hashes matched')
if __name__=='__main__':main()
