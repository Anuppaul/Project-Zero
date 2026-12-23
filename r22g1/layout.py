"""Patch only the private embedded R22-G send-cap immediate, not its public ABI."""
import pathlib,struct,sys,hashlib
R=pathlib.Path(__file__).resolve().parent
G=R.parent/'r22g'
sys.path.insert(0,str(G))
import layout as prior
def candidate(cap):
    raw,labels=prior.raw_engine()
    assert raw==(G/'engine.bin').read_bytes()
    original=prior.fixture()
    assert original==(G/'client').read_bytes()
    pattern=bytes.fromhex('4c8b7338 4901c6 4829c2 b800100000 4839c2 480f47d0')
    assert raw.count(pattern)==1
    offset=raw.index(pattern)+11
    assert raw[offset:offset+4]==struct.pack('<I',4096)
    patched=raw[:offset]+struct.pack('<I',cap)+raw[offset+4:]
    assert original.count(raw)==1
    return original.replace(raw,patched),patched
if __name__=='__main__':
    out=pathlib.Path(sys.argv[1]) if len(sys.argv)>1 else R
    out.mkdir(parents=True,exist_ok=True)
    for cap in (16384,65536):
        elf,raw=candidate(cap)
        name=f'client-{cap//1024}k'
        p=out/name;p.write_bytes(elf);p.chmod(0o755)
        (out/(name+'.hex')).write_text(elf.hex(' ')+'\n')
        print(name,len(elf),hashlib.sha256(elf).hexdigest(), 'private engine',len(raw))
