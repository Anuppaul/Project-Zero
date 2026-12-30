"""Actual x86-64 trust lifecycle tests with real native RSA verifier.
Python prepares/checks test bytes only; native adapter supplies RAM-backed
sectors and deterministic I/O failure injection.
"""
import ctypes,hashlib,json,mmap,statistics,struct,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes,TEXT
import authority as x
import crypto

def fixtures():
    obj=json.loads((HERE/'public_fixtures.json').read_text())
    return (bytes.fromhex(obj['root_modulus']),
            [bytes.fromhex(r) for r in obj['trust_records']],
            b''.join(hashlib.sha256(bytes.fromhex(m)).digest() for m in obj['release_moduli']))

def harness(root,records,fps):
    a=Bytes();h,L,j=a.h,a.l,a.r
    for name in ('init','version','transition'):
        L('adapter_'+name)
        h('4157 4883ec20 4989ff 4889f1')
        j('e8','auth_'+name)
        h('4883c420 415f c3')
    x.emit(a,root,records,fps)
    crypto.emit(a)
    for kind,counter in [('read',0xb0),('write',0xb8),('flush',0xc0)]:
        L('rel_'+kind)
        h('49ff87'+struct.pack('<I',counter).hex()+' 49ff87c8000000')
        h('498b87c8000000 493b87d0000000');j('0f84','adapter_error')
        if kind!='flush':
            h('4881e9'+struct.pack('<I',x.AUTH_LBAS[0]).hex()+' 4883f901')
            j('0f87','adapter_error')
            h('4881fa00020000');j('0f85','adapter_error')
            h('56 57')
            if kind=='read':h('498bb780000000 48c1e109 4801ce 4c89c7')
            else:h('498bbf80000000 48c1e109 4801cf 4c89c6')
            h('4889d1 fc f3a4 5f 5e')
        h('31c0 c3')
    L('adapter_error');h('48c7c0fbffffff c3')
    raw=a.finish()
    code=mmap.mmap(-1,len(raw),flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(raw);ptr=ctypes.addressof(ctypes.c_char.from_buffer(code))
    libc=ctypes.CDLL(None,use_errno=True)
    libc.mprotect.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
    assert libc.mprotect(ptr,len(raw),mmap.PROT_READ|mmap.PROT_EXEC)==0
    funcs={}
    for name in ('init','version','transition'):
        args=(ctypes.c_void_p,ctypes.c_uint64)+((ctypes.c_uint64,) if name=='transition' else ())
        funcs[name]=ctypes.CFUNCTYPE(ctypes.c_int64,*args)(ptr+a.labels['adapter_'+name]-TEXT)
    return code,funcs

def q(buf,off):return struct.unpack_from('<Q',buf,off)[0]
def setq(buf,off,v):struct.pack_into('<Q',buf,off,v)
def run():
    root,records,fps=fixtures();code,fn=harness(root,records,fps)
    state=mmap.mmap(-1,x.AUTH_STATE_BYTES);disk=mmap.mmap(-1,1024)
    dptr=ctypes.addressof(ctypes.c_char.from_buffer(disk))
    sptr=ctypes.addressof(ctypes.c_char.from_buffer(state))
    z=bytes(512)
    snaps=[z+z,records[0]+z,records[0]+records[1],records[2]+records[1]]
    total=0
    def setup(blob,fail=0):
        state.seek(0);state.write(bytes(x.AUTH_STATE_BYTES))
        disk.seek(0);disk.write(blob)
        setq(state,0x80,dptr);setq(state,0xd0,fail)
    def perms(epoch):
        mask=(0,1,3,2)[epoch]
        assert q(state,x.AUTH_EPOCH)==epoch,(epoch,q(state,x.AUTH_EPOCH))
        assert q(state,x.AUTH_MASK)==mask
        assert q(state,x.AUTH_PREFERRED)==(0,1,2,2)[epoch]
        assert fn['version'](sptr,1)==(0 if mask&1 else -13)
        assert fn['version'](sptr,2)==(0 if mask&2 else -13)
        for bad in (0,3,0xffffffffffffffff):assert fn['version'](sptr,bad)==-13
    def init(before,mode,status,after,epoch,fail=0):
        nonlocal total
        setup(before,fail)
        got=fn['init'](sptr,mode)
        assert got==status,(mode,got,status)
        assert disk[:]==after,(mode,got,'disk mismatch')
        perms(epoch);total+=1
    # All epoch/mode combinations, including install retry.
    for epoch,before in enumerate(snaps):
        for mode in range(7):
            if mode==6:ok=False;status=-22
            elif epoch==0:ok=mode==1;status=0 if ok else -13
            else:
                ok=(mode in (0,2,3) or (mode in (1,4) and epoch==1) or (mode==5 and epoch==2))
                status=0 if ok else -13
            after=snaps[1] if epoch==0 and ok else before
            init(before,mode,status,after,(epoch or 1) if ok else 0)
    # All pairings including wrong slots and missing predecessor.
    for a in [z]+records:
        for b in [z]+records:
            before=a+b
            if before not in snaps:init(before,0,-74,before,0)
    # All header fields, fingerprints, signature and padding.
    for base_idx,sector in ((1,0),(2,1),(3,0)):
        for off in (0,8,16,24,32,40,48,56,64,95,96,127,128,255,383,384,511):
            dirty=bytearray(snaps[base_idx]);dirty[sector*512+off]^=1;dirty=bytes(dirty)
            init(dirty,0,-74,dirty,0);init(dirty,1,-74,dirty,0)
    # Active release gates: rotate only v1; revoke only v2.
    for epoch,mode in ((1,4),(2,5)):
        for active in (0,1,2,3):
            init(snaps[epoch],mode,0,snaps[epoch],epoch)
            good=active==epoch
            got=fn['transition'](sptr,mode,active)
            assert got==(0 if good else -13),(epoch,mode,active,got)
            assert disk[:]==snaps[epoch+1 if good else epoch]
            perms(epoch+1 if good else epoch);total+=1
    init(snaps[1],0,0,snaps[1],1)
    assert fn['transition'](sptr,6,1)==-22 and disk[:]==snaps[1]
    total+=1
    for failure in range(1,6):init(snaps[0],1,-5,snaps[1 if failure>=4 else 0],0,failure)
    for epoch,mode in ((1,4),(2,5)):
        for io in (1,2,3):
            init(snaps[epoch],mode,0,snaps[epoch],epoch)
            setq(state,0xd0,q(state,0xc8)+io)
            assert fn['transition'](sptr,mode,epoch)==-5
            assert disk[:]==snaps[epoch+(io>=2)]
            total+=1
    # Explicit unsupported threat model: replaying an older authentic sector
    # is indistinguishable from the prior valid disk state without an anchor.
    init(snaps[3],0,0,snaps[3],3)
    disk[:512]=records[0]
    assert disk[:]==snaps[2]
    assert fn['init'](sptr,0)==0
    perms(2)
    print('LIMIT demonstrated: same-copy replay of authentic epoch1 after epoch3 restores epoch2 authorization; hardware monotonic anchor not supplied')
    # Actual host CPU timing; not a VM or hardware durability benchmark.
    setup(snaps[3]);times=[]
    for i in range(110):
        start=time.perf_counter_ns()
        assert fn['init'](sptr,0)==0
        elapsed=time.perf_counter_ns()-start
        if i>=10:times.append(elapsed/1e6)
    print(f'BENCH host native epoch3 load, two RSA-2048 verifications, 100 samples after 10 warmups: median {statistics.median(times):.3f} ms; p95 {sorted(times)[94]:.3f} ms; max {max(times):.3f} ms')
    code.close();state.close();disk.close()
    print('PASS actual x86-64 signed trust authority:',total,
          'cases; epoch/mode pairing, malformed records, signer policy, every IO failure')
if __name__=='__main__':run()
