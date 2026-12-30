"""External catalog layout, preserving every preceding record."""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
from build import records,pinned,sha,append
PIN='9fcacc931e64f8172b38c5ba1359692402cf3a3d2bddf17d6478986257a8413f'
def build(base,raws,dest):
    base=pinned(base,PIN);catalog=base
    for i,raw in zip((295,296,297,298,299,300),raws):
        catalog=append(catalog,i,raw.read_bytes())
        if i==299:
            catalog=bytearray(catalog);struct.pack_into("<I",catalog,24+56*(180-1)+16,1);catalog=bytes(catalog)
    rows=records(catalog)
    assert len(rows)==181 and list(rows.values())[:-6]==list(records(base).values())
    dest.write_bytes(catalog)
    print('Catalog',len(catalog),sha(catalog).hex())
if __name__=='__main__':
    build(Path(sys.argv[1]),list(map(Path,sys.argv[2:8])),Path(sys.argv[8]))
