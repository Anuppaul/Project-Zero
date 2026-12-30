"""External R31-G console verifier: actual QEMU keyboard/COM1 and native queue."""
from pathlib import Path
import contextlib, ctypes, gzip, hashlib, importlib.util, mmap
import os, select, statistics, struct, subprocess, sys, time
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
DIAG=0x199000
EVENTS=0x19a000
READY=b'Project Zero R31-G | resident ready | COM1 115200 8N1\r\n'
MASK=(1<<64)-1


def native_queue():
    # Synthetic typed inputs exercise the exact internal event-commit and
    # take instructions directly in host x86-64. No IN/OUT executes.
    sys.path.insert(0,str(HERE.parent/'os31-boot'))
    from build import Bytes
    import console
    a=Bytes()
    a.l('take_wrapper');a.h('4157 4989ff');a.r('e8','console_take');a.h('415f c3')
    a.l('emit_wrapper');a.h('4157 4989ff');a.r('e8','emit_harness');a.h('415f c3')
    a.l('emit_harness')
    a.h('53 51 52 57 4150 4151 4152 4153 498d9f'+struct.pack('<I',DIAG).hex()+' 4889f0 41b801000000')
    a.r('e9','console_key_emit')
    console.emit(a);code=a.finish();size=(len(code)+4095)&-4096
    mem=mmap.mmap(-1,DIAG+0x3000,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    image=mmap.mmap(-1,size,prot=mmap.PROT_READ|mmap.PROT_WRITE);image.write(code)
    base=ctypes.addressof(ctypes.c_char.from_buffer(mem))
    ptr=ctypes.addressof(ctypes.c_char.from_buffer(image))
    libc=ctypes.CDLL(None,use_errno=True)
    assert libc.mprotect(ctypes.c_void_p(ptr),ctypes.c_size_t(size),mmap.PROT_READ|mmap.PROT_EXEC)==0
    take=ctypes.CFUNCTYPE(ctypes.c_int64,ctypes.c_void_p)(ptr+a.labels['take_wrapper']-0x1000)
    emit=ctypes.CFUNCTYPE(ctypes.c_int64,ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64,ctypes.c_uint64)(ptr+a.labels['emit_wrapper']-0x1000)
    def val(off):return struct.unpack_from('<Q',mem,DIAG+off)[0]
    def setv(off,x):struct.pack_into('<Q',mem,DIAG+off,x)
    def record(off):return struct.unpack_from('<4Q',mem,DIAG+off)
    def full():return mem[DIAG:DIAG+0x3000]
    setv(8,15)
    assert take(base)==-11 and val(160)==1
    for i in range(17):
        assert emit(base,0x1e,0x1e,1)==0
    assert (val(128),val(72),val(136),val(144),val(152))==(17,17,0,16,1)
    for i in range(16):
        assert take(base)==0 and record(176)==(i+1,0x1e,0x1e,1)
        assert record(0x200+32*i)==(0,0,0,0)
    assert take(base)==-11 and record(176)==(16,0x1e,0x1e,1)
    times=[]
    for i in range(17,400):
        t=time.perf_counter_ns()
        assert emit(base,0x9e,0x1e,2)==0
        assert take(base)==0
        times.append((time.perf_counter_ns()-t)/1e3)
        assert record(176)==(i+1,0x9e,0x1e,2)
    assert (val(128),val(72),val(80),val(120))==(400,256,144,1)
    assert val(168)==399 and val(136)==val(144)==399
    for i in range(256):
        expected=(i+1,0x1e,0x1e,1) if i<17 else (i+1,0x9e,0x1e,2)
        assert record(0x1000+32*i)==expected
    assert not any(mem[DIAG+0x200:DIAG+0x400])
    # Atomic refusal on corrupt cursor/occupancy/record before mailbox writes.
    head,tail=val(136),val(144)
    for h,t in ((head+1,tail),(head,tail+17),(head,tail+1)):
        setv(136,h);setv(144,t);before=full()
        assert take(base)==-22 and before==full()
    index=0x200+(head&15)*32
    setv(136,head);setv(144,tail+1)
    for data in ((400,256,0x1e,1),(400,0x1e,0x246,1),(400,0x1e,0x1e,3),(401,0x1e,0x1e,1)):
        struct.pack_into('<4Q',mem,DIAG+index,*data);before=full()
        assert take(base)==-22 and before==full()
    print('PASS native host 400 typed event commits, 256 exact audit rows/144 audit drops, one ring-full drop, 399 deliveries and repeated wrap, seven atomic corrupt-state refusals')
    print(f'  synthetic native enqueue/take median {statistics.median(times):.3f} us including ctypes calls; no privileged I/O exercised')


def guest_module():
    spec=importlib.util.spec_from_file_location('r31c_vm',HERE.parent/'os31c/vm_check.py')
    c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
    c.EFI=(HERE/'BOOTX64.EFI').read_bytes()
    c.IMG=gzip.decompress((HERE/'project-zero-r31g.img.gz').read_bytes())
    c.READY=READY
    print(subprocess.check_output([c.QEMU,'-version'],text=True).splitlines()[0])
    print('EFI SHA256',hashlib.sha256(c.EFI).hexdigest())
    print('uncompressed boot disk SHA256',hashlib.sha256(c.IMG).hexdigest())
    return c


def legacy_guest(c):
    import fixture
    real=subprocess.Popen
    def launch(args,**kw):
        args=args[:];args[args.index('q35,accel=tcg')]='pc,accel=tcg'
        i=args.index('-drive',args.index('if=pflash,unit=1,format=raw,file=vars.fd')+1)
        assert args[i+2]=='-device' and args[i+3].startswith('virtio-blk-pci')
        args[i:i+4]=['-drive','format=raw,if=ide,index=0,snapshot=on,file=esp.img']
        (kw['cwd']/'secondary.img').write_bytes(fixture.make())
        args+=['-drive','format=raw,if=ide,index=2,snapshot=on,file=secondary.img']
        return real(args,**kw)
    with patch.object(subprocess,'Popen',launch):
        return c.Guest(256,False)


def input_event(key,down):
    return {'type':'key','data':{'down':down,'key':{'type':'qcode','data':key}}}


def read_state(g,p):
    return struct.unpack('<8s25Q',g.memory(p+DIAG,208))


def wait_delivered(g,p,n):
    deadline=time.monotonic()+3
    while True:
        count=struct.unpack('<Q',g.memory(p+DIAG+168,8))[0]
        assert count<=n,(count,n)
        if count==n:return
        assert time.monotonic()<deadline,('keyboard timeout',count,n)
        time.sleep(.001)


def actual_console(c):
    with contextlib.closing(legacy_guest(c)) as g:
        magic,p,_,_=struct.unpack('<8s3Q',g.wait());assert magic==b'PZLIVE02'
        time.sleep(.025);g.qmp('stop')
        s=read_state(g,p)
        assert s[:4]==(b'PZCON001',15,0,len(READY))
        assert s[4]&0x3e==0x20 and s[5:7]==(0,0)
        assert s[7]&1==0 and s[8:16]==(0,0,0,0,0,0x64,4,0)
        assert s[16:20]==(0,0,0,0) and s[20]>0 and s[21:]==(0,0,0,0,0)
        assert g.memory(p+EVENTS,8192)==bytes(8192)
        print(f'PASS actual COM1 discovery/configuration, UART LSR={s[4]:#x}, initial TX={s[3]}, i8042 config={s[13]:#x}, keyboard ACKs={s[14]}')
        g.qmp('cont')
        keys=[('a',True),('a',False),('shift',True),('b',True),('b',False),('shift',False),
              ('ctrl_r',True),('ctrl_r',False),('up',True),('up',False),('pause',True),('pause',False)]
        for key,down in keys:
            g.qmp('input-send-event',events=[input_event(key,down)])
            time.sleep(.025)
        wait_delivered(g,p,11)
        g.qmp('stop')
        initial=[(1,30,30,1),(2,158,30,2),(3,42,42,1),(4,48,48,1),(5,176,48,2),(6,170,42,2),
                 (7,29,285,5),(8,157,285,6),(9,72,328,5),(10,200,328,6),(11,197,581,9)]
        v=read_state(g,p)
        assert v[8:13]==(20,11,0,0,0) and v[16:20]==(11,11,11,0)
        assert v[21:]==(11,*initial[-1])
        assert list(struct.iter_unpack('<4Q',g.memory(p+EVENTS,11*32)))==initial
        assert g.memory(p+DIAG+0x200,512)==bytes(512)
        print('PASS actual 20 raw keyboard bytes -> 11 native typed events: ordinary, Shift, E0 right Ctrl/Up, complete E1 Pause; exact records',initial)
        g.qmp('cont');t=time.perf_counter()
        for i in range(150):
            g.qmp('input-send-event',events=[input_event('a',True),input_event('a',False)])
            wait_delivered(g,p,11+2*(i+1))
        elapsed=time.perf_counter()-t
        g.qmp('stop')
        v=read_state(g,p)
        assert v[8:13]==(320,256,55,0,0) and v[15:20]==(1,311,311,311,0)
        assert v[21:]==(311,311,0x9e,0x1e,2)
        expected=initial+[(12+i,0x1e if i%2==0 else 0x9e,0x1e,1 if i%2==0 else 2) for i in range(245)]
        assert list(struct.iter_unpack('<4Q',g.memory(p+EVENTS,8192)))==expected
        assert g.memory(p+DIAG+0x200,512)==bytes(512)
        print(f'PASS actual 311 delivered typed events, exact first256 audit, 55 explicit audit overflow drops, zero ring drops, live ring drained; QMP paced 300-event phase {elapsed:.3f}s')
        pre=bytearray()
        while select.select([g.rx],[],[],0)[0]:pre.extend(os.read(g.rx,65536))
        assert pre.endswith(READY)
        g.qmp('cont');seq=acc=0
        stream=bytes([0,1,255,0,42])
        for x in stream:
            assert os.write(g.tx,bytes([x]))==1
            if x:
                seq+=1;acc^=x;acc=(((acc<<7)|(acc>>57))+seq)&MASK
            assert struct.unpack('<8s3Q',c.readn(g.rx,32))==(b'PZACK002',x,seq,acc)
        time.sleep(.025);g.qmp('stop')
        out=read_state(g,p)
        assert out[2:4]==(5,len(READY)+5*32) and out[5:7]==(42,0)
        assert out[8:20]==v[8:20] and out[21:]==v[21:]
        assert g.log.stat().st_size==32
        print('PASS five exact serial challenge ACKs after keyboard overflow; actual native RX/TX counters, last byte and zero UART errors')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('assertions required')
    native_queue()
    actual_console(guest_module())
