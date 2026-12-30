"""Independent F runtime IPC model and CPU-trace oracle (no generator import)."""
import re
import struct
from collections import Counter,defaultdict

VA=0x8000000000
P=4096
COUNT=10
CONTROL=0x14a000
RECORDS=0x14b000
TASK_REGION=0x150000
TASK_STRIDE=0x6000
IPC=0x18c000
POLICY=0x18d000
QUEUE=0x18e000
AUDIT=0x18f000
MASK=(1<<64)-1
REGS='RAX RBX RCX RDX RSI RDI RBP R8 R9 R10 R11 R12 R13 R14 R15'.split()

def signed(x):return x-2**64 if x&2**63 else x

def trace(g,p):
    result=[]
    source=(g.base/'exceptions.log').read_text(errors='replace')
    for b in re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',source):
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+) pc=([0-9a-fA-F]+) SP=([0-9a-fA-F]+):([0-9a-fA-F]+)',b)
        if not m or int(m[4])!=3:continue
        v,e,sw,cpl,cs,rip,pc,ss,rsp=[int(x,16) for x in m.groups()]
        r={key:int(val,16) for key,val in re.findall(r'\b([A-Z][A-Z0-9]+) *=([0-9A-Fa-f]+)',b)}
        assert cs==0x33 and ss==0x2b and rip==pc==r['RIP'] and rsp==r['RSP']
        assert r['CR0']&8 and not r['CR4']&(1<<16)
        assert r['RFL']&2 and r['RFL']&0x200 and not r['RFL']&0x3000
        assert re.search(r'(?m)^FS =0000 0000000000000000 ',b)
        assert re.search(r'(?m)^GS =0000 0000000000000000 ',b)
        delta=r['CR3']-p-TASK_REGION
        if not 0<=delta<COUNT*TASK_STRIDE:
            app_delta=r['CR3']-p-0x375000
            assert 0<=app_delta<3*0x7000 and app_delta%0x7000==0,(hex(r['CR3']),hex(p))
            continue # application cohort checked independently
        assert delta%TASK_STRIDE==0
        result.append((delta//TASK_STRIDE,v,e,sw,r))
    return result

def words(data,n=None):
    if n is None:n=len(data)//8
    return struct.unpack_from(f'<{n}Q',data)

def scheduler_events(g,p,sections,efi):
    raw=g.memory(p+CONTROL,P)
    magic,active,current,switches,preempts,syscalls,completed,faults,ksp,kflags,denials,initial,yields,cr0,cr3,fs,gs=struct.unpack_from('<8s16Q',raw)
    assert magic==b'PZSCH001' and active==0 and current==MASK
    assert (completed,faults,initial)==(2,8,10)
    assert not any(raw[136:]) and p+0x13000<=ksp<p+0x22000 and ksp%8==0
    assert kflags&2 and not kflags&0x3000 and fs==gs==0 and not cr0&8
    live=g.regs()
    assert live['CR0']==cr0 and live['CR3']==cr3==p+0x123000 and live['R15']==p
    assert live['RFL']&0x600==kflags&0x600
    assert (live['CS'],live['SS'],live['DS'],live['ES'],live['FS'],live['GS'])==(8,16,16,16,0,0)
    records=g.memory(p+RECORDS,0x5000)
    rows=[struct.unpack_from('<32Q',records,i*256) for i in range(COUNT)]
    assert not any(records[COUNT*256:])
    vs,va,rs,off,_=sections['.text']
    code=efi[off:off+min(vs,rs)]
    assert len(code)%P==0 and len(code)>=COUNT*P
    pages=[code[len(code)-COUNT*P+i*P:len(code)-COUNT*P+(i+1)*P] for i in range(COUNT)]
    ready=set(range(COUNT));prev=COUNT-1
    dispatched=Counter();irq=Counter();calls=defaultdict(list);yield_count=Counter()
    terminal={};ipc_calls=[];unknown=0;order=[];nmis=0
    expected_faults={2:(14,5,None,p+0x1b0000),
                     3:(14,6,VA+0xa,VA+0x2ff8),4:(14,7,VA+0xa,VA),
                     5:(14,21,VA+0x1080,VA+0x1080),6:(13,0,VA,0),
                     7:(6,0,VA,0),8:(7,0,VA,0),9:(13,0,VA+13,0)}
    for i,v,e,sw,r in trace(g,p):
        assert ready
        expected=next((prev+n)%COUNT for n in range(1,COUNT+1) if (prev+n)%COUNT in ready)
        assert i==expected,(i,expected,v,order)
        if v==2:
            assert e==sw==0;nmis+=1;continue
        prev=i;order.append(i);dispatched[i]+=1
        if v==0x20:
            assert e==sw==0;irq[i]+=1
        elif v==0x80:
            assert e==0 and sw==1
            pos=r['RIP']-VA
            assert pages[i][pos:pos+2]==bytes.fromhex('cd80')
            op=r['RAX'];calls[i].append(op)
            if op==1:yield_count[i]+=1
            elif op==2:
                assert i<2
                ready.remove(i);terminal[i]=(v,e,r)
            elif 0x10<=op<=0x13:ipc_calls.append((i,r))
            else:unknown+=1
        else:
            assert i in expected_faults and sw==0
            vector,error,rip,cr2=expected_faults[i]
            assert (v,e)==(vector,error)
            if rip is not None:assert r['RIP']==rip
            else:
                # Task2 reads protected display backbuffer with a register-indirect
                # load; verify actual instruction belongs to its RX page.
                assert VA<=r['RIP']<VA+P
                pos=r['RIP']-VA
                assert pages[i][pos:pos+3]==bytes.fromhex('488b00')
                assert r['RAX']==p+0x1b0000
            if i==9:
                assert pages[i][13]==0xec
                port=0x1ce
                assert r['RDX']==port and not r['RFL']&0x3000
                print(f'  PASS actual CPL3 I/O refusal at port {port:#x}, IOPL0; task2 display backbuffer read PF')
            if v==14:assert r['CR2']==cr2
            ready.remove(i);terminal[i]=(v,e,r)
    assert not ready and len(terminal)==COUNT
    assert irq[0]>=1 and irq[1]>=1
    assert (sum(dispatched.values()),sum(irq.values()),sum(map(len,calls.values())),sum(yield_count.values()),unknown)==(switches,preempts,syscalls,yields,denials)
    for i,row in enumerate(rows):
        state,root,ins,prem,numcalls,numyield,vector,error,frip,fcr2=row[:10]
        v,e,r=terminal[i]
        assert (state,root,ins,prem,numcalls,numyield)==(3 if i<2 else 4,p+TASK_REGION+i*TASK_STRIDE,dispatched[i],irq[i],len(calls[i]),yield_count[i])
        assert row[10:25]==tuple(r[k] for k in REGS),(i,row,r)
        srip,cs,rf,rsp,ss=row[25:30]
        assert (srip,cs,rsp,ss)==(r['RIP']+2*(i<2),0x33,r['RSP'],0x2b)
        assert rf==(r['RFL'] if i<2 else r['RFL']|0x10000)
        assert row[30:]==(0,0)
        if i<2:assert (vector,error,frip,fcr2)==(0,0,0,0)
        else:assert (vector,error,frip,fcr2)==(v,e,r['RIP'],r['CR2'] if v==14 else 0)
    print(f'PASS F scheduler trace: {switches} ordered dispatches, {preempts} preemptions ({irq[0]}/{irq[1]} workers), {syscalls} syscalls ({len(ipc_calls)} IPC), {nmis} user NMI; 10 exact terminal frames and full GPRs')
    return ipc_calls

class Endpoint:
    def __init__(self,rights):
        self.epoch=1
        self.rights=[rights.get(i,0) for i in range(COUNT)]
        self.head=self.count=self.sent=self.received=self.purged=0
        self.next_seq=1
        self.slots=[(0,0,0,0)]*4
    def enqueue(self,subject,payload):
        assert self.count<4
        self.slots[(self.head+self.count)%4]=(subject,payload,self.next_seq,self.epoch)
        seq=self.next_seq
        self.next_seq+=1;self.count+=1;self.sent+=1
        return seq
    def dequeue(self):
        assert self.count
        sender,payload,seq,epoch=self.slots[self.head]
        assert epoch==self.epoch
        self.slots[self.head]=(0,0,0,0)
        self.head=(self.head+1)%4;self.count-=1;self.received+=1
        return payload,sender,seq
    def revoke(self,target):
        assert self.rights[target] and self.epoch<0xffffffff
        self.rights[target]=0
        self.epoch+=1;self.purged+=self.count
        self.head=self.count=0
        self.slots=[(0,0,0,0)]*4

def model(ep,subject,r):
    op,operand,arg,claim=r['RAX'],r['RBX'],r['RDX'],r['RSI']
    outputs=(arg,claim,r['RDI'])
    before=after=0
    result=-22
    if op==0x10:
        e=operand
        if e<2:
            item=ep[e];before=after=item.epoch
            result=(item.epoch<<32)|e if item.rights[subject] else -13
    else:
        e=operand&0xffffffff;epoch=operand>>32
        if e<2 and epoch:
            item=ep[e];before=after=item.epoch
            if epoch!=item.epoch:result=-116
            elif not item.rights[subject]&(1<<(op-0x11)):result=-13
            elif op==0x11:
                if item.count==4:result=-11
                else:item.enqueue(subject,arg);result=0
            elif op==0x12:
                if item.count==0:result=-11
                else:outputs=item.dequeue();result=0
            elif op==0x13:
                if arg>=COUNT or arg==subject:result=-22
                elif not item.rights[arg]:result=-13
                else:item.revoke(arg);after=item.epoch;result=0
            else:raise AssertionError(op)
    return (subject,op,operand,arg,claim,result&MASK,*outputs,before,after)

def check(g,p,base,sections,efi):
    calls=scheduler_events(g,p,sections,efi)
    ep=[Endpoint({0:6,1:1}),Endpoint({0:2,1:1})]
    control=g.memory(p+IPC,P)
    magic,audit_count,overflow=struct.unpack_from('<8sQQ',control)
    assert magic==b'PZIPC001' and audit_count==len(calls)<=128 and overflow==0
    assert not any(control[24:])
    audit=g.memory(p+AUDIT,128*96)
    actual=[struct.unpack_from('<12Q',audit,i*96) for i in range(audit_count)]
    assert not any(audit[audit_count*96:])
    for i,((subject,r),observed) in enumerate(zip(calls,actual),1):
        expected=(i,*model(ep,subject,r))
        assert observed==expected,(i,'observed',observed,'expected',expected)
    policy=g.memory(p+POLICY,P);queues=g.memory(p+QUEUE,P)
    for e,item in enumerate(ep):
        assert struct.unpack_from('<11Q',policy,e*0x80)==(item.epoch,*item.rights)
        assert not any(policy[e*0x80+0x58:(e+1)*0x80])
        qi=e*0x100
        expected=(item.head,item.count,item.next_seq,item.sent,item.received,item.purged,0,0)
        assert struct.unpack_from('<8Q',queues,qi)==expected,(e,struct.unpack_from('<8Q',queues,qi),expected)
        for i,slot in enumerate(item.slots):
            assert struct.unpack_from('<4Q',queues,qi+0x40+i*32)==slot
        assert not any(queues[qi+0xc0:qi+0x100])
    assert not any(policy[0x100:]) and not any(queues[0x200:])
    assert ep[0].epoch==2 and ep[0].rights[1]==0 and ep[0].purged>0 and ep[0].head==0
    assert ep[1].epoch==1 and ep[1].rights[1]==1 and ep[1].head==2
    accepted_sends=[a for a in actual if a[2]==0x11 and signed(a[6])>=0]
    received=[a for a in actual if a[2]==0x12 and a[6]==0]
    assert any(a[5]!=a[1] and any(b[8]==a[1] and b[7]==a[4] and b[3]==a[3] for b in received) for a in accepted_sends)
    errors=Counter(signed(a[6]) for a in actual if signed(a[6])<0)
    for wanted in (-22,-13,-116,-11):assert errors[wanted]>0,(wanted,errors)
    assert any(a[1]==2 and a[2] in range(0x10,0x14) and signed(a[6])==-13 for a in actual)
    assert any(a[1]==0 and a[2]==0x13 and a[3]==(1<<32) and a[4]==1 and a[6]==0 and a[10:]==(1,2) for a in actual)
    assert any(a[1]==1 and a[2]==0x11 and a[3]==(1<<32) and signed(a[6])==-116 and a[10:]==(2,2) for a in actual)
    assert any(a[1]==1 and a[2]==0x11 and a[3]==(2<<32) and signed(a[6])==-13 and a[10:]==(2,2) for a in actual)
    assert any(a[1]==1 and a[2]==0x11 and a[3]==((1<<32)|1) and a[6]==0 for a in actual)
    assert {a[4] for a in actual if a[1]==0 and a[2]==0x13 and signed(a[6])==-22}=={0,10}
    assert any(a[1]==0 and a[2]==0x13 and a[3]==(2<<32) and a[4]==1 and signed(a[6])==-13 for a in actual)
    assert all(any(a[1]==1 and a[2]==op and a[3]==((1<<32)|1) and signed(a[6])==-13 for a in actual) for op in (0x12,0x13))
    assert (ep[0].sent,ep[0].received,ep[0].purged,ep[0].count,ep[0].next_seq)==(4,2,2,0,5)
    assert (ep[1].sent,ep[1].received,ep[1].purged,ep[1].count,ep[1].next_seq)==(2,2,0,0,3)
    for i in range(3):
        data=g.memory(p+TASK_REGION+i*TASK_STRIDE+0x4000,32)
        assert data[24:32]==f'PZIPC{i}OK'.encode(),(i,data)
    print(f'PASS IPC: {audit_count} native audit records match independent endpoint/epoch/FIFO model and actual CPL3 inputs; errors={dict(errors)}')
    print(f'  exact ep0 epoch={ep[0].epoch} send={ep[0].sent} recv={ep[0].received} purge={ep[0].purged}; ep1 epoch={ep[1].epoch} send={ep[1].sent} recv={ep[1].received}; trusted sender despite forged claim, revocation and survivor verified')
    print('  PASS all policy rights, counters, queue heads, sequence numbers, slots, audit bytes, and three user validation receipts')
