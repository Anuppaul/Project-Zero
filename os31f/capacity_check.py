"""Live audit-capacity negative test, unchanged R31-F EFI and guest code.

Uses hardware execution breakpoints and test-only GDB register inputs to
replay the existing user INT80 instruction. No guest memory/code writes.
The 129th attempted action is a real authorized admin revoke; it must fail
before changing policy, queue, or audit, and boot readiness must fail closed.
"""
import contextlib,struct,time
import vm_check as v
import ipc_check as oracle

P=4096;VA=0x8000000000;CTL=0x18c000
MASK=(1<<64)-1


def setreg(g,num,val):
    assert g.remote(f'P{num:x}='+struct.pack('<Q',val&MASK).hex())=='OK'


def check():
    v.initialize()
    c=v.c;_,_,_,s=v.pe()
    base=c.u64(c.EFI,c.u32(c.EFI,60)+48);p=base+s['.data'][1]
    vs,_,_,ro,_=s['.text'];user0=c.EFI[ro+vs-10*P:ro+vs-9*P]
    ip=VA+user0.index(b'\xcd\x80');ret=ip+2
    root=p+0x150000
    with contextlib.closing(c.Guest(256,True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        def return0():
            while True:
                r=v.breakpoint(g,ret)
                assert r['CPL']==3
                if r['CR3']==root:return r
                # A different task can share this virtual return address.
                # Step its current instruction without editing its state.
                assert g.remote('s').startswith('T05')
        r=return0();assert r['RAX']==1<<32
        def inject(op,operand,arg,claim,tag):
            for num,val in ((0,op),(1,operand),(3,arg),(4,claim),(5,tag),(16,ip)):
                setreg(g,num,val)
            return return0()
        iterations=0;t0=time.perf_counter()
        while True:
            magic,count,overflow=struct.unpack('<8sQQ',g.memory(p+CTL,24))
            assert magic==b'PZIPC001' and 0<count<=128 and overflow==0,(count,overflow)
            if count==128:break
            tag=0x4341500000000000|iterations
            r=inject(0x10,0,0,1,tag)
            assert r['RAX']==1<<32 and r['RDX']==0 and r['RSI']==1 and r['RDI']==tag
            iterations+=1;assert iterations<=128
        elapsed=time.perf_counter()-t0
        before=g.memory(p+CTL,0x6000)
        # Validate the full committed prefix and exact policy/FIFO state
        # against the independent replay model, not runtime-reported totals.
        ep=[oracle.Endpoint({0:6,1:1}),oracle.Endpoint({0:2,1:1})]
        def calls():
            return [(subject,r) for subject,vec,err,sw,r in oracle.trace(g,p)
                    if vec==0x80 and 0x10<=r['RAX']<=0x13 and err==0 and sw==1]
        actual_calls=calls()
        assert len(actual_calls)==128,len(actual_calls)
        replay_tags=[]
        for i in range(128):
            e=struct.unpack_from('<12Q',before,0x3000+96*i)
            n,subject,op,operand,arg,claim,result,rdx,rsi,rdi,eb,ea=e
            assert n==i+1 and subject<10
            actual_subject,registers=actual_calls[i]
            assert subject==actual_subject
            at=registers['RIP']-VA
            code_off=ro+vs-(10-subject)*P
            assert c.EFI[code_off+at:code_off+at+2]==b'\xcd\x80'
            expected=oracle.model(ep,actual_subject,registers)
            assert e[1:]==expected,(i,e,expected)
            if rdi>>24==0x4341500000000000>>24:
                assert (subject,op,operand,arg,claim,result,rdx,rsi,eb,ea)==(0,0x10,0,0,1,1<<32,0,1,1,1)
                replay_tags.append(rdi)
        assert replay_tags==[0x4341500000000000|i for i in range(iterations)]
        policy=bytearray(P);queue=bytearray(P)
        for i,x in enumerate(ep):
            struct.pack_into('<11Q',policy,i*0x80,x.epoch,*x.rights)
            struct.pack_into('<6Q',queue,i*0x100,x.head,x.count,x.next_seq,x.sent,x.received,x.purged)
            for k,msg in enumerate(x.slots):struct.pack_into('<4Q',queue,i*0x100+0x40+32*k,*msg)
        assert before[P:2*P]==policy and before[2*P:3*P]==queue
        assert ep[0].epoch==1 and ep[0].rights[0]&4 and ep[0].rights[1]!=0 and ep[0].count==4
        r=inject(0x13,1<<32,1,1,0x123456789abcdef0)
        assert r['RAX']==(-28&MASK) and r['RDX']==1 and r['RSI']==1 and r['RDI']==0x123456789abcdef0
        calls129=calls()
        assert len(calls129)==129 and calls129[:128]==actual_calls
        actual_subject,registers=calls129[-1]
        assert actual_subject==0 and tuple(registers[key] for key in ('RAX','RBX','RDX','RSI','RDI','RIP'))==(0x13,1<<32,1,1,0x123456789abcdef0,ip)
        after=g.memory(p+CTL,0x6000);expected=bytearray(before);struct.pack_into('<Q',expected,16,1)
        assert after==expected,'overflow modified state other than sticky flag'
        g.remote('c',run=True)
        marker=g.wait();assert struct.unpack('<8sQQQ',marker)==(b'PZFAIL02',0x8000000000000015,1,p)
        time.sleep(.02);g.qmp('stop')
        assert g.regs()['HLT']==1 and g.regs()['CR3']==p+c.PML4
        assert g.memory(p+CTL,0x6000)==after
        print(f'PASS actual QEMU audit capacity: 128 records independently replayed from CPU trace; 129 actual IPC INT80 entries; {iterations} debugger-driven Ring3 OPEN calls in {elapsed:.3f} s; authorized revoke at exhaustion -> -28, only overflow flag changed; native ready refused, CPU halted')

if __name__=='__main__':check()
