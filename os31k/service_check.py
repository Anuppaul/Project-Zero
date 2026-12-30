"""External native SDK dispatch-core regression (actual CPU, host tooling only).

The privileged caller checks run only in the VM; this test invokes exactly the
resident dispatch core after its identity gate, against synthetic task records.
No compiler, assembler, generated object file, FFI to an alternate SDK, or guest
authentication bypass is used in the bootable product.
"""
import ctypes as C
import mmap, random, struct, sys, time
from pathlib import Path
import apps

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os31-boot'))
from build import Bytes, TEXT
P=4096
U64=(1<<64)-1
ROWS=((1,0,1),(0,1,1),(0,0,0))
libc=C.CDLL(None,use_errno=True)
libc.mprotect.argtypes=(C.c_void_p,C.c_size_t,C.c_int)
libc.mprotect.restype=C.c_int

def addr(m):return C.addressof(C.c_char.from_buffer(m))

def protect(p,n,flags):
    if libc.mprotect(p,n,flags):raise OSError(C.get_errno(),'mprotect')

def native():
    a=Bytes()
    a.l('host_entry')
    a.h('4156 4157 4989ff 4883ec08')
    a.r('e8','host_start')
    a.h('4883c408 415f 415e c3')
    a.l('host_start')
    a.h('55 4154 4155 4989f4')
    a.h('4d69ec00700000 4f8dac2f00503700')
    a.h('4c89e1 48c1e108 4d8db700403700 4901ce')
    a.h('498d8700c03800')
    a.r('e9','app_service_core')
    a.l('panic');a.h('0f0b')
    apps.emit(a)
    ro=apps.rodata(a,TEXT+len(a.raw))
    code=a.finish()+ro
    mem=mmap.mmap(-1,(len(code)+P-1)//P*P,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    p=addr(mem);mem[:len(code)]=code
    protect(p,len(mem),mmap.PROT_READ|mmap.PROT_EXEC)
    return mem,C.CFUNCTYPE(C.c_int64,C.c_void_p,C.c_uint64)(p)

def fixture(i):
    # Independent oracle intentionally does not call any SDK helper.
    if i==0:
        return ('Zero বাংলা\U0001f600\u0100\u0800\U0010ffff'.encode()+
                bytes([0x80,0xc0,0xaf,0xed,0xa0,0x80,0xf4,0x90,0x80,0x80,0xff]))
    return random.Random(31+i).randbytes(P)

def model(slot,op,offset,count,data,audit):
    audit[0]+=1
    if op not in (0x20,0x21,0x22):
        value=-38;audit[5]+=1
    elif not ROWS[slot][op-0x20]:
        value=-13;audit[4]+=1
    elif op==0x22:
        if count:value=-22;audit[5]+=1
        else:value=0;audit[3]+=1;audit[7]=offset
    elif offset>P or count>(P-offset)//(4 if op==0x21 else 1) or (op==0x21 and offset%4):
        value=-22;audit[5]+=1
    elif op==0x20:
        try:value=len(data[offset:offset+count].decode('utf-8'));audit[1]+=1
        except UnicodeDecodeError:value=-84;audit[5]+=1
    else:
        value=sum(struct.unpack_from('<'+str(count)+'I',data,offset));audit[2]+=1
    audit[6]=value
    return value

def core_test():
    executable,invoke=native()
    report=mmap.mmap(-1,0x38d000,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    p=addr(report)
    data=[];audit=[[0]*8 for _ in range(3)]
    for i in range(3):
        off=0x379000+i*0x7000
        blob=fixture(i).ljust(P,b'\0')
        report[off:off+P]=blob;data.append(blob)
        # Protect both neighboring pages to catch SDK overreads or writes.
        protect(p+off-P,P,0);protect(p+off+P,P,0)
        protect(p+off,P,mmap.PROT_READ)
    report[0x38c000:0x38c008]=b'PZASVC01'
    rng=random.Random(0x31c)
    cases=0
    def check(slot,op,offset,count):
        nonlocal cases
        off=0x374000+slot*256
        struct.pack_into('<Q8xQQ',report,off+0x50,op,count,offset)
        expected=model(slot,op,offset,count,data[slot],audit[slot])
        actual=invoke(p,slot)
        assert actual==expected,(slot,op,offset,count,actual,expected)
        assert struct.unpack_from('<q',report,off+0x50)[0]==expected
        cases+=1
    # Every boundary case is tried against every right and both foreign slots.
    offsets=(0,1,4,17,4092,4093,4095,4096,4097,U64-3,U64)
    counts=(0,1,2,3,1023,1024,1025,4095,4096,4097,U64-1,U64)
    for s in range(3):
        for op in (0x20,0x21,0x22,0x7f):
            for o in offsets:
                for n in counts:check(s,op,o,n)
    begin=time.perf_counter_ns()
    for _ in range(6000):
        s=rng.randrange(3);op=rng.choice((0x20,0x21,0x22))
        o=rng.randrange(P+2);n=rng.randrange(P+2)
        check(s,op,o,n)
    elapsed=time.perf_counter_ns()-begin
    # Cover all UTF-8 slices around the bilingual sample and malformed suffix.
    for o in range(45):
        for n in range(45-o):check(0,0x20,o,n)
    for i in range(3):
        assert list(struct.unpack_from('<6QqQ',report,0x38c100+i*64))==audit[i]
        off=0x379000+i*0x7000
        assert report[off:off+P]==data[i]
    assert struct.unpack_from('<Q',report,0x38c008)[0]==cases
    print(f'PASS {cases} exact native service dispatch cases; every result and audit counter matches independent model; private data pages read-only with adjacent inaccessible guards')
    print(f'External model+native 6000 mixed calls: {elapsed/1e6:.3f} ms ({elapsed/6000:.1f} ns/call), host tooling included; no kernel timing claim')
    print('Observed receipts',audit)
    report.close();executable.close()

def check_vm_receipts(g,p,mask,mode,calls):
    """All native SDK syscall inputs, trusted roots, and exact receipt page."""
    sample='Zero বাংলা'.encode('utf-8')
    vals=(0,1,2,0xffffffff,0xffffffff)
    expected_inputs=(
        [(0x20,len(sample),1),(0x20,4095,2),(0x20,0,len(sample)),(0x22,len(sample.decode()),0)],
        [(0x21,4092,2),(0x21,1,1),(0x21,0,len(vals)),(0x22,sum(vals),0)],
        [(0x20,0,0),(0x21,0,0),(0x22,99,0)] if mode=='fault' else [])
    rows=[[0]*8 for i in range(3)];observed=[[] for i in range(3)]
    data=(sample+b'\xff'+bytes(P-len(sample)-1),
          struct.pack('<5I',*vals)+bytes(P-20),bytes(P))
    for i,r in calls:
        assert mask>>i&1 and r['CR3']==p+0x375000+i*0x7000
        op,o,n=(r[k] for k in ('RAX','RDX','RCX'))
        observed[i].append((op,o,n))
        if i==2:assert r['RBX']==5 and r['RSI']==0
        model(i,op,o,n,data[i],rows[i])
    expected=bytearray(P);struct.pack_into('<8sQ',expected,0,b'PZASVC01',len(calls))
    for i in range(3):
        assert observed[i]==(expected_inputs[i] if mask>>i&1 else []),(i,observed)
        struct.pack_into('<6QqQ',expected,0x100+i*64,*rows[i])
    assert g.memory(p+0x38c000,P)==expected
    print('  PASS captured VM SDK inputs (including forged claimant/grant), independent scalar/error model and exact receipt page incl all reserved bytes')


def vm_test():
    import contextlib
    import app_check as k
    import vm_check as v
    v.initialize()
    # Actual PZFS files and fully native CPL3 code. Neither guest memory nor
    # CPU state is altered by this external observer.
    pkgs=k.packages();disk=k.volume(k.files(pkgs))
    with contextlib.closing(v.Guest(256,False,initial=disk)) as g:
        p,*_=v.ready(g)
        calls=k.sc.check(g,p,7,pkgs)
        check_vm_receipts(g,p,7,'fault',calls)

if __name__=='__main__':
    if sys.argv[1:]==['--vm']:vm_test()
    elif not sys.argv[1:]:core_test()
    else:raise SystemExit('Usage: service_check.py [--vm]')
