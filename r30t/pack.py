"""Native linker and inspector; external catalog placement only."""
from pathlib import Path
import sys,struct,subprocess as sp
H=Path(__file__).resolve().parent
ROOT=H.parent
sys.path.insert(0,str(ROOT/'r30q'))
import test_legacy as legacy
from build import records,pinned,sha,append,CORE,SDK
import clients
PIN='0dce7e4ff57297a77fa3fe83507d087e8cf2e08f1c91ef7350fe386ebd24a5a8'
def build(kit,raw,dest):
    sdk,core=kit/'bin/pz-sdk-expanded',kit/'bin/pz-core'
    pinned(sdk,SDK);pinned(core,CORE)
    base=pinned(kit/'catalogs/expanded.pzc',PIN)
    cat=append(base,293,raw.read_bytes())
    rows=records(cat)
    assert len(rows)==174 and list(rows.values())[:-1]==list(records(base).values())
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'expanded.pzc').write_bytes(cat)
    body,relocs,ids=clients.display()
    assert len(ids)==len(set(ids))
    parts=[(0,0,body,16,0)]+[rows[i] for i in ids]
    req=b'PZSDK01\0'+struct.pack('<8I',1,len(cat),len(parts),len(relocs),0,0,len(body),0)+cat
    req+=b''.join(struct.pack('<6I',i,v,len(b),len(b),al,mode)+sha(b) for i,v,b,al,mode in parts)
    req+=b''.join(struct.pack('<6I',*row) for row in relocs)+body
    p=sp.run([sdk,sha(cat).hex()],input=req,capture_output=True,timeout=15,check=True)
    assert not p.stderr
    legacy.check_elf(p.stdout)
    q=sp.run([core,'inspect'],input=p.stdout,capture_output=True,timeout=5,check=True)
    assert not q.stderr
    exe=dest/'ime-display'
    exe.write_bytes(p.stdout);exe.chmod(0o755)
    print('catalog',len(cat),sha(cat).hex(),'ime-display',len(p.stdout),sha(p.stdout).hex())
if __name__=='__main__': build(*map(Path,sys.argv[1:]))
