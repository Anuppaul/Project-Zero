#!/usr/bin/env python3
"""Independent external binary catalogue selection verification; native linker and inspector only."""
import hashlib, pathlib, struct, subprocess, sys, time, json
if len(sys.argv) not in (2,3) or not __debug__:
    raise SystemExit('Usage: python3 -B catalog_replay.py KIT_ROOT [TRUSTED_R_CATALOG_SHA256] (assertions required)')
count_expected=169 if len(sys.argv)==2 else 170
cat_pin='471e1115500bac5c47ee34be2c2c901d7f7552cd131f078519a809cf6e610358' if len(sys.argv)==2 else sys.argv[2]
if len(cat_pin)!=64 or any(ch not in '0123456789abcdef' for ch in cat_pin):
    raise ValueError('Catalog pin must be a trusted lowercase SHA-256 supplied independently')
K=pathlib.Path(sys.argv[1]).resolve(strict=True)
PINS={
    'catalogs/expanded.pzc':cat_pin,
    'bin/pz-core':'665f9e559db192c1518dd8aa666fa0ef0fae43b5f2cdb1c613bf9fe957462e1e',
    'bin/pz-sdk-expanded':'68b69a5dfb56963145efc4cae5f31c89f3f07eb4747402cbc3afd34d2b83fec1',
}
for file,digest in PINS.items():
    if hashlib.sha256((K/file).read_bytes()).hexdigest()!=digest:
        raise ValueError('pinned artifact mismatch: '+file)
raw=(K/'catalogs/expanded.pzc').read_bytes()
sha=hashlib.sha256
magic,version,count,payload,reserved=struct.unpack_from('<8s4I',raw)
assert (magic,version,count,reserved)==(b'PZCAT01\0',1,count_expected,0)
off=24+56*count
assert payload==len(raw)-off
seen=set(); data=[]
for j in range(count):
    ident,version,size,alignment,mode,res,digest=struct.unpack_from('<6I32s',raw,24+56*j)
    body=raw[off:off+size];off+=size
    assert ident not in seen and version==1 and size and alignment and alignment&(alignment-1)==0 and mode in (0,1) and not res and sha(body).digest()==digest
    seen.add(ident);data.append((ident,version,body,alignment,mode,digest))
assert off==len(raw)
assert sum(t[4] for t in data)==14
assert data[-1][0]==(288 if count_expected==169 else 289)
# Both revisions preserve the 168-record R30-N prefix; R additionally preserves Q.
def prefix(n):
    desc=b''.join(struct.pack('<6I32s',k,v,len(b),a,m,0,d) for k,v,b,a,m,d in data[:n])
    payload=b''.join(r[2] for r in data[:n])
    return b'PZCAT01\0'+struct.pack('<4I',1,n,len(payload),0)+desc+payload
assert sha(prefix(168)).hexdigest()=='533a583a96b2ddd9c1ad4db712ab8097c08befaa50ce3d0955ed6332b384b02d'
assert sha(prefix(169)).hexdigest()=='471e1115500bac5c47ee34be2c2c901d7f7552cd131f078519a809cf6e610358'
stub=bytes.fromhex('b83c00000031ff0f05') # exit(0) literal x86-64
results=[]; start=time.monotonic()
for ident,version,body,alignment,mode,digest in data:
    descriptor=lambda ident,v,b,a,k,d: struct.pack('<6I',ident,v,len(b),len(b),a,k)+d
    desc=descriptor(0,0,stub,16,0,sha(stub).digest())+descriptor(ident,version,body,alignment,mode,digest)
    packet=b'PZSDK01\0'+struct.pack('<8I',1,len(raw),2,0,0,0,len(stub),0)+raw+desc+stub
    t=time.monotonic(); p=subprocess.run([K/'bin/pz-sdk-expanded',sha(raw).hexdigest()],input=packet,capture_output=True,timeout=10)
    assert p.returncode==0 and not p.stderr, (ident,p.returncode,p.stderr,p.stdout[:100])
    elf=p.stdout
    assert elf[:7]==bytes.fromhex('7f454c46020101')
    phoff=struct.unpack_from('<Q',elf,32)[0];phsize,phnum=struct.unpack_from('<HH',elf,54)
    loads=[]
    for i in range(phnum):
        typ,flags,fileoff,vaddr,paddr,filesz,memsz,palign=struct.unpack_from('<II6Q',elf,phoff+i*phsize)
        assert typ not in (2,3) and flags&3!=3 # no dynamic/interp/writable-executable segment
        if typ==1:
            seg=elf[fileoff:fileoff+filesz]
            loads.append((flags,vaddr,seg))
    # Search aligned payload, not just hash of an accidentally occurring sub-string.
    expected_perm={0:5,1:4}[mode]
    assert any(flags==expected_perm and any(seg[i:i+len(body)]==body for i in range((-vaddr)%alignment,len(seg)-len(body)+1,alignment)) for flags,vaddr,seg in loads),(ident,'selected body missing or wrong segment')
    q=subprocess.run([K/'bin/pz-core','inspect'], input=elf,capture_output=True,timeout=10)
    assert q.returncode==0 and not q.stderr, (ident,q.returncode,q.stderr)
    # Flip the selected descriptor digest; catalog unchanged.
    bad=bytearray(packet)
    bad[40+len(raw)+56+24]^=1
    refusal=subprocess.run([K/'bin/pz-sdk-expanded',sha(raw).hexdigest()],input=bad,capture_output=True,timeout=10)
    assert refusal.returncode!=0 and not refusal.stdout,(ident,'invalid selection not refused')
    results.append({'id':ident,'mode':'R' if mode else 'RX','bytes':len(body),'elf_bytes':len(elf),'ms':round((time.monotonic()-t)*1000,3)})
print(json.dumps({'components':len(results),'wrong_digest_refusals':len(results),'RX':sum(x['mode']=='RX' for x in results),'R':sum(x['mode']=='R' for x in results),'wall_seconds':round(time.monotonic()-start,3),'catalog_sha256':sha(raw).hexdigest(),'max_elf_bytes':max(x['elf_bytes'] for x in results),'results':results},indent=2))
