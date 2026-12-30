"""Native host transition oracle with explicit mock block-copy leaves.

Only the transport differs from the real ATA path; transaction and namespace
execute their exact literal bytes. No host test implies hardware durability;
actual disk/flush/cut-point tests are separate VM acceptance gates.
"""
import ctypes as C,mmap,struct,sys,time,statistics,random
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'os31-boot'))
from build import Bytes
import transaction,namespace,fixture
F,A,W,S=0x19c000,0x19d000,0x19e000,0x19f000
B=0x196000;M=0x1b0000;D=0x200000;P=4096;N=fixture.SIZE

def runtime():
    b=Bytes();h,L,j=b.h,b.l,b.r
    d=lambda n:struct.pack('<I',n).hex()
    for name in ('fs_mount','fs_begin','fs_commit','fs_abort'):
        L('host_'+name);h('4157 4989ff');j('e8',name);h('415f c3')
    L('host_hash');h('4889f1 4889fe');j('e9','fs_hash')
    transaction.emit(b);namespace.emit(b)
    def step(counter):
        h('49ff87'+d(M)+' 498b97'+d(M)+' 493b97'+d(M+8));j('0f84','mock_fail')
        h('49ff87'+d(M+counter))
    L('blk_read');h('483d00100000');j('0f83','mock_fail');step(16)
    h('48c1e009 498db407'+d(D)+' 498dbf'+d(B)+' b940000000 fc f348a5 31c0 c3')
    L('blk_write')
    h('4883f810');j('0f82','mock_fail');h('4883f815');j('0f86','mock_write_ok')
    h('4883f820');j('0f82','mock_fail');h('4883f825');j('0f87','mock_fail')
    L('mock_write_ok');step(24)
    h('48c1e009 498dbc07'+d(D)+' 498db7'+d(B)+' b940000000 fc f348a5 31c0 c3')
    L('blk_flush');step(32);h('31c0 c3')
    L('mock_fail');h('48c7c0fbffffff c3')
    return b,b.finish()

def run():
    b,raw=runtime();pages=(len(raw)+P-1)&-P
    with mmap.mmap(-1,pages,prot=mmap.PROT_READ|mmap.PROT_WRITE) as code, mmap.mmap(-1,D+N) as mem:
        code[:len(raw)]=raw
        base=C.addressof(C.c_char.from_buffer(code));p=C.addressof(C.c_char.from_buffer(mem))
        libc=C.CDLL(None);libc.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int]
        assert libc.mprotect(base,pages,mmap.PROT_READ|mmap.PROT_EXEC)==0
        FNC=C.CFUNCTYPE(C.c_long,C.c_void_p);HF=C.CFUNCTYPE(C.c_uint64,C.c_void_p,C.c_size_t)
        api={n:FNC(base+b.labels['host_'+n]-0x1000) for n in ('fs_mount','fs_begin','fs_commit','fs_abort')}
        hsh=HF(base+b.labels['host_hash']-0x1000)
        def call(n):return api[n](p)
        def reset(disk,fail=0):
            mem[F:F+4*P]=bytes(4*P);mem[B:B+P]=bytes(P);mem[M:M+P]=bytes(P);mem[D:D+N]=disk
            struct.pack_into('<Q',mem,M+8,fail)
        def ctl():return struct.unpack_from('<8s9QqQ',mem,F)
        def stats():return struct.unpack_from('<5Q',mem,M)
        def disk():return bytes(mem[D:D+N])
        def active():return bytes(mem[A:A+2560])
        zero=fixture.make();gen1=fixture.put_snapshot(zero,0,1);gen2=fixture.put_snapshot(gen1,1,2)
        rng=random.Random(31)
        for length in (0,1,2,7,8,19,256,512,2560,4096,*[rng.randrange(4097) for _ in range(80)]):
            data=rng.randbytes(length);buf=C.create_string_buffer(data)
            assert hsh(buf,length)==fixture.fnv64(data)
        reset(zero);assert call('fs_mount')==0
        assert ctl()==(b'PZFS0001',1,1,0,1,0,0,1,0,2,0,1),ctl()
        assert disk()==gen1 and stats()[2:]==(12,7,3)
        assert active()==fixture.encode_body(1) and not any(mem[W:S+P])
        assert call('fs_mount')==-22 and ctl()[1:10]==(1,1,0,1,0,0,1,0,2)
        assert call('fs_begin')==0 and call('fs_begin')==-16
        assert struct.unpack_from('<Q',mem,W+8)[0]==2
        mem[W+40]=1;old=disk();counters=stats();assert call('fs_commit')==-22 and stats()==counters and disk()==old
        assert ctl()[6]==1 and call('fs_abort')==0 and not any(mem[W:W+P]);assert call('fs_abort')==-22
        assert call('fs_begin')==0 and call('fs_commit')==0
        assert disk()==gen2 and ctl()[1:10]==(1,2,1,3,0,0,2,1,2)
        reset(gen2);assert call('fs_mount')==0 and ctl()[1:]==(1,2,1,3,0,0,0,0,1,0,0)
        print('PASS native hash independent random vectors, blank format, mount both committed slots, invalid commit no I/O, abort, repeated mount refusal')
        # Dirty invalid media must never reach blank format.
        dirty=bytearray(zero);dirty[17*512]=1
        reset(dirty);assert call('fs_mount')==-22 and ctl()[1]==2 and ctl()[5]==1 and stats()[2:]==(12,0,0) and disk()==dirty
        # A dirty second slot cannot eclipse a validated older slot.
        torn=bytearray(gen1);torn[33*512]=0x71
        reset(torn);assert call('fs_mount')==0 and ctl()[2:6]==(1,0,1,2) and disk()==torn
        # Checksum-valid structurally invalid candidate rejected independently.
        invalid_body=bytearray(fixture.encode_body(2));invalid_body[40]=1
        bad=fixture.put_snapshot(gen1,1,2,body=invalid_body)
        reset(bad);assert call('fs_mount')==0 and ctl()[2:6]==(1,0,1,2)
        maximum=fixture.put_snapshot(zero,0,(1<<64)-1)
        reset(maximum);assert call('fs_mount')==0 and call('fs_begin')==-22 and stats()[2:]==(12,0,0)
        for failure in range(1,13):
            reset(gen2,failure);assert call('fs_mount')==-5 and ctl()[1]==2 and disk()==gen2 and stats()[3:]==(0,0)
        # Every command gets an independent injected failure. External
        # byte model commits successful writes immediately (NOT durability).
        new_body=fixture.encode_body(2);new_seal=fixture.encode_commit(2,1,new_body)
        sequence=[(32,bytes(512)),None,*[(33+i,new_body[i*512:(i+1)*512]) for i in range(5)],None,(32,new_seal),None]
        assert len(sequence)==10
        for failure in range(1,11):
            reset(gen1);assert call('fs_mount')==0 and call('fs_begin')==0
            struct.pack_into('<Q',mem,M+8,stats()[0]+failure)
            assert call('fs_commit')==-5,(failure,ctl())
            assert ctl()[1:4]==(2,1,0) and ctl()[6]==0 and active()==fixture.encode_body(1) and not any(mem[W:W+P])
            expected=bytearray(gen1)
            for action in sequence[:failure-1]:
                if action is not None:
                    lba,data=action;expected[lba*512:(lba+1)*512]=data
            assert disk()==expected,failure
            before=stats();assert call('fs_begin')==-19 and call('fs_commit')==-19 and stats()==before
        print('PASS native dirty-volume refusal, fallback, malformed checksummed namespace, max-gen refusal; all 12 mount read and 10 commit write/flush fault points exact under mock block transport')
        data=fixture.encode_body(1);buf=C.create_string_buffer(data);expected_hash=fixture.fnv64(data);samples=[]
        for _ in range(7):
            t=time.perf_counter_ns()
            for i in range(1000):assert hsh(buf,len(data))==expected_hash
            samples.append((time.perf_counter_ns()-t)/1000)
        print(f'Native FNV1a64 over 2560 bytes median {statistics.median(samples):.0f} ns (7x1000 ctypes; mock transport benchmark only)')

if __name__=='__main__':run()
