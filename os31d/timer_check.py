"""Independent QEMU PIC/PIT device-state and IRQ-injection oracle.

Runs the production EFI/image, unmodified on disk. Qtest uses local FIFOs
and drives virtual PIC input pins while CPU execution is stopped. No guest
diagnostic is forged. At the very end, a volatile guest text patch supplies a
software INT 27h stimulus for the absent-ISR branch (not hardware spurious 7).
No compiler, assembler, or generator module is used by this test.
"""
from pathlib import Path
import contextlib
import gzip
import importlib.util
import os
import re
import struct
import subprocess
import time
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
DIAG=0x134100
REGS='rax rcx rdx rbx rsp rbp rsi rdi r8 r9 r10 r11 r12 r13 r14 r15'.upper().split()
FIELDS='magic ticks cycles ns rem irq unexpected spur7 spur15 master slave apic after flags begin end mask'.split()

class DeviceGuest(c.Guest):
    def __init__(self,ram):
        fd=[]
        real=subprocess.Popen
        def launch(args,**kw):
            fd.extend(c.channel(str(kw['cwd']/'qtest')))
            return real(args+['-qtest','pipe:qtest','-qtest-log','none'],**kw)
        try:
            with patch.object(subprocess,'Popen',launch):
                super().__init__(ram,False)
        except BaseException:
            for x in fd:os.close(x)
            raise
        self.qt,self.qr=fd
        self.fds.extend(fd)

    def qtest(self,cmd):
        data=(cmd+'\n').encode()
        assert os.write(self.qt,data)==len(data)
        answer=bytearray()
        while (ch:=c.readn(self.qr,1))!=b'\n':answer.extend(ch)
        parts=answer.decode().split()
        assert parts[0]=='OK',(cmd,answer)
        return int(parts[1],0) if len(parts)==2 else None

    def hmp(self,cmd):
        return self.qmp('human-monitor-command',**{'command-line':cmd})

    def ports(self,master,slave):
        self.qtest(f'outb 0x21 {master:#x}')
        self.qtest(f'outb 0xa1 {slave:#x}')

    def inject(self,path,pin):
        for level in (0,1,0):
            self.qtest(f'set_irq_in {path} unnamed-gpio-in {pin} {level}')

def state(g,p):
    d=dict(zip(FIELDS,struct.unpack('<8s16Q',g.memory(p+DIAG,136))))
    assert d['magic']==b'PZTMR001'
    assert d['ticks']==d['irq'] and d['cycles']==11932*d['ticks']
    assert divmod(d['cycles']*10**9,1193182)==(d['ns'],d['rem'])
    assert d['flags']==7 and d['end']-d['begin']==8 and d['ticks']>=d['end']
    assert d['apic']&0x800 and d['after']==d['apic']&~0x800
    return d

def pic(g):
    raw=g.qmp('human-monitor-command',**{'command-line':'info pic'})
    result=[]
    for idx in (0,1):
        m=re.search(rf'(?m)^pic{idx}: irr=([0-9a-f]+) imr=([0-9a-f]+) isr=([0-9a-f]+) hprio=(\d+) irq_base=([0-9a-f]+) rr_sel=(\d+) elcr=([0-9a-f]+) fnm=(\d+)',raw)
        assert m,raw
        irr,imr,isr,hprio,base,rr_sel,elcr,fnm=map(lambda x:int(x,16),m.groups())
        assert hprio==rr_sel==elcr==fnm==0
        assert base==(0x20+idx*8)
        result.append((irr,imr,isr))
    return result

def pause(g,p,text):
    for _ in range(60):
        g.qmp('stop')
        r=g.regs()
        if r['RSP']==p+0x22000 and text[0]<=r['RIP']<text[1]:
            assert r['R15']==p and r['CR3']==p+0x123000 and r['RFL']&0x600==0x200
            return r
        g.qmp('cont');time.sleep(.005)
    raise AssertionError(('not in resident poll',r))

def advance(g,p,text):
    g.qmp('cont');time.sleep(.05)
    return pause(g,p,text)

def delta(old,new,*,unexpected=0,spur7=0,spur15=0,extra_master=0,slave=0,mask=0):
    assert new['ticks']>old['ticks']
    for field,n in (('unexpected',unexpected),('spur7',spur7),('spur15',spur15),
                    ('master',new['ticks']-old['ticks']+extra_master),('slave',slave)):
        assert new[field]-old[field]==n,(field,old,new)
    assert new['mask']==old['mask']|mask

def trace(g,p):
    raw=(g.base/'exceptions.log').read_text(errors='replace')
    rows=[]
    for b in re.split(r'(?m)(?=^\s*\d+: v=[0-9a-fA-F]{2} e=)',raw):
        m=re.match(r'^\s*\d+: v=([0-9a-fA-F]+) e=([0-9a-fA-F]+) i=(\d+) cpl=(\d+)',b)
        cr3=re.search(r' CR3=([0-9a-fA-F]+)',b)
        if m and cr3 and int(cr3[1],16)==p+0x123000:
            v,e,i,cpl=int(m[1],16),int(m[2],16),int(m[3]),int(m[4])
            if v in (0x20,0x27,0x2f):
                assert e==cpl==0
                rows.append((v,i))
    return rows

def text_range(entry):
    raw=c.EFI
    pe=c.u32(raw,60);opt=pe+24
    image=entry-c.u32(raw,opt+16)
    name,vs,va=struct.unpack_from('<8sII',raw,opt+240)
    assert name==b'.text\0\0\0'
    return (image+va,image+va+vs)

def run(ram):
    with contextlib.closing(DeviceGuest(ram)) as g:
        magic,p,_,entry=struct.unpack('<8sQQQ',g.wait())
        assert magic==b'PZLIVE02'
        text=text_range(entry)
        pause(g,p,text)
        initial=state(g,p)
        assert initial['unexpected']==initial['spur7']==initial['spur15']==initial['slave']==initial['mask']==0
        assert initial['master']==initial['ticks']
        assert [row[1:] for row in pic(g)]==[(0xfe,0),(0xff,0)]
        assert 'APIC disabled' in g.hmp('info lapic')
        assert g.qtest('inb 0x21')==0xfe and g.qtest('inb 0xa1')==0xff
        # 8254 readback: latch counter0 status only (11100010), then
        # its count (00000000). Observe access mode, mode2, binary, and
        # completed reload. OUT pin is instantaneous, not fixed.
        g.qtest('outb 0x43 0xe2')
        status=g.qtest('inb 0x40')
        assert status&0x7f==0x34,hex(status)
        g.qtest('outb 0x43 0')
        count=g.qtest('inb 0x40')|(g.qtest('inb 0x40')<<8)
        assert 0<count<=11932,count
        print(f'PASS {ram}MiB live PIC bases 20/28 masks FE/FF ISR clear; LAPIC disabled; PIT status={status:#04x} count={count}')
        # Discover PIC devices from QOM enumeration, in creation order
        # (master/slave in the standard q35 topology).
        devices=re.findall(r'(?m)^    (/device\[\d+\]) \(isa-i8259\)',g.hmp('info qom-tree'))
        assert len(devices)==2
        master,slave=['/machine/unattached'+x for x in devices]

        # Genuine guest interrupt delivery from virtual master pin7.
        g.ports(0x7e,0xff);g.inject(master,7)
        assert pic(g)[0]==(0x80,0x7e,0) or pic(g)[0]==(0x81,0x7e,0)
        advance(g,p,text);s=state(g,p)
        delta(initial,s,unexpected=1,extra_master=1,mask=1<<7)
        assert [row[1:] for row in pic(g)]==[(0xfe,0),(0xff,0)]
        print('PASS device-driven IRQ7, real ISR; masked line and exactly one master EOI')

        # Genuine cascaded IRQ15: master cascade input must be unmasked.
        g.ports(0xfa,0x7f);g.inject(slave,7)
        before=pic(g)
        assert before[0][0]&4 and before[1]==(0x80,0x7f,0),before
        advance(g,p,text);s2=state(g,p)
        delta(s,s2,unexpected=1,extra_master=1,slave=1,mask=1<<15)
        assert [row[1:] for row in pic(g)]==[(0xfa,0),(0xff,0)]
        print('PASS device-driven cascaded IRQ15, real ISR; masked line, one slave and one master EOI')

        # A latched master IRQ2 edge survives masking the slave request.
        # Master sees cascade pending; slave has no eligible input, so
        # its hardware acknowledge returns spurious vector 2fh without ISR7.
        g.ports(0xfa,0x7f);g.inject(slave,7);g.qtest('outb 0xa1 0xff')
        before=pic(g)
        assert before[0][0]&4 and before[1]==(0x80,0xff,0),before
        advance(g,p,text);s3=state(g,p)
        delta(s2,s3,spur15=1,extra_master=1)
        assert [row[1:] for row in pic(g)]==[(0xfa,0),(0xff,0)]
        g.ports(0xfe,0xff)
        counts=trace(g,p)
        assert counts.count((0x20,0))==s3['ticks']
        assert counts.count((0x27,0))==1 and counts.count((0x2f,0))==2
        print('PASS hardware spurious IRQ15 by withdrawn slave eligibility; master EOI only; interrupt trace confirms hardware vectors')

        # Master spurious is a CPU INTR withdrawal race which qtest
        # serial injection with CPU stopped does not deterministically
        # induce. Explicitly test only the absent-ISR software vector.
        # Patch volatile guest RAM (never disk); handler/IDT unchanged.
        r=pause(g,p,text);rip=r['RIP']
        orig=g.memory(rip,4)
        assert orig!=bytes.fromhex('cd27ebfe')
        assert not pic(g)[0][2]&0x80
        g.qtest(f'write {rip:#x} 4 0xcd27ebfe')
        assert g.memory(rip,4)==bytes.fromhex('cd27ebfe')
        advance(g,p,text);s4=state(g,p);r2=g.regs()
        assert r2['RIP']==rip+2
        assert all(r2[x]==r[x] for x in REGS), (r,r2)
        delta(s3,s4,spur7=1)
        assert [row[1:] for row in pic(g)]==[(0xfe,0),(0xff,0)]
        counts=trace(g,p)
        assert counts.count((0x20,0))==s4['ticks']
        assert counts.count((0x27,1))==1 and counts.count((0x27,0))==1
        assert counts.count((0x2f,0))==2
        print('PASS SOFTWARE INT 27h only, absent ISR7; no EOI, all GPRs restored; true master spurious edge race not claimed')
        print(f'PASS final {s4["ticks"]} IRQ0, ns={s4["ns"]}, {s4["unexpected"]} real unexpected IRQ, {s4["spur15"]} hardware spurious15, {s4["spur7"]} software spur7 path')

def api_check():
    """Execute read/disable entrypoints from production image without code edits."""
    efi=c.EFI
    pe=c.u32(efi,60);opt=pe+24
    base=c.u64(efi,opt+24)
    vsize,va,rsize,raw=struct.unpack_from('<IIII',efi,opt+248)
    code=efi[raw:raw+min(rsize,vsize)]
    def entry(before,after):
        pattern=re.escape(bytes.fromhex(before))+b'.{4}'+re.escape(bytes.fromhex(after))
        matches=list(re.finditer(pattern,code,re.S))
        assert len(matches)==1,(before,after,len(matches))
        return base+va+matches[0].start()
    def write_reg(num,value,width=8):
        assert g.remote(f'P{num:x}='+value.to_bytes(width,'little').hex())=='OK'
    read_ns=entry('488d05','488b8018411300 c3')
    read_ticks=entry('488d05','488b8008411300 c3')
    disable=entry('fa57488d3d','488dbf00411300 48818f6800000008000000 b0ff e621 e6a1 31c0 5f c3')
    poll_sig=bytes.fromhex('49ff87a0000000 f390')
    assert code.count(poll_sig)==1
    pc=base+va+code.index(poll_sig)
    with contextlib.closing(c.Guest(256,True)) as g:
        assert 'qXfer:features:read+' in g.remote('qSupported')
        assert g.remote('qXfer:features:read:target.xml:0,400')[0] in 'ml'
        assert g.remote('?').startswith('T05')
        assert g.remote(f'Z1,{pc:x},1')=='OK'
        assert g.remote('c').startswith('T05')
        assert g.remote(f'z1,{pc:x},1')=='OK'
        magic,p,_,entrypc=struct.unpack('<8sQQQ',g.log.read_bytes())
        assert magic==b'PZLIVE02' and entrypc==base+c.u32(efi,opt+16)
        original=state(g,p)
        r=g.regs()
        assert r['RIP']==pc and r['RSP']==p+0x22000 and r['RFL']&0x200
        # Stack is already mapped private RW/NX. Supply one return word
        # and restore it after. No executable bytes or IDT writes.
        slot=r['RSP']-8
        saved_stack=g.memory(slot,8)
        def call(addr,steps):
            before=g.regs()
            assert before['RIP']==pc and before['RSP']==r['RSP']
            assert g.remote(f'M{slot:x},8:'+struct.pack('<Q',pc).hex())=='OK'
            write_reg(7,slot);write_reg(16,addr)
            for _ in range(steps):
                assert g.remote('s').startswith('T05')
            after=g.regs()
            assert after['RIP']==pc and after['RSP']==before['RSP']
            assert all(after[x]==before[x] for x in REGS if x!='RAX'),(before,after)
            assert g.remote(f'M{slot:x},8:'+saved_stack.hex())=='OK'
            return before,after
        for addr,field in ((read_ns,'ns'),(read_ticks,'ticks')):
            before,after=call(addr,3)
            expected=state(g,p)
            assert expected==original and after['RAX']==expected[field]
            # Exclude debugger-specific RF/TF only; all ordinary RFLAGS,
            # including IF and arithmetic flags, are invariant.
            assert (before['RFL']^after['RFL'])&~0x10100==0
        before,after=call(disable,11)
        assert before['RFL']&0x200 and after['RFL']&0x200==0 and after['RAX']==0
        stopped=dict(zip(FIELDS,struct.unpack('<8s16Q',g.memory(p+DIAG,136))))
        assert stopped==dict(original,flags=15)
        assert [row[1:] for row in pic(g)]==[(0xff,0),(0xff,0)]
        write_reg(0,r['RAX'])
        g.remote('c',run=True)
        time.sleep(.10);g.qmp('stop')
        assert not g.regs()['RFL']&0x200
        assert dict(zip(FIELDS,struct.unpack('<8s16Q',g.memory(p+DIAG,136))))==stopped
        assert [row[1:] for row in pic(g)]==[(0xff,0),(0xff,0)]
        print('PASS native timer_read_ns/ticks exact and RFLAGS/GPR preservation; native terminal disable masks PIC, clears IF and stops tick delivery (100ms resumed guest); no code edits')

if __name__=='__main__':
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31d.img.gz').read_bytes())
    for ram in (256,512):run(ram)
    api_check()
