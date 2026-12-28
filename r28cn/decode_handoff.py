"""External evidence decoder only; does not authenticate a report or grant authority."""
import json,struct,sys
from pathlib import Path
from layout import PINS,RUNTIME
def decode(b):
    if len(b)!=384 or b[:8]!=b"PZCNHAND":raise ValueError("invalid report length/magic")
    v,n,state,cc,rc,flags,*ids,uid,res=struct.unpack_from("<IIIIIIQQQQQQQQII",b,8)
    if (v,n,cc,rc,flags,res)!=(1,384,3,4,0,0) or state not in (1,2):raise ValueError("invalid report header/scope")
    members=[]
    for i,(p,size,digest) in enumerate((*PINS,*RUNTIME)):
        z=b[104+i*40:144+i*40]
        if int.from_bytes(z[:8],"little")!=size or z[8:].hex()!=digest:raise ValueError("incompatible pin "+p)
        members.append(dict(name=Path(p).name,bytes=size,sha256=digest))
    return dict(schema="PZCNHAND-1",state="disabled" if state==1 else "active",uid=uid,control_parent=list(ids[:2]),control_tree=list(ids[2:4]),runtime_parent=list(ids[4:6]),runtime_tree=list(ids[6:8]),control=members[:3],runtime=members[3:],scope="metadata-and-pinned-compatibility-only",authenticity="NOT_ESTABLISHED",production="NOT_ACCEPTED")
if __name__=="__main__":
    if len(sys.argv)!=2:raise SystemExit("usage: decode_handoff.py REPORT")
    print(json.dumps(decode(Path(sys.argv[1]).read_bytes()),indent=2,sort_keys=True))
