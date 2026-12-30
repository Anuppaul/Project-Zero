"""Independent actual QEMU app scheduler trace/context oracle.

No native emitter import. Every CPL3 event is read from the VM exception
trace, filtered by its physical root (never by its claimed application ID).
"""
import re
import struct
from collections import Counter, defaultdict

CONTROL=0x373000
RECORDS=0x374000
ROOTS=0x375000
STEP=0x7000
COUNT=3
VA=0x8000000000
P=4096
MASK=(1<<64)-1
REGS='RAX RBX RCX RDX RSI RDI RBP R8 R9 R10 R11 R12 R13 R14 R15'.split()

def trace(g,p):
    out=[]
    source=(g.base/'exceptions.log').read_text(errors='replace')
    for b in re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',source):
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+) pc=([0-9a-fA-F]+) SP=([0-9a-fA-F]+):([0-9a-fA-F]+)',b)
        if not m or int(m[4])!=3:continue
        v,e,sw,cpl,cs,rip,pc,ss,rsp=[int(x,16) for x in m.groups()]
        r={k:int(x,16) for k,x in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',b)}
        delta=r['CR3']-p-ROOTS
        if not 0<=delta<COUNT*STEP:
            # The only other admitted user roots are the prior OS-06 cohort.
            legacy=r['CR3']-p-0x150000
            assert 0<=legacy<10*0x6000 and legacy%0x6000==0,r
            continue
        assert delta%STEP==0
        assert cs==0x33 and ss==0x2b and rip==pc==r['RIP'] and rsp==r['RSP']
        assert r['CR0']&8 and not r['CR4']&(1<<16)
        assert r['RFL']&2 and r['RFL']&0x200 and not r['RFL']&0x3000
        assert re.search(r'(?m)^FS =0000 0000000000000000 ',b)
        assert re.search(r'(?m)^GS =0000 0000000000000000 ',b)
        out.append((delta//STEP,v,e,sw,r))
    return out

def package_code(package,slot):
    assert len(package)==192
    magic,ver,appid,rights,length,entry,reserved=struct.unpack_from('<8s6I',package)
    assert (magic,ver,appid,entry,reserved)==(b'PZAPP001',1,slot,0,0)
    assert 0<length<=160 and not any(package[32+length:])
    return package[32:32+length]

def check(g,p,mask,packages,variant='default',*,exit_values=None,fault_offset=None):
    """Require exact admitted mask and package bytes from external fixture.
    Optional explicit expected completion scalars/diagnostic fault offset.
    Returns service syscall trace for the independent SDK service oracle.
    """
    assert 0<=mask<=7
    if exit_values is None:exit_values={0:10,1:8589934593}
    if fault_offset is None:fault_offset=99
    raw=g.memory(p+CONTROL,P); records=g.memory(p+RECORDS,P)
    ev=trace(g,p)
    if mask==0 and raw==bytes(P):
        assert records==bytes(P) and not ev
        print('PASS app scheduler skipped empty cohort; control/records all zero, zero CPL3 app events')
        return []
    fields=struct.unpack_from('<8s19Q',raw)
    magic,active,current,switches,preempts,syscalls,completed,faults,ksp,kflags,denials,initial,yields,cr0,cr3,fs,gs,admitted,target,timeouts=fields
    assert (magic,active,current,admitted,target)==(b'PZAPSC01',0,MASK,mask,mask.bit_count()),fields
    assert initial==target and completed+faults==target
    assert not any(raw[160:]) and p+0x13000<=ksp<p+0x22000 and ksp%8==0
    assert kflags&2 and not kflags&0x3000 and fs==gs==0 and not cr0&8
    live=g.regs()
    assert live['CR0']==cr0 and live['CR3']==cr3==p+0x123000 and live['R15']==p
    assert live['RFL']&0x600==kflags&0x600
    assert (live['CS'],live['SS'],live['DS'],live['ES'],live['FS'],live['GS'])==(8,16,16,16,0,0)
    rows=[struct.unpack_from('<32Q',records,i*256) for i in range(COUNT)]
    assert not any(records[COUNT*256:])
    ready={i for i in range(COUNT) if mask>>i&1}; prev=COUNT-1
    code={i:package_code(packages[i],i) for i in ready}
    dispatched=Counter(); irq=Counter(); calls=defaultdict(list); yield_count=Counter()
    terminal={};service_calls=[];unknown=0;order=[];nmis=0;budget=0
    for i,v,e,sw,r in ev:
        assert ready
        want=next((prev+n)%COUNT for n in range(1,COUNT+1) if (prev+n)%COUNT in ready)
        assert i==want,(i,want,v,order)
        if v==2:
            assert e==sw==0;nmis+=1;continue
        prev=i;order.append(i);dispatched[i]+=1
        pos=r['RIP']-VA
        assert 0<=pos<len(code[i]),(i,v,pos)
        if v==0x20:
            assert e==sw==0;irq[i]+=1
            if irq[i]==32:
                budget+=1;ready.remove(i);terminal[i]=(4,0x100,0,r,v)
            else:assert irq[i]<32
        elif v==0x80:
            assert e==0 and sw==1 and code[i][pos:pos+2]==b'\xcd\x80',(i,pos)
            op=r['RAX'];calls[i].append(op)
            if len(calls[i])==128:
                budget+=1;ready.remove(i);terminal[i]=(4,0x100,0,r,v)
            elif op==1:yield_count[i]+=1
            elif op==2:
                if exit_values is not None:assert r['RDX']==exit_values[i],(i,r['RDX'])
                ready.remove(i);terminal[i]=(3,0,0,r,v)
            elif 0x20<=op<=0x22:service_calls.append((i,r))
            else:unknown+=1
        else:
            assert sw==0
            # The only intentional real app exception is the admitted app2
            # diagnostic's UD2, not an arbitrary fault mistaken for success.
            assert variant=='default' and i==2 and (v,e)==(6,0)
            assert code[i][pos:pos+2]==b'\x0f\x0b'
            if fault_offset is not None:assert pos==fault_offset,(pos,fault_offset)
            ready.remove(i);terminal[i]=(4,v,e,r,v)
    assert not ready and len(terminal)==initial
    # Explicit app manifest semantics, independent of native generator:
    # expected positive clients submit exactly three SDK attempts, publish,
    # and exit. Default diagnostic performs three refusals then unknown op.
    expected_calls={0:[0x20,0x20,0x20,0x22,2],1:[0x21,0x21,0x21,0x22,2],
                    2:[0x20,0x21,0x22,0x7f] if variant=='default' else []}
    if variant in ('syscall-budget','calls'):expected_calls[2]=[1]*128
    for i in range(COUNT):
        if mask>>i&1 and i in expected_calls:
            assert calls[i]==expected_calls[i],(i,calls[i],expected_calls[i])
    otr=(sum(dispatched.values()),sum(irq.values()),sum(map(len,calls.values())),sum(yield_count.values()),unknown,budget)
    assert otr==(switches,preempts,syscalls,yields,denials,timeouts),(otr,fields)
    assert completed==sum(t[0]==3 for t in terminal.values())
    assert faults==sum(t[0]==4 for t in terminal.values())
    for i,row in enumerate(rows):
        if not mask>>i&1:
            assert not any(row),row;continue
        state,root,ins,prem,numcalls,numyield,vector,error,frip,fcr2=row[:10]
        ts,tv,te,r,v=terminal[i]
        assert (state,root,ins,prem,numcalls,numyield)==(ts,p+ROOTS+i*STEP,dispatched[i],irq[i],len(calls[i]),yield_count[i]),(i,row)
        assert row[10:25]==tuple(r[k] for k in REGS),(i,row,r)
        srip,cs,rf,rsp,ss=row[25:30]
        assert (srip,cs,rsp,ss)==(r['RIP']+2*(v==0x80),0x33,r['RSP'],0x2b),(i,row,r)
        # TCG records the pre-entry flags, not the stack frame. On the
        # diagnostic's REP-prefixed PAUSE loop, a PIT interrupt can carry RF
        # in the saved frame even when the pre-entry trace has it clear.
        # Require all other bits exact and permit this difference only for
        # the measured software-budget path (never on routine syscalls).
        if variant=='budget' and i==2 and v==0x20:
            assert rf in (r['RFL'],r['RFL']|0x10000),(i,row,r)
        else:
            assert rf==(r['RFL']|0x10000 if v not in (0x20,0x80) else r['RFL']),(i,row,r)
        assert row[30:]==(0,0)
        assert (vector,error,frip,fcr2)==(tv,te,srip if ts==4 else 0,r['CR2'] if tv==14 else 0),(i,row,r)
        if i<2:assert ts==3,(i,row)
        elif variant=='default':assert (ts,tv)==(4,6)
        elif variant=='budget':assert (ts,tv,prem)==(4,0x100,32)
        elif variant in ('syscall-budget','calls'):assert (ts,tv,numcalls,numyield)==(4,0x100,128,127)
        else:raise AssertionError(variant)
    print(f'PASS actual isolated app schedule: mask={mask:#x}, {switches} ordered dispatches, {preempts} PIT preemptions, {syscalls} syscalls ({len(service_calls)} SDK), {completed} completions, {faults} failures ({timeouts} budget), {nmis} NMIs; all terminal frames and empty records exact')
    return service_calls
