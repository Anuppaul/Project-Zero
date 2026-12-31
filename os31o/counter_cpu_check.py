"""External CPU verification. RAM disks and fault injection are lab-only.
Reuse R31-N public fixtures and host ABI adapter with R31-O-C machine code.
"""
from tpm_probe import ROOT
import ctypes,hashlib,json,mmap,statistics,struct,sys,time
from pathlib import Path
HERE=ROOT/'os31n'
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes,TEXT
import authority_o as x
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
    # External device fixtures. Count every disk or counter operation.
    # 0xd8 counter, 0xe0 dropped increment reply, 0xe8 increment count.
    for op in ('read','increment'):
        L('counter_'+op)
        h('49ff87c8000000 498b87c8000000 493b87d0000000');j('0f84','adapter_error')
        if op=='increment':
            h('49ff87d8000000 49ff87e8000000 4983bfe000000000');j('0f85','adapter_error')
        h('498b97d8000000 31c0 c3')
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
    def open_at(blob,counter,mode=0,fail=0):
        setup(blob,fail)
        setq(state,0xd8,counter)
        return fn['init'](sptr,mode)

    # Native signature validation and counter selection are exercised together.
    allowed={1:{1},2:{1,2},3:{2,3}}
    for index,blob in enumerate(snaps):
        for counter in (0,1,2,3,4,2**64-1):
            rc=open_at(blob,counter)
            ok=counter in allowed.get(index,set())
            assert (rc==0)==ok and disk[:]==blob
            perms(counter if ok else 0)
            total+=1
    for counter in (0,1,2,3,4,2**64-1):
        assert (open_at(snaps[0],counter,1)==0)==(counter==1)
        assert disk[:]==snaps[int(counter==1)]
        perms(int(counter==1));total+=1
    for blob in snaps[1:]:
        for off in (0,64,128,383,511,512,640,1023):
            dirty=bytearray(blob);dirty[off]^=1
            assert open_at(dirty,1)!=0 and disk[:]==dirty
            perms(0);total+=1
    print('PASS native signed selection, invalid/missing counter, enroll baseline and malformed sectors',total)
    for epoch,mode in [(1,4),(2,5)]:
        before=snaps[epoch];after=snaps[epoch+1]
        # Initial reads (3) then read counter, write, flush, readback,
        # read counter, increment, confirm. Fail every boundary independently.
        for fail in range(1,11):
            rc=open_at(before,epoch,mode,fail)
            if fail>3:
                assert rc==0
                rc=fn['transition'](sptr,mode,epoch)
            assert rc==-5,(epoch,fail,rc)
            perms(0)
            assert q(state,0xe8)==int(fail==10)
            expected=epoch+int(fail==10)
            assert q(state,0xd8)==expected
            assert disk[:]==(after if fail>=6 else before)
            assert open_at(disk[:],expected)==0
            perms(expected);total+=1
        for drop in (0,1):
            assert open_at(before,epoch,mode)==0
            setq(state,0xe0,drop)
            assert fn['transition'](sptr,mode,epoch)==(-5 if drop else 0)
            assert disk[:]==after and q(state,0xe8)==1 and q(state,0xd8)==epoch+1
            perms(0 if drop else epoch+1)
            assert open_at(after,epoch+1,mode)!=0
            perms(0)
            assert open_at(after,epoch+1)==0
            perms(epoch+1);total+=1
        for active in (0,3,3-epoch):
            assert open_at(before,epoch,mode)==0
            assert fn['transition'](sptr,mode,active)==-13 and disk[:]==before
            perms(0);total+=1
        assert open_at(before,epoch,mode)==0
        setq(state,0xd8,epoch+1)
        assert fn['transition'](sptr,mode,epoch)!=0 and disk[:]==before and q(state,0xe8)==0
        perms(0);total+=1
        print('PASS epoch',epoch,'->',epoch+1,'10 I/O failures, lost reply, successful commit, invalid releases and counter drift')
    print('PASS',total,'native CPU scenarios with RAM-backed lab I/O and actual RSA checks')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    run()
