"""Independent RAM-backed CPU verification of exact native provision code.

No firmware/power-loss claim. This is a literal-byte adapter to a disposable
64 MiB RAM mapping, with a complete native I/O event record and error injection.
No host disk device is written.
"""
import ctypes,mmap,struct,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes
import provision as p
import provision_oracle as o
import build_provision as b

STATE=0x220000;LOG=0x90000;EVENT_BYTES=24
READ,WRITE,FLUSH=1,2,3

def q(st,off):return struct.unpack_from('<Q',st,off)[0]
def put(st,off,val):struct.pack_into('<Q',st,off,val)

def harness():
    a=Bytes();h,L,j=a.h,a.l,a.r
    # Host SysV RDI=context -> native private MS-style R15=context.
    L('adapter');h('4157 4989ff');j('e8','prov_run');h('415f c3')
    p.emit(a)
    for name,kind,counter in [('read',READ,0xb0),('write',WRITE,0xb8),
                              ('flush',FLUSH,0xc0)]:
        L('rel_'+name)
        if kind==FLUSH:h('31c9 31d2')
        # Record attempted call (including failing call) before touching buffer.
        h('4d8b97c8000000 4d6bd218 4f8d9c17'+struct.pack('<I',LOG).hex())
        h('49c703'+struct.pack('<I',kind).hex()+'49894b08 49895310')
        h('49ff87'+struct.pack('<I',counter).hex()+'49ff87c8000000')
        h('498b87c8000000 493b87d0000000');j('0f84','adapter_error')
        if kind!=FLUSH:
            h('56 57')
            if kind==READ:h('498bb780000000 48c1e109 4801ce 4c89c7')
            else:h('498bbf80000000 48c1e109 4801cf 4c89c6')
            h('4889d1 fc f3a4 5f 5e')
        h('31c0 c3')
    L('adapter_error');h('48c7c0fbffffff c3')
    while len(a.raw)%4096:h('90')
    code_len=len(a.raw)
    a.raw.extend(b.template(a,0x1000+code_len))
    raw=a.finish()
    code=mmap.mmap(-1,len(raw),flags=mmap.MAP_PRIVATE|mmap.MAP_ANONYMOUS,
                   prot=mmap.PROT_READ|mmap.PROT_WRITE)
    code.write(raw)
    addr=ctypes.addressof(ctypes.c_char.from_buffer(code))
    lib=ctypes.CDLL(None,use_errno=True)
    lib.mprotect.argtypes=(ctypes.c_void_p,ctypes.c_size_t,ctypes.c_int)
    assert lib.mprotect(addr,code_len,mmap.PROT_READ|mmap.PROT_EXEC)==0
    assert lib.mprotect(addr+code_len,len(raw)-code_len,mmap.PROT_READ)==0
    fn=ctypes.CFUNCTYPE(ctypes.c_int64,ctypes.c_void_p)(addr)
    return code,fn

def expected_ops(initial):
    reads=[(READ,0 if x==128 else x*p.CHUNK_SECTORS,p.CHUNK_BYTES)
           for x in range(p.CHUNKS)]
    marker=(READ,p.MARKER_LBA,512)
    order=o.planned_writes(initial)
    writes=[(WRITE,x*p.CHUNK_SECTORS,p.CHUNK_BYTES) for x in order if x]
    flush=(FLUSH,0,0)
    header=[(WRITE,0,p.CHUNK_BYTES)] if 0 in order else []
    return tuple([marker]+reads+writes+[flush]+header+[flush]+reads+
                 [(WRITE,p.MARKER_LBA,512),flush,marker])

def run():
    code,fn=harness()
    disk=mmap.mmap(-1,o.DISK_BYTES);state=mmap.mmap(-1,STATE)
    dptr=ctypes.addressof(ctypes.c_char.from_buffer(disk))
    sptr=ctypes.addressof(ctypes.c_char.from_buffer(state))
    claim=o.claimed_target();canonical=o.canonical();target=o.claimed_template()
    tested=0
    def test(initial,fail=0):
        nonlocal tested
        disk.seek(0);disk.write(initial);state.seek(0);state.write(bytes(STATE))
        put(state,0x80,dptr);put(state,0xd0,fail)
        # Preflight decision via independent byte oracle.
        try:ops=expected_ops(initial);allowed=True
        except o.Refused:allowed=False;ops=None
        status=fn(sptr);after=disk[:];calls=q(state,0xc8)
        records=tuple(struct.unpack_from('<3Q',state,LOG+i*EVENT_BYTES)
                      for i in range(calls))
        assert calls==sum(q(state,k) for k in (0xb0,0xb8,0xc0))
        assert q(state,p.CTL)==int.from_bytes(p.MAGIC,'little')
        assert q(state,p.RESULT)==status&((1<<64)-1)
        if not allowed:
            assert not fail and status and not any(r[0]==WRITE for r in records)
            o.assert_refused(initial,after)
        elif fail:
            assert status==-5 and records==ops[:fail],(status,fail,records[-1:])
            result=bytearray(initial)
            for kind,lba,length in records[:-1]:
                if kind==WRITE:
                    off=lba*512
                    result[off:off+length]=(o.FINAL_SECTOR if lba==p.MARKER_LBA and length==512
                                            else target[off:off+length])
            assert after==result,(status,fail)
        else:
            assert status==0 and records==ops,(status,records[:4],q(state,p.PHASE))
            assert q(state,p.PHASE)==9 and q(state,p.SCANNED_COUNT)==128
            assert q(state,p.VERIFIED_COUNT)==128
            assert q(state,p.WRITE_COUNT)==len(o.planned_writes(initial))
            assert q(state,p.DIRTY_COUNT)==q(state,p.WRITE_COUNT)
            assert sum(state[p.DIRTY:p.DIRTY+128])==q(state,p.DIRTY_COUNT)
            assert after==canonical
        tested+=1
        return records
    records=test(claim)
    test(target)  # all template bytes complete, but claim still provisional
    # True sector-granular resume, including a noncontiguous mixture.
    partial=bytearray(claim)
    for i in range(0,o.SECTORS,37):
        off=i*512;partial[off:off+512]=target[off:off+512]
    test(bytes(partial))
    test(canonical);test(bytes(o.DISK_BYTES))
    for off in (0,511,1024,0x80000+513,65539*512+13,p.MARKER_LBA*512+511,o.DISK_BYTES-1):
        wrong=bytearray(claim);wrong[off]^=0x5a;test(bytes(wrong))
    # Sample read ordinals throughout both full passes, all write/flush
    # calls, final marker read, and first call; exact attempted trace/prefix.
    points={1,2,3,63,129,len(records),len(records)-3}
    points.update(i for i,r in enumerate(records,1) if r[0]!=READ)
    verify_reads=[i for i,r in enumerate(records,1) if r[0]==READ and i>129]
    points.update((verify_reads[0],verify_reads[len(verify_reads)//2],verify_reads[-2]))
    for fail in sorted(points):test(claim,fail)
    print('PASS native provision CPU:',tested,'cases;',len(points),
          'injected I/O failures; complete attempt sequence, exact disk prefix, '
          'byte-level admission and final identity checked.')
    code.close();disk.close();state.close()
if __name__=='__main__':run()
