"""Re-run frozen R21-C independent oracle against the static executables."""
import sys,tempfile,subprocess as sp
from pathlib import Path
from layout import ROOT,APPS,build
sys.path.insert(0,str(ROOT.parent/'r21c'))
# This file is executed as __main__; import resolves frozen test.py.
import test as oracle
def variant(tmp,name,needle,replacement):
    src=(ROOT/'lib/txn.z').read_text()
    assert src.count(needle)==1,needle
    p=Path(tmp)/name;p.write_bytes(build('commit',src.replace(needle,replacement)));p.chmod(0o700);return p
def main():
    for app in APPS:assert (ROOT/app).read_bytes()==build(app)
    oracle.ROOT=ROOT;oracle.variant=variant
    oracle.functional();oracle.interruption();oracle.persisted_images()
    print('Static ELF reproducibility: 5/5 PASS')
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);old=ROOT.parent/'r21c'
        a=oracle.rec(1,{1:b'old',2:b'pair'});b=oracle.rec(2,{1:b'new',2:None})
        oracle.run('commit',d,a,exe=old/'commit')
        oracle.run('get',d,oracle.query(1,1),expected=b'old')
        oracle.run('commit',d,b)
        oracle.run('snapshot',d,expected=oracle.image([a,b]),exe=old/'snapshot')
        oracle.run('get',d,oracle.query(1,2),expected=b'pair',exe=old/'get')
        oracle.run('recover',d,exe=old/'recover')
    print('Cross-version storage read/write compatibility PASS')
if __name__=='__main__':main()
