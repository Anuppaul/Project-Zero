"""Independent actual QEMU scheduler trace and native RAM oracle.

No scheduler/users/layout import. Reconstruct round-robin and independently
evaluate affine worker state at interrupted loop instruction boundaries.
"""
import re,struct
from collections import Counter,defaultdict
VA=0x8000000000;P=0x1000;CONTROL=0x14a000;RECORDS=0x14b000
COUNT=10;TASK_REGION=0x150000;STRIDE=0x6000;MASK=(1<<64)-1
REGS='RAX RBX RCX RDX RSI RDI RBP R8 R9 R10 R11 R12 R13 R14 R15'.split()
FAULTS={2:(14,5,VA+0xd,None),3:(14,6,VA+0xa,VA+0x2ff8),
        4:(14,7,VA+0xa,VA),5:(14,21,VA+0x1080,VA+0x1080),
        6:(13,0,VA,0),7:(6,0,VA,0),8:(7,0,VA,0),9:(13,0,VA+4,0)}
N=12_000_000;M=1664525

def affine(i,n):
    m=M;b=0x9e3779b97f4a7c15^(i*0x0102030405060708)
    x=0x0123456789abcdef^(i*0x13579bdf2468ace0)
    while n:
        if n&1:x=(m*x+b)&MASK
        b=(m*b+b)&MASK;m=m*m&MASK;n>>=1
    return x

def trace(g,p):
    source=(g.base/'exceptions.log').read_text(errors='replace')
    result=[]
    for b in re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',source):
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+) pc=([0-9a-fA-F]+) SP=([0-9a-fA-F]+):([0-9a-fA-F]+)',b)
        if not m or int(m[4])!=3:continue
        v,e,sw,cpl,cs,rip,pc,ss,rsp=[int(x,16) for x in m.groups()]
        r={k:int(val,16) for k,val in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',b)}
        assert cs==0x33 and ss==0x2b and rip==pc==r['RIP'] and rsp==r['RSP']
        assert r['CR0']&8 and not r['CR4']&(1<<16)
        assert r['RFL']&2 and r['RFL']&0x200 and not r['RFL']&0x3000
        assert re.search(r'(?m)^FS =0000 0000000000000000 ',b)
        assert re.search(r'(?m)^GS =0000 0000000000000000 ',b)
        delta=r['CR3']-p-TASK_REGION
        assert 0<=delta<COUNT*STRIDE and delta%STRIDE==0
        result.append((delta//STRIDE,v,e,sw,r))
    return result

def check_loop(i,r,loop):
    off=r['RIP']-VA-loop
    if off not in (0,7,10,12):return False
    n=N-r['RCX'];assert 0<=n<=N
    b=0x9e3779b97f4a7c15^(i*0x0102030405060708)
    expected=affine(i,n)
    if off==7:expected=M*expected&MASK
    elif off==10:expected=(M*expected+b)&MASK
    assert r['RAX']==expected and r['RDX']==b and r['RSP']==VA+0x4000-48,(i,off,n,r)
    sentinels=('RBX','RBP','RSI','RDI','R8','R9','R10','R11','R12','R13','R14')
    assert all(r[k]==(0x1122334400000000|(i<<24)|(j*0x010101)) for j,k in enumerate(sentinels,1))
    assert r['R15']==VA+P
    return True

def check(g,p,base,sections,efi):
    raw=g.memory(p+CONTROL,P)
    magic,active,current,switches,preempts,syscalls,completions,faults,ksp,kflags,denials,initial,yields,cr0,cr3,fs,gs=struct.unpack_from('<8s16Q',raw)
    assert magic==b'PZSCH001' and active==0 and current==MASK
    assert (syscalls,completions,faults,denials,initial,yields)==(6,2,8,2,10,2)
    assert not any(raw[136:]) and p+0x13000<=ksp<p+0x22000 and ksp%8==0
    assert kflags&2 and not kflags&0x3000
    live=g.regs()
    assert live['CR0']==cr0 and live['CR3']==cr3==p+0x123000 and live['R15']==p
    assert live['RFL']&0x600==kflags&0x600
    assert (live['CS'],live['SS'],live['DS'],live['ES'],live['FS'],live['GS'])==(8,16,16,16,0,0)
    assert fs==gs==0 and not cr0&8

    all_records=g.memory(p+RECORDS,0x5000)
    rows=[struct.unpack_from('<32Q',all_records,i*256) for i in range(COUNT)]
    assert not any(all_records[COUNT*256:])
    vs,va,rs,off,_=sections['.text']
    code=efi[off:off+min(vs,rs)]
    assert len(code)%P==0 and len(code)>=COUNT*P
    pages=[code[len(code)-COUNT*P+i*P:len(code)-COUNT*P+(i+1)*P] for i in range(COUNT)]
    loop_sig=bytes.fromhex('4869c0')+struct.pack('<I',M)+bytes.fromhex('4801d0 ffc9 0f85')
    loops=[]
    for i in (0,1):
        assert pages[i].count(loop_sig)==1;loops.append(pages[i].index(loop_sig))
    events=trace(g,p)
    ready=set(range(COUNT));prev=COUNT-1
    dispatched=Counter();irq=Counter();loop_irq=Counter();calls=defaultdict(list);terminal={}
    order=[];nmis=0
    for i,v,e,sw,r in events:
        assert ready
        expected=next((prev+n)%COUNT for n in range(1,COUNT+1) if (prev+n)%COUNT in ready)
        assert i==expected,(i,expected,v,order)
        if v==2:
            assert e==sw==0
            nmis+=1;continue
        prev=i;order.append(i);dispatched[i]+=1
        if v==0x20:
            assert e==sw==0
            irq[i]+=1
            if i<2 and check_loop(i,r,loops[i]):loop_irq[i]+=1
        elif v==0x80:
            assert e==0 and sw==1 and i<2
            pos=r['RIP']-VA
            assert pages[i][pos:pos+2]==bytes.fromhex('cd80')
            calls[i].append(r['RAX'])
            assert calls[i]==[0xffff,1,2][:len(calls[i])]
            if r['RAX']==2:
                ready.remove(i);terminal[i]=(v,e,r)
        else:
            assert i in FAULTS and sw==0
            vector,error,rip,cr2=FAULTS[i]
            assert (v,e,r['RIP'])==(vector,error,rip)
            if v==14:assert r['CR2']==(p if cr2 is None else cr2)
            ready.remove(i);terminal[i]=(v,e,r)
    assert not ready and len(terminal)==COUNT
    assert all(calls[i]==[0xffff,1,2] and irq[i]>=1 and loop_irq[i]>=1 for i in (0,1))
    assert sum(dispatched.values())==switches and sum(irq.values())==preempts
    assert sum(map(len,calls.values()))==syscalls
    # Reconcile complete final native context with independent TCG CPU
    # state; INT reports opcode RIP, HW saved RIP follows instruction.
    # Fault delivery sets RF in saved RFLAGS.
    for i,row in enumerate(rows):
        state,root,ins,prem,numcalls,numyield,vector,error,frip,fcr2=row[:10]
        v,e,r=terminal[i];want_state=3 if i<2 else 4
        assert (state,root,ins,prem,numcalls,numyield)==(want_state,p+TASK_REGION+i*STRIDE,dispatched[i],irq[i],len(calls[i]),int(i<2))
        assert row[10:25]==tuple(r[k] for k in REGS),(i,row,r)
        saved_rip,cs,rf,rsp,ss=row[25:30]
        assert (saved_rip,cs,rsp,ss)==(r['RIP']+2*(i<2),0x33,r['RSP'],0x2b)
        assert rf==(r['RFL'] if i<2 else r['RFL']|0x10000),(i,rf,r['RFL'])
        assert row[30:]==(0,0)
        if i<2:
            assert (vector,error,frip,fcr2)==(0,0,0,0)
            b=g.memory(p+TASK_REGION+i*STRIDE+0x4000,56)
            report,id_,result,work,yielded,n,deny=struct.unpack('<7Q',b)
            assert report==p and id_==i and result==affine(i,N)
            assert work.to_bytes(8,'little')==f'PZWORK0{i}'.encode()
            assert yielded.to_bytes(8,'little')==f'PZYIELD{i}'.encode()
            assert n==N and deny==((-38)&MASK)
        else:
            want_v,want_e,want_rip,want_cr2=FAULTS[i]
            assert (vector,error,frip,fcr2)==(want_v,want_e,want_rip,p if want_cr2 is None else want_cr2)
    print(f'PASS scheduler: {switches} exact trace-derived round-robin dispatches, {preempts} hardware preemptions, 6 syscalls, 2 completions, 8 isolated faults, {nmis} user NMI')
    print(f'  worker preemptions={irq[0]}/{irq[1]}, independently exact interrupted-loop affine states={loop_irq[0]}/{loop_irq[1]}; round-robin order={order}')
    print('  PASS all ten terminal 15-GPR records and 5-qword frames match CPU trace, exact faults and restored kernel CR0/CR3/IF; two work/yield/-ENOSYS receipts exact')
