"""Actual QEMU timing of R31-F task_run entry to its return.

Uses only debugger hardware execution breakpoints on the delivered image.
Includes the intentionally long worker delay loops, task setup/restore,
round-robin execution, hardware IRQs, IPC and faults; not IPC-call latency.
Host wall timing includes GDB continue/stop transport overhead. The PIT
tick difference independently gives nominal delivered-tick duration.
"""
from pathlib import Path
import contextlib,gzip,hashlib,importlib.util,statistics,struct,time
HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)

def locations(efi):
    pe=c.u32(efi,60);opt=pe+24
    assert efi[pe:pe+4]==b'PE\0\0'
    base=c.u64(efi,opt+24)
    name,size,va,rs,off=struct.unpack_from('<8sIIII',efi,opt+240)
    assert name==b'.text\0\0\0'
    text=efi[off:off+min(size,rs)]
    sig=bytes.fromhex('9cfa53554154415541564157fc4c8d3d')
    assert text.count(sig)==1
    idx=text.index(sig)
    calls=[]
    for i in range(len(text)-5):
        if text[i]==0xe8 and i+5+struct.unpack_from('<i',text,i+1)[0]==idx:
            # Real session call followed by test RAX, conditional panic.
            if text[i+5:i+10]==bytes.fromhex('4885c00f85'):calls.append(i)
    assert len(calls)==1,calls
    return base+va+idx,base+va+calls[0]+5

def bench(i,entry,ret):
    with contextlib.closing(c.Guest(256,True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        assert g.remote(f'Z1,{entry:x},1')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.remote(f'z1,{entry:x},1')=='OK'
        regs=g.regs();p=regs['R15']
        assert regs['RIP']==entry and regs['CPL']==0 and regs['CR3']==p+0x123000
        assert g.memory(p+0x14a000,8)==bytes(8)
        assert g.memory(p+0x18c000,16)==b'PZIPC001'+bytes(8)
        ticks0=c.u64(g.memory(p+0x134108,8),0)
        assert g.remote(f'Z1,{ret:x},1')=='OK'
        t0=time.perf_counter_ns()
        assert g.remote('c').startswith('T05')
        wall=time.perf_counter_ns()-t0
        assert g.remote(f'z1,{ret:x},1')=='OK'
        r=g.regs();assert r['RIP']==ret and r['CPL']==0 and r['RAX']==0
        assert all(r[k]==regs[k] for k in ('RBX','RBP','R12','R13','R14','R15','CR0','CR3'))
        assert r['RSP']==regs['RSP']+8
        assert (r['RFL']^regs['RFL'])&~0x10100==0 # exclude debugger TF/RF only
        ticks1=c.u64(g.memory(p+0x134108,8),0)
        _,active,current,switches,preempts,syscalls,done,faults=struct.unpack('<8s7Q',g.memory(p+0x14a000,64))
        assert (active,current,done,faults)==(0,(1<<64)-1,2,8)
        ipc=c.u64(g.memory(p+0x18c008,8),0)
        assert 0<ipc<=128 and ticks1>ticks0 and preempts>1
        g.remote('c',run=True)
        magic,p2,_,_=struct.unpack('<8sQQQ',g.wait())
        assert magic==b'PZLIVE02' and p==p2
        elapsed=wall/1e6
        nominal=(ticks1-ticks0)*11932*1000/1193182
        print(f'run {i}: host wall={elapsed:.3f} ms, delivered ticks={ticks1-ticks0} (nominal {nominal:.3f} ms), dispatches={switches}, preemptions={preempts}, syscalls={syscalls}, audited IPC={ipc}')
        return elapsed

if __name__=='__main__':
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31f.img.gz').read_bytes())
    print('EFI SHA256',hashlib.sha256(c.EFI).hexdigest())
    print('3 fresh QEMU TCG q35 256 MiB guests; task_run entry to return; hardware breakpoints only.')
    a,b=locations(c.EFI)
    print(f'entry={a:#x}, return={b:#x}')
    samples=[bench(i,a,b) for i in range(1,4)]
    print(f'Host wall median {statistics.median(samples):.3f} ms; range {min(samples):.3f}–{max(samples):.3f} ms.')
    print('Not per-call IPC latency; includes worker delay, initialization, scheduling, IRQs, faults and debugger transport.')
