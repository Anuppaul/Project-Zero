"""Independent external exception/IST verification for R31-D QEMU runs."""
import re, struct, time, contextlib

P=4096
MASK=(1<<64)-1
ADDR=0x000ffffffffff000
DIAG=0x134000
IST1=0x13f000
IST2=0x144000
IST3=0x149000
EXPECTED=(0,3,6,13,14)


def qword(b,off=0):
    return struct.unpack_from('<Q',b,off)[0]


def dword(b,off=0):
    return struct.unpack_from('<I',b,off)[0]


def image_text(efi):
    pe=dword(efi,60)
    opt=pe+24
    assert efi[pe:pe+4]==b'PE\0\0'
    st=opt+struct.unpack_from('<H',efi,pe+20)[0]
    vs,va,rs,ro=struct.unpack_from('<4I',efi,st+8)
    assert efi[st:st+8]==b'.text\0\0\0'
    return qword(efi,opt+24),va,efi[ro:ro+min(vs,rs)]


def cpu_events(g,cr3):
    """Independent QEMU TCG events, not guest-written diagnostics."""
    trace=(g.base/'exceptions.log').read_text(errors='replace')
    blocks=re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',trace)
    out=[]
    for block in blocks:
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+) IP=([0-9a-fA-F]+):([0-9a-fA-F]+)',block)
        if not m:
            continue
        r=re.search(r'CR0=([0-9a-fA-F]+) CR2=([0-9a-fA-F]+) CR3=([0-9a-fA-F]+) CR4=([0-9a-fA-F]+)',block)
        if not r or int(r[3],16)!=cr3:
            continue
        v,e,i,cpl,cs,rip=m.groups()
        if int(v,16)>=32:
            continue
        assert int(cpl)==0
        assert int(r[1],16)&0x80010001==0x80010001
        out.append((int(v,16),int(e,16),int(r[2],16),int(rip,16),int(i)))
    return out


def probe_rips(efi,base):
    _,va,code=image_text(efi)
    targets=[]
    for v,opcode in zip(EXPECTED,(b'\xf7\xf2',b'\xcc',b'\x0f\x0b',b'\x48\x8b\x00',b'\x48\x8b\x00')):
        sig=bytes.fromhex('49c74008')+struct.pack('<I',v)+bytes.fromhex('49c7401000000000 488d05')
        assert code.count(sig)==1
        pos=code.index(sig)+len(sig)
        target=pos+4+struct.unpack_from('<i',code,pos)[0]
        check=target-1 if v==3 else target
        assert code[check:check+len(opcode)]==opcode
        assert code[check+len(opcode)]==0xe9
        targets.append(base+va+target)
    assert len(set(targets))==5 and sorted(targets)==targets
    return targets


def predecessor_oracle(g,p,base,efi):
    _,va,code=image_text(efi)
    pe=dword(efi,60)
    opt=pe+24
    st=opt+struct.unpack_from('<H',efi,pe+20)[0]
    assert efi[st+40:st+48]==b'.rdata\0\0'
    entry=base+dword(efi,opt+16)
    ro=base+dword(efi,st+40+12)
    frame=qword(g.memory(p+0x130110,8))
    arena=0x100000000
    matrix=[
        (arena,17,'fetch'),
        (arena,3,'write'),
        (arena,3,'write'),
        (arena,17,'fetch'),
        (arena+511*P,0,'read'),
        (p+0x12000,0,'read'),
        (p+0x22000,0,'read'),
        (0,0,'read'),
        (entry,3,'write'),
        (ro,3,'write'),
        (p+0x12f000,3,'write'),
        (frame,0,'read'),
    ]
    setup=re.compile(rb'\x48\x8d\x0d(.{4})\x49\x89\x4e\x40\x48\x8d\x0d(.{4})\x49\x89\x4e\x48\x49\xff\x46\x20',re.S)
    insns=[]
    for m in setup.finditer(code):
        pos=m.end()
        assert m.start()+7+struct.unpack('<i',m[1])[0]==pos
        assert m.start()+18+struct.unpack('<i',m[2])[0]==pos+8
        assert code[pos:pos+3] in (b'\xc6\x00\x90',b'\x48\x8b\x00')
        assert code[pos+3]==0xe9
        insns.append((base+va+pos,code[pos:pos+3]))
    assert len(insns)==10
    oracle=[]
    it=iter(insns)
    for addr,error,kind in matrix:
        if kind=='fetch':
            rip=addr
        else:
            rip,opcode=next(it)
            assert opcode==({'write':b'\xc6\x00\x90','read':b'\x48\x8b\x00'}[kind])
        oracle.append((addr,error,rip))
    assert next(it,None) is None
    return oracle

def verify(g,p,base,efi):
    """Stopped ready VM: exact 5 hardware records and TCG trace."""
    d=g.memory(p+DIAG,0x100)
    assert d[:8]==b'PZEXC004'
    assert (qword(d,40),qword(d,56),qword(d,72))==(0,5,0)
    rows=list(struct.iter_unpack('<9Q',g.memory(p+DIAG+0x200,5*72)))
    assert len(rows)==5
    rips=probe_rips(efi,base)
    cpu=[x for x in cpu_events(g,g.regs()['CR3']) if x[0]!=2]
    assert len(cpu)==17,('expected 12 R31-C PF + 5 R31-D exceptions',cpu)
    old=list(struct.iter_unpack('<3Q',g.memory(p+0x130200,12*24)))
    assert old==predecessor_oracle(g,p,base,efi)
    assert cpu[:12]==[(14,e,c2,rip,0) for c2,e,rip in old]
    cpu=cpu[-5:]
    oldrsp=rows[0][4]
    assert p+0x13000<=oldrsp<p+0x22000
    for index,(row,actual,vec,rip) in enumerate(zip(rows,cpu,EXPECTED,rips)):
        v,e,cr2,saved_rip,rsp,frame,cs,ss,flags=row
        assert (v,e,saved_rip,rsp,frame,cs,ss)==(vec,0,rip,oldrsp,p+IST1-56,8,16),row
        assert not flags&0x600 and flags&2
        if vec==14:
            assert cr2==p+0x12000
        assert actual[:3]==(vec,0,cr2),(row,actual)
        # QEMU reports the trigger INT3 instruction while hardware saves
        # the following instruction in its trap frame.
        assert actual[3]==rip-(vec==3),(row,actual)
        assert actual[4]==(vec==3),(row,actual)
        print(f'    actual exception {index+1}: vector={v} err={e:#x} CR2={cr2:#x} saved RIP={rip:#x} old RSP={rsp:#x} IST1 frame={frame:#x}')
    assert struct.unpack_from('<9Q',d,80)==rows[-1]
    assert struct.unpack_from('<5Q',d,8)==(14,0,rips[-1],p+0x12000,0)
    assert qword(d,48)==oldrsp
    print('  PASS exactly five controlled exception frames, independent TCG trace and IST1 switch; inherited 12 R31-C events verified')


def nmi_test(g,p,base,efi):
    """Stopped ready VM -> actual asynchronous NMI -> stopped ready VM."""
    d=g.memory(p+DIAG,0x100)
    before=qword(d,64)
    records=g.memory(p+DIAG+0x200,360)
    cr3=g.regs()['CR3']
    count=len([r for r in cpu_events(g,cr3) if r[0]==2])
    g.qmp('cont')
    g.qmp('inject-nmi')
    until=time.monotonic()+3
    while qword(g.memory(p+DIAG+64,8))==before:
        assert time.monotonic()<until,'NMI timeout'
        time.sleep(.005)
    g.qmp('stop')
    n=g.memory(p+DIAG,0x100)
    assert qword(n,64)==before+1
    assert n[:64]==d[:64] and n[72:152]==d[72:152]
    assert g.memory(p+DIAG+0x200,360)==records
    frame,rsp,rip,cs,flags,ss=struct.unpack_from('<6Q',n,152)
    _,va,code=image_text(efi)
    assert frame==p+IST3-56 and base+va<=rip<base+va+len(code)
    assert p+0x13000<=rsp<=p+0x22000 and cs==8 and ss in (0,16) and flags&2
    events=[r for r in cpu_events(g,cr3) if r[0]==2]
    assert len(events)==count+1 and events[-1][1]==0 and events[-1][3]==rip
    assert g.regs()['CR3']==cr3 and g.log.stat().st_size==32
    print(f'  PASS injected hardware NMI vector 2, actual TCG RIP={rip:#x}, IST3 frame={frame:#x}, old RSP={rsp:#x}; controlled state preserved')


def hardware_breakpoint(g,pc):
    assert 'qXfer:features:read+' in g.remote('qSupported')
    assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
    assert g.remote('?').startswith('T05')
    assert g.remote(f'Z1,{pc:x},1')=='OK'
    assert g.remote('c').startswith('T05')
    assert g.remote(f'z1,{pc:x},1')=='OK'
    assert g.regs()['RIP']==pc


def reg_write(g,number,value,width=8):
    assert g.remote(f'P{number:x}='+value.to_bytes(width,'little').hex())=='OK'


def leaf_address(g,address):
    table=g.regs()['CR3']&ADDR
    for level in (4,3,2,1):
        ent_addr=table+((address>>(12+9*(level-1)))&511)*8
        ent=qword(g.memory(ent_addr,8))
        assert ent&1 and not ent&128
        if level==1:
            return ent_addr,ent
        table=ent&ADDR
    raise AssertionError('unreachable')


def inject_terminal(g,efi,mode,poll_signature):
    base,va,code=image_text(efi)
    sig=bytes.fromhex(poll_signature)
    assert code.count(sig)==1
    hardware_breakpoint(g,base+va+code.index(sig))
    marker=g.log.read_bytes()
    assert len(marker)==32 and marker[:8]==b'PZLIVE02'
    _,p,st,entry=struct.unpack('<8s3Q',marker)
    verify(g,p,base,efi)
    cr3=g.regs()['CR3']
    before=len(cpu_events(g,cr3))
    guard=p+0x12000
    target=guard
    fault_rip=guard
    page_before=None
    # External debugger injects RIP only for unarmed PF. Disable IF on both
    # test guests to isolate the synchronous failure (no code edits).
    reg_write(g,17,g.regs()['RFL']&~0x200,4)
    assert not g.regs()['RFL']&0x200
    if mode=='df':
        # Actual DF by inducing a second #PF while the CPU is delivering
        # the initial PF. Remove IST1's top page, then execute an existing
        # kernel INVLPG instruction with GDB single-step to discard TLB.
        stackpage=p+IST1-P
        addr,old=leaf_address(g,stackpage)
        assert old&ADDR==stackpage
        assert g.remote(f'M{addr:x},8:0000000000000000')=='OK'
        assert qword(g.memory(addr,8))==0
        invlpg=base+va+code.index(bytes.fromhex('0f013f'))
        reg_write(g,5,stackpage)
        reg_write(g,16,invlpg)
        assert g.remote('s').startswith('T05')
        assert g.regs()['RIP']==invlpg+3
        print(f'  external DF fault injection: IST1 leaf {addr:#x} cleared, INVLPG({stackpage:#x}) executed; no guest code changed')
    if mode in ('gdt','idt'):
        target=p+({'gdt':0x131000,'idt':0x132000}[mode])
        page_before=g.memory(target,P)
        _,ent=leaf_address(g,target)
        assert ent&ADDR==target and not ent&2 and ent&(1<<63)
        # Reuse a real existing protected-write instruction from C's
        # exact literal diagnostic setup, not a fabricated or patched opcode.
        insns=list(re.finditer(rb'\x48\x8d\x0d.{4}\x49\x89\x4e\x40\x48\x8d\x0d.{4}\x49\x89\x4e\x48\x49\xff\x46\x20\xc6\x00\x90',code,re.S))
        assert insns
        fault_rip=base+va+insns[0].end()-3
        assert g.memory(fault_rip,3)==bytes.fromhex('c60090')
        reg_write(g,0,target)
        assert g.regs()['RAX']==target
    reg_write(g,16,fault_rip)
    assert g.regs()['RIP']==fault_rip
    g.remote('c',run=True)
    deadline=time.monotonic()+5
    while g.log.stat().st_size<64:
        assert time.monotonic()<deadline and g.proc.poll() is None,('terminal marker not reached',g.log.read_bytes())
        time.sleep(.005)
    time.sleep(.01)
    g.qmp('stop')
    trace=g.log.read_bytes()
    assert len(trace)==64 and trace[:32]==marker
    assert struct.unpack_from('<8s3Q',trace,32)==(b'PZFAIL02',0x8000000000000015,1,p)
    d=g.memory(p+DIAG,0x100)
    assert (qword(d,40),qword(d,56),qword(d,72))==(0,5,1)
    v,e,cr2,rip,rsp,frame,cs,ss,flags=struct.unpack_from('<9Q',d,80)
    assert g.regs()['HLT']==1 and g.regs()['CR3']==cr3
    assert qword(g.memory(p,136),128)==MASK
    tail=cpu_events(g,cr3)[before:]
    if mode=='df':
        assert (v,e,frame)==(8,0,p+IST2-56),(v,e,frame)
        assert tail[-1][:2]==(8,0) and tail[0][:2]==(14,16),tail
        assert stackpage<=cr2<p+IST1,(hex(cr2),tail)
        print(f'  PASS real double fault vector8 error0 IST2 frame={frame:#x}, CR2={cr2:#x}, trace={tail}; CPU fail-stop')
    else:
        err=16 if mode=='pf' else 3
        assert (v,e,cr2,rip,frame)==(14,err,target,fault_rip,p+IST1-56)
        assert tail==[(14,err,target,fault_rip,0)],tail
        if page_before is not None:
            assert g.memory(target,P)==page_before
            _,ent=leaf_address(g,target)
            assert not ent&2 and ent&(1<<63)
            print(f'  PASS actual write to sealed {mode.upper()}: #PF error3 CR2={target:#x}, RIP={fault_rip:#x}, IST1 frame={frame:#x}; entire 4KiB unchanged, CPU fail-stop')
        else:
            print(f'  PASS unarmed actual page fault vector14 error16 CR2/RIP={guard:#x} IST1 frame={frame:#x}; CPU fail-stop')


def negative_tests(Guest,efi,poll_signature='49ff87a0000000 f390'):
    for mode in ('pf','df','gdt','idt'):
        with contextlib.closing(Guest(256,True)) as g:
            inject_terminal(g,efi,mode,poll_signature)
