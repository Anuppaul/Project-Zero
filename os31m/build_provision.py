"""External layout tool for native, claim-authorized fixed-geometry provisioning."""
from pathlib import Path
import sys,gzip,struct,hashlib,argparse
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
sys.path.insert(0,str(HERE))
import manager,provision
from build import Bytes,align
from release_media import make
from release_oracle import audit_esp
N=131072;S=512;CHUNK=512*1024;ID=100000
CLAIM=b'PZPROV01'+struct.pack('<Q',N-1)+bytes(496)
FINAL=b'PZRELID1'+struct.pack('<Q',N-1)+bytes(496)
def canonical():
    raw=gzip.decompress((ROOT/'os31l/deployment.img.gz').read_bytes())
    assert len(raw)==N*S and raw[ID*S:(ID+1)*S]==FINAL
    return raw
def claimed_target():
    raw=bytearray(N*S);raw[ID*S:(ID+1)*S]=CLAIM;return bytes(raw)
def template(a,ro_base):
    raw=bytearray(canonical());raw[ID*S:(ID+1)*S]=CLAIM
    offsets={};entries=[]
    blob=bytearray(512)
    a.labels['prov_table']=ro_base
    for idx in range(128):
        block=bytes(raw[idx*CHUNK:(idx+1)*CHUNK])
        if block not in offsets:
            offsets[block]=len(blob);blob.extend(block)
        entries.append(offsets[block])
        if idx==0:a.labels['prov_seed_mbr']=ro_base+offsets[block]
    for i,off in enumerate(entries):struct.pack_into('<I',blob,4*i,off)
    a.labels['prov_claim']=ro_base+len(blob);blob.extend(CLAIM)
    a.labels['prov_identity']=ro_base+len(blob);blob.extend(FINAL)
    # All immutable offsets are >=16-byte aligned and exact.
    assert all(not x%16 and x>=512 for x in entries)
    return bytes(blob)
def artifact(debug=False):
    a=Bytes();manager.emit(a,debug_trace=debug);provision.emit(a)
    ro=align(0x1000+len(a.raw),4096)
    b=manager.pack(a,template(a,ro))
    assert len(b)<8*1024*1024,len(b)
    return b,a.labels
def gz(out,raw):
    with out.open('wb') as f:
        with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0,compresslevel=9) as g:g.write(raw)
def main(out):
    out.mkdir(parents=True,exist_ok=True)
    efi,_=artifact();raw=make(efi);audit_esp(raw,efi,False)
    (out/'provision.efi').write_bytes(efi)
    gz(out/'provision.img.gz',raw);gz(out/'claimed-target.img.gz',claimed_target())
    print('EFI',len(efi),hashlib.sha256(efi).hexdigest())
    for name,b in [('operation raw',raw),('fresh claim',claimed_target()),('canonical target',canonical())]:
        print(name,len(b),hashlib.sha256(b).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('out',type=Path,nargs='?',default=HERE);main(p.parse_args().out)
