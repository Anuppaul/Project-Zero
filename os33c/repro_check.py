"""Rebuild twice, compare exact PE bytes, verify package fixture separation."""
from pathlib import Path
import json,hashlib,struct
from layout import MODES,image,body
def main():
    data=json.loads(Path(__file__).with_name('public_fixtures.json').read_text())
    mod=bytes.fromhex(data['modulus'])
    for mode in MODES:
        a,x=image(mod,mode);b,y=image(mod,mode);assert a==b and x==y
        for i,ver,rights,n,sig in data['packages'].values():
            payload=body(i,ver,rights,n)+bytes.fromhex(sig)+bytes(224)
            assert payload not in a
        p=struct.unpack_from('<I',a,60)[0]+24
        assert struct.unpack_from('<H',a,p)[0]==0x20b
        print(mode,len(a),hashlib.sha256(a).hexdigest(),'byte-identical repeat; signed runtime package absent')
if __name__=='__main__':main()
