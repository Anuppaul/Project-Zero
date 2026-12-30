"""External deterministic byte/container layout for R31-N.
No compiler, assembler, or runtime Python in the guest.
"""
from pathlib import Path
import sys, gzip, hashlib, argparse, json
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
import manager_n, release_n, authority, crypto
from build import Bytes, align
from release_media import make
from release_oracle import audit_esp
from fixture_tool import images, verify

NAMES=('deployment','install','update','rollback','rotate','revoke')
VARIANTS={'bad-install':(1,'release1'),'bad-update':(2,'release2'), 'bad-rotate':(4,'trust2')}
def artifact(mode, mutation=None, debug=False):
    assert mode in range(6)
    fixtures=json.loads((HERE/'public_fixtures.json').read_text())
    img=images()
    root=bytes.fromhex(fixtures['root_modulus'])
    mods=[bytes.fromhex(x) for x in fixtures['release_moduli']]
    sigs=[bytes.fromhex(x) for x in fixtures['release_signatures']]
    trusts=[bytes.fromhex(x) for x in fixtures['trust_records']]
    def flip(x,off):return x[:off]+bytes([x[off]^1])+x[off+1:]
    if mutation=='release1':sigs[0]=flip(sigs[0],0)
    if mutation=='release2':sigs[1]=flip(sigs[1],0)
    if mutation=='trust2':trusts[1]=flip(trusts[1],128)
    a=Bytes()
    manager_n.emit(a,mode,debug_trace=debug)
    release_n.emit(a,tuple(map(len,img)))
    release_n.emit_signatures(a,tuple(map(len,img)),mods,sigs)
    authority.emit(a,root,trusts,b''.join(hashlib.sha256(x).digest() for x in mods))
    crypto.emit(a)
    ro=align(0x1000+len(a.raw),4096)
    a.labels['rel_v1']=ro
    a.labels['rel_v2']=ro+0x200000
    b=manager_n.pack(a,b''.join(x.ljust(0x200000,b'\0') for x in img),state_bytes=0x224000)
    return b,a.labels
def build(out):
    verify()
    out.mkdir(parents=True,exist_ok=True)
    manifest={}
    operations=list(zip(NAMES,range(6),[None]*6))+[(name,mode,mut) for name,(mode,mut) in VARIANTS.items()]
    for name,mode,mut in operations:
        efi,_=artifact(mode,mut)
        disk=make(efi,deployment=mode==0)
        audit_esp(disk,efi,deployment=mode==0)
        (out/(name+'.efi')).write_bytes(efi)
        with (out/(name+'.img.gz')).open('wb') as f:
            with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=9) as g:g.write(disk)
        manifest[name]={'efi_bytes':len(efi),'efi_sha256':hashlib.sha256(efi).hexdigest(),'disk_sha256':hashlib.sha256(disk).hexdigest(),'gzip_sha256':hashlib.sha256((out/(name+'.img.gz')).read_bytes()).hexdigest()}
        print(name,manifest[name],flush=True)
    (out/'build_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path,nargs='?',default=HERE)
    build(p.parse_args().out)
