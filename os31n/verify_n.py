"""Independent R31-N signed release QEMU and full-image oracle.

No production emitter imported to derive expected disk writes. Python is
external tooling only. Operation media boot actual OVMF/TCG guests.
"""
from pathlib import Path
import contextlib,gzip,hashlib,json,struct,sys,time
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding,rsa
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'os31l'))
import vm_release as vm
import release_oracle as rel

NAMES=('deployment','install','update','rollback','rotate','revoke')
TRUST=(100003,100004)
PAYLOADS=(vm.K,vm.L)
POLICY={1:(1,1),2:(3,2),3:(2,2)}
SUCCESS=b'PZREL:SUCCESS\r\n'
FAIL=b'PZREL:FAIL\r\n'
TARGET=b'PZREL:TARGET\r\n'

def image(name):
    raw=gzip.decompress((HERE/(name+'.img.gz')).read_bytes())
    assert len(raw)==rel.DISK_BYTES
    return raw

def sector_replace(disk,lba,raw):
    assert len(raw)==512
    off=lba*512
    return disk[:off]+raw+disk[off+512:]

def flip(disk,off):
    return disk[:off]+bytes([disk[off]^1])+disk[off+1:]

def public_modulus(raw):
    assert len(raw)==256
    n=int.from_bytes(raw,'little')
    assert n.bit_length()==2048 and n&1
    return rsa.RSAPublicNumbers(65537,n).public_key()

class PublicOracle:
    def __init__(self):
        pub=json.loads((HERE/'public_fixtures.json').read_text())
        self.root_key=public_modulus(bytes.fromhex(pub['root_modulus']))
        moduli=tuple(bytes.fromhex(v) for v in pub['release_moduli'])
        self.fingerprints=b''.join(hashlib.sha256(v).digest() for v in moduli)
        self.records=tuple(bytes.fromhex(v) for v in pub['trust_records'])
        self.release_keys=tuple(public_modulus(v) for v in moduli)
        self.release_signatures=tuple(bytes.fromhex(v) for v in pub['release_signatures'])
        assert tuple(self.policy_sector(r,i&1) for i,r in enumerate(self.records))==(1,2,3)
        assert pub['release_sha256']==[hashlib.sha256(p).hexdigest() for p in PAYLOADS]
        for i,(key,sig,payload) in enumerate(zip(self.release_keys,self.release_signatures,PAYLOADS)):
            key.verify(sig[::-1],payload,padding.PKCS1v15(),hashes.SHA256())
            for bad_key,bad_sig,bad_msg in ((self.release_keys[1-i],sig,payload),
                (key,flip(sig,0),payload),(key,sig,flip(payload,777))):
                try:bad_key.verify(bad_sig[::-1],bad_msg,padding.PKCS1v15(),hashes.SHA256())
                except InvalidSignature:pass
                else:raise AssertionError('reference accepted invalid release signature')
        print('PASS independently verified three root policy signatures, two exact release signatures; wrong signer, signature and message rejected',flush=True)

    def policy_sector(self,raw,index):
        assert len(raw)==512 and index in (0,1)
        if not any(raw):return 0
        try:
            magic,epoch,mask,preferred,ka,kb,r0,r1=struct.unpack('<8s7Q',raw[:64])
            assert magic==b'PZNKEY01' and epoch in POLICY and (mask,preferred)==POLICY[epoch]
            assert (ka,kb,r0,r1)==(1,2,0,0) and index==(epoch-1)&1
            assert raw[64:128]==self.fingerprints and not any(raw[384:])
            self.root_key.verify(raw[128:384][::-1],raw[:128],padding.PKCS1v15(),hashes.SHA256())
        except (AssertionError,InvalidSignature,ValueError) as e:
            raise ValueError('invalid trust record') from e
        return epoch

    def state(self,disk):
        pair=tuple(self.policy_sector(rel.sector(disk,lba),i) for i,lba in enumerate(TRUST))
        if pair not in ((0,0),(1,0),(1,2),(3,2)):
            raise ValueError(f'invalid trust history {pair}')
        return max(pair)

    def transition(self,before,after,mode,e0,e1):
        assert self.state(before)==e0 and self.state(after)==e1
        if mode in (1,2,3):expected=bytes(rel.expected_after(before,PAYLOADS,mode))
        else:
            assert mode in (4,5)
            expected=before
        if e0!=e1:
            assert e1==e0+1
            expected=sector_replace(expected,TRUST[(e1-1)&1],self.records[e1-1])
        rel.assert_equal_image(expected,after,'combined trust and release transition')
        print(f'  independent RSA + full-disk oracle: epoch {e0}->{e1}, release={rel.inspect(after,PAYLOADS).selected}',flush=True)

def operation(target,mode,success,version,medium=None,**kw):
    assert success==(version in (1,2))
    if medium is None:medium=image(NAMES[mode])
    marker=f'PZREL:VERSION:{version}\r\n'.encode() if success else FAIL
    t=time.perf_counter()
    with contextlib.closing(vm.Guest(target,command=medium,**kw)) as g:
        serial=g.until(marker,FAIL,timeout=90)
        assert f'PZREL:BEGIN:{mode}\r\n'.encode() in serial,serial
        assert (SUCCESS in serial)==success and (FAIL in serial)!=success,serial
        if success:assert TARGET in serial and marker in serial
        after=g.shutdown()
        if 'second_target' in kw:
            rel.assert_equal_image(kw['second_target'],(g.base/'other.img').read_bytes(),'secondary disk unchanged')
    if not success:rel.assert_equal_image(target,after,'R31-N refusal must not write')
    print(f'PASS actual QEMU {NAMES[mode]} {"accepted" if success else "refused"}, version={version}, SHA256={rel.digest(after)}, {time.perf_counter()-t:.3f}s',flush=True)
    return after

def boot(target,version,full=True):
    if version is not None:
        vm.boot(target,version,full=full)
        return
    with contextlib.closing(vm.Guest(target)) as g:
        serial=g.until(FAIL,b'PZREL:VERSION:1\r\n',b'PZREL:VERSION:2\r\n',timeout=90)
        assert b'PZREL:BEGIN:0\r\n' in serial and FAIL in serial
        assert SUCCESS not in serial and b'PZREL:VERSION:' not in serial
        assert not g.log.read_bytes(),'execution witness exists for refused image'
        after=g.shutdown()
    rel.assert_equal_image(target,after,'failed boot target unchanged')
    print('PASS actual QEMU boot fail closed, no resident executed and target unchanged',flush=True)

def transition(o,target,mode,version,e0,e1,**kw):
    after=operation(target,mode,True,version,**kw)
    o.transition(target,after,mode,e0,e1)
    return after

def refuse(target,mode,label,**kw):
    operation(target,mode,False,None,**kw)
    print('  verified refusal: '+label,flush=True)

def invalid_trust(o,target,name):
    try:o.state(target)
    except ValueError:pass
    else:raise AssertionError('oracle accepted invalid trust: '+name)
    boot(target,None)
    refuse(target,3,name)

def audit_all_media():
    manifest=json.loads((HERE/'build_manifest.json').read_text())
    for name,expected in manifest.items():
        path=HERE/(name+'.img.gz')
        compressed=path.read_bytes()
        raw=gzip.decompress(compressed)
        assert rel.digest(compressed)==expected['gzip_sha256']
        assert rel.digest(raw)==expected['disk_sha256']
        # Locate BOOTX64.EFI along independently parsed FAT32 allocation
        # chain, then ask existing independent ESP/PE oracles to check all
        # geometry, exact file size, allocation and permissions.
        first,last=rel.audit_gpt(raw,name=='deployment')
        bpb=rel.sector(raw,first)
        reserved=struct.unpack_from('<H',bpb,14)[0]
        fats=bpb[16];fat_size=struct.unpack_from('<I',bpb,36)[0]
        data=first+reserved+fats*fat_size
        fat=raw[(first+reserved)*512:(first+reserved+fat_size)*512]
        seen=set()
        def chain(c):
            chunks=[]
            while True:
                assert 2<=c<=last-data+2 and c not in seen
                seen.add(c);chunks.append(rel.sector(raw,data+c-2))
                c=struct.unpack_from('<I',fat,c*4)[0]&0xfffffff
                if c>=0xffffff8:return b''.join(chunks)
        def entry(c,wanted):
            buf=chain(c)
            rows=[buf[i:i+32] for i in range(0,len(buf),32)]
            [r]=[r for r in rows if r[:11]==wanted]
            return struct.unpack_from('<H',r,26)[0]|struct.unpack_from('<H',r,20)[0]<<16,struct.unpack_from('<I',r,28)[0]
        efi,_=entry(2,b'EFI        ')
        bootdir,_=entry(efi,b'BOOT       ')
        file,n=entry(bootdir,b'BOOTX64 EFI')
        binary=chain(file)[:n]
        assert rel.digest(binary)==expected['efi_sha256'] and n==expected['efi_bytes']
        rel.audit_esp(raw,binary,name=='deployment')
        rel.audit_manager_pe(binary,PAYLOADS)
        print('PASS independent exact compressed/raw/EFI digest, GPT/FAT32, native PE section permissions:',name,flush=True)

def run(o,negative_media=True):
    audit_all_media()
    z=image('deployment')
    assert o.state(z)==0 and rel.inspect(z,PAYLOADS).virgin
    boot(z,None)
    refuse(z,2,'update before install')
    refuse(z,4,'rotate before install')
    refuse(flip(z,rel.META[0]*512+100),1,'dirty metadata with virgin trust')
    refuse(z,1,'duplicate identity targets',second_target=z)
    refuse(z,1,'read-only target',read_only=True)
    a=transition(o,z,1,1,0,1)
    boot(a,1)
    refuse(a,1,'repeated install')
    refuse(a,2,'B not authorized before rotation')
    refuse(a,5,'revoke before rotation')
    b=transition(o,a,4,1,1,2)
    boot(b,1,full=False)
    refuse(b,4,'replayed rotation')
    refuse(b,5,'revocation while A is active')
    c=transition(o,b,2,2,2,2)
    boot(c,2)
    d=transition(o,c,3,1,2,2)
    boot(d,1)
    e=transition(o,d,2,2,2,2)
    boot(e,2,full=False)
    f=transition(o,e,5,2,2,3)
    boot(f,2)
    refuse(f,3,'revoked A rollback')
    refuse(f,4,'old rotation replay after revocation')
    refuse(f,5,'repeated revocation')
    invalid_trust(o,flip(f,TRUST[0]*512+128),'latest root signature byte tamper')
    invalid_trust(o,flip(f,TRUST[1]*512+384),'older trust padding tamper')
    invalid_trust(o,sector_replace(f,TRUST[0],bytes(512)),'missing epoch 3 copy')
    invalid_trust(o,sector_replace(f,TRUST[0],rel.sector(f,TRUST[1])),'signed epoch 2 replay at wrong copy')
    # Forge older metadata with only revoked A selected. Trust may not fall
    # back to permit that release even if every old record checksum is valid.
    stale=sector_replace(f,rel.META[0],rel.encode(rel.Record(3,1,2,0)))
    stale=sector_replace(stale,rel.META[1],bytes(512))
    boot(stale,None)
    refuse(stale,3,'revoked A-only metadata replay')
    bad=flip(f,rel.SLOTS[1]*512+775)
    boot(bad,None)
    refuse(bad,3,'corrupted active B and revoked A alternative')
    boot(flip(f,rel.SLOTS[1]*512+rel.SLOT_BYTES-1),None)
    if negative_media:
        for mode,disk,name in ((1,z,'bad-install'),(2,b,'bad-update'),(4,a,'bad-rotate')):
            refuse(disk,mode,name,medium=image(name))
    print('PASS R31-N bounded signed lifecycle and fail-closed trust/release cases',flush=True)
    # Explicit negative result outside the bounded threat model: a valid
    # older signed trust record on writable media is itself replayable
    # without an independent monotonic anchor. Demonstrate, do not count
    # this as anti-replay acceptance.
    replayed=sector_replace(f,TRUST[0],o.records[0])
    assert o.state(replayed)==2
    compromised=transition(o,replayed,3,1,2,2)
    boot(compromised,1,full=False)
    print('OPEN BLOCKER demonstrated on disposable VM: older signed trust-sector replay reauthorizes A; independent monotonic anchor required',flush=True)
    return z,a,b,c,d,e,f

if __name__=='__main__':
    run(PublicOracle())
