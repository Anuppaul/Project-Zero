"""External catalog layout; native code generated from literal bytes only."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'r30q'))
from build import records,pinned,sha,append
PIN='37dd0ffe3bea840bc709657a2bdd56fbaa94832be2bdba0dce4d3bcdb5c8d78f'
def build(base,raw,dest):
    base=pinned(base,PIN)
    catalog=append(base,294,raw.read_bytes())
    rows=records(catalog)
    assert len(rows)==175 and list(rows.values())[:-1]==list(records(base).values())
    dest.write_bytes(catalog)
    print('Catalog',len(catalog),sha(catalog).hex())
if __name__=='__main__':build(*map(Path,sys.argv[1:]))
