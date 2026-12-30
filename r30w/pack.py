"""External catalog layout, preserving every preceding record."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
from build import records,pinned,sha,append
PIN='9b65b672373b3ee3477a7eb70b4304ec5ce3a92365ea546200024eed9a6a4744'
def build(base,raws,dest):
    base=pinned(base,PIN);catalog=base
    for i,raw in zip((301,302,303),raws):
        catalog=append(catalog,i,raw.read_bytes())
    rows=records(catalog)
    assert len(rows)==184 and list(rows.values())[:-3]==list(records(base).values())
    dest.write_bytes(catalog)
    print('Catalog',len(catalog),sha(catalog).hex())
if __name__=='__main__':
    build(Path(sys.argv[1]),list(map(Path,sys.argv[2:5])),Path(sys.argv[5]))
