"""Native CPU release engine regression in a disposable RAM-backed disk.

Independent expected-image model is release_oracle. Literal native test
adapter bridges the host SysV ABI and manager-owned MS-style private ABI.
No compiler/assembler; Python allocates test mappings and verifies results.
The RAM backend checks code paths, not actual firmware durability.
"""
import ctypes,mmap,struct,sys,time,random
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes
import release,release_oracle as o
FULL=64*1024*1024
DSTART=100001*512
STATESZ=0x220000

def harness(payloads):
    a=Bytes();h,L,j=a.h,a.l,a.r
    # RDI context, RSI mode. Preserve host R15.
    L('adapter');h('4157 4989ff 4889f1');j('e8','rel_run')
    h('49898f90000000 49899798000000 4d8987a0000000 415f c3')
    release.emit(a,tuple(map(len,payloads)))
    for kind,counter in [('read',0xb0),('write',0xb8),('flush',0xc0)]:
        L('rel_'+kind)
        # Increment counter; common external injection ordinal (0 disabled).
        h('49ff87'+struct.pack('<I',counter).hex()+' 49ff87c8000000')
        h('498b87c8000000 493b87d0000000');j('0f84','adapter_error')
        if kind!='flush':
            h('56 57')
            # RCX LBA, RDX byte count, R8 memory buffer. Disk is full image.
            if kind=='read':
                h('498bb780000000 48c1e109 4801ce 4c89c7')
            else:h('498bbf80000000 48c1e109 4801cf 4c89c6')
            h('4889d1 fc f3a4 5f 5e')
        h('31c0 c3')
    L('adapter_error');h('48c7c0fbffffff c3')
    used=len(a.raw)
    while len(a.raw)%4096:a.h('90')
    for i,p in enumerate(payloads,1):
        L(f'rel_v{i}');a.raw.extend(o.padded_payload(p))
    raw=a.finish()
    # Writable only while initializing, then code RX, payload RO/NX.
    code=mmap.mmap(-1,len(raw),flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(raw);address=ctypes.addressof(ctypes.c_char.from_buffer(code))
    lib=ctypes.CDLL(None,use_errno=True)
    lib.mprotect.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
    cut=(used+4095)&~4095
    assert lib.mprotect(address,cut,mmap.PROT_READ|mmap.PROT_EXEC)==0
    assert lib.mprotect(address+cut,len(raw)-cut,mmap.PROT_READ)==0
    fn=ctypes.CFUNCTYPE(ctypes.c_int64,ctypes.c_void_p,ctypes.c_uint64)(address)
    return code,fn

def q(buf,off):return struct.unpack_from('<Q',buf,off)[0]
def setq(buf,off,value):struct.pack_into('<Q',buf,off,value)

def run():
    # Test exact pinned source files, not synthetic stand-ins.
    payloads=((HERE.parent/'os31k/BOOTX64.EFI').read_bytes(),(HERE/'RESIDENT-L.EFI').read_bytes())
    code,fn=harness(payloads)
    disk=mmap.mmap(-1,FULL);state=mmap.mmap(-1,STATESZ)
    ptr=ctypes.addressof(ctypes.c_char.from_buffer(disk))
    sptr=ctypes.addressof(ctypes.c_char.from_buffer(state))
    blank=bytearray(FULL);blank[100000*512:100001*512]=o.IDENTITY_SECTOR;blank=bytes(blank)
    installed=o.expected_after(blank,payloads,1)
    updated=o.expected_after(installed,payloads,2)
    rolled=o.expected_after(updated,payloads,3)
    tested=0
    def test(before,mode,injected=0,expected_override=None):
        nonlocal tested
        disk.seek(0);disk.write(before);state.seek(0);state.write(bytes(STATESZ))
        setq(state,0x80,ptr);setq(state,0xd0,injected)
        status=fn(sptr,mode)
        after=disk[:]
        count=(q(state,0xb0),q(state,0xb8),q(state,0xc0))
        selected=o.inspect(before,payloads).selected
        if injected:
            assert status==-5,(status,mode,injected)
            phase=q(state,release.PHASE)
            expected=o.expected_after(before,payloads,mode,phase)
            assert after==expected,(mode,injected,phase)
        else:
            expected=None
            if mode==0:
                expected=before;success=selected is not None
            else:
                try:expected=o.expected_after(before,payloads,mode);success=True
                except o.Refused:expected=before;success=False
            assert (status==0)==success,(mode,status,selected)
            assert after==expected,(mode,status)
            if success:
                witness=o.inspect(after,payloads).selected
                assert witness is not None
                assert q(state,0xa0)==witness.active
                assert q(state,0x90)==sptr+release.PAYLOAD
                assert q(state,0x98)==len(payloads[witness.active-1])
                assert state[release.PAYLOAD:release.PAYLOAD+release.SLOT_BYTES]==o.padded_payload(payloads[witness.active-1])
        tested+=1
        return count
    for image in (blank,installed,updated,rolled):
        for mode in range(5):test(image,mode)
    # Corrupt every record field class, plus first/middle/padding payload bytes.
    for off in (0,8,16,24,32,40,48,56,64,72,511):
        b=bytearray(updated);b[100002*512+off]^=1
        for mode in (0,1,2,3):test(b,mode)
    for off in (0,100000,len(payloads[1]),release.SLOT_BYTES-1):
        b=bytearray(updated);b[104112*512+off]^=1
        for mode in (0,1,2,3):test(b,mode)
    # Dirty virgin and both payloads corrupt: no silent formatting.
    dirty=bytearray(blank);dirty[100001*512+17]=1
    for mode in range(4):test(dirty,mode)
    bad=bytearray(updated);bad[100016*512]^=1;bad[104112*512]^=1
    for mode in range(4):test(bad,mode)
    # Valid maximum generation refuses writes.
    exhausted=bytearray(updated);exhausted[100001*512:100002*512]=o.encode(o.Record(o.MAXGEN,1,2,0))
    for mode in range(4):test(exhausted,mode)
    # Every individual raw I/O call can fail; assert exact progress prefix.
    for image,mode in ((blank,1),(installed,2),(updated,3)):
        calls=sum(test(image,mode))
        for fail in range(1,calls+1):test(image,mode,fail)
    print('PASS actual x86-64 engine, cases',tested,'including all metadata field classes, slot corruption, operation refusals, generation exhaustion and every I/O call failure')
    code.close();state.close();disk.close()
if __name__=='__main__':run()
