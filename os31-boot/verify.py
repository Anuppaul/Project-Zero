"""Independent PE map, relocate and actual x86-64 host execution with mock EFI tables.

The Linux process invokes the exact EFI entry bytes using a literal ABI thunk.
Callbacks implement only the two EFI protocols used; this is NOT firmware boot.
"""
import argparse,ctypes as C, mmap,struct,sys
from pathlib import Path
from build import image
U=C.c_uint64
P=4096
ERR=1<<63
LOAD_ERROR=ERR|1
INVALID=ERR|2
TOO_SMALL=ERR|5
PAYLOAD_STATUS=ERR|6
COMPROMISED=ERR|33
LIB=C.CDLL(None,use_errno=True)
LIB.mprotect.argtypes=[C.c_void_p,C.c_size_t,C.c_int];LIB.mprotect.restype=C.c_int
def protect(address,size,mode):
    assert address%P==0 and size%P==0
    if LIB.mprotect(address,size,mode):raise OSError(C.get_errno(),'mprotect')
def align(n):return (n+P-1)&-P
def q(x):return struct.pack('<Q',x)
def u32(buf,off):return struct.unpack_from('<I',buf,off)[0]
def u64(buf,off):return struct.unpack_from('<Q',buf,off)[0]
def readq(ptr):return C.c_uint64.from_address(ptr).value
def writeq(ptr,x):C.c_uint64.from_address(ptr).value=x
def write32(ptr,x):C.c_uint32.from_address(ptr).value=x
def execblock(code,argc):
    mem=mmap.mmap(-1,P,prot=mmap.PROT_READ|mmap.PROT_WRITE)
    base=C.addressof(C.c_ubyte.from_buffer(mem));mem[:len(code)]=code
    protect(base,P,mmap.PROT_READ|mmap.PROT_EXEC)
    return mem, C.CFUNCTYPE(U,*([U]*argc))(base),base
def ms_callback(callback,n):
    """Win64→SysV, preserve nonvolatile GPRs and XMM6–15, 16-byte call alignment."""
    b=bytearray.fromhex('57 56 4881eca8000000')
    def xmm(load,i):
        b.append(0xf3)
        if i>=8:b.append(0x44)
        b.extend(bytes((0x0f,0x6f if load else 0x7f,0x84|((i&7)<<3),0x24)))
        b.extend(struct.pack('<I',(i-6)*16))
    for i in range(6,16):xmm(False,i)
    b.extend(bytes.fromhex('4889cf 4889d6 4c89c2 4c89c9'))
    if n==5:b.extend(bytes.fromhex('4c8b8424e0000000'))
    b.extend(bytes.fromhex('48b8')+q(C.cast(callback,C.c_void_p).value)+bytes.fromhex('ffd0'))
    for i in range(6,16):xmm(True,i)
    b.extend(bytes.fromhex('4881c4a8000000 5e 5f c3'))
    return execblock(b,n)
class Loaded:
    def __init__(self,raw,relocate=True,extra=0):
        assert raw[:2]==b'MZ';pe=u32(raw,60)
        assert raw[pe:pe+4]==b'PE\0\0'
        machine,count,timestamp,ptrsym,nsym,optsz,flags=struct.unpack_from('<HHIIIHH',raw,pe+4)
        assert machine==0x8664 and count==4 and timestamp==ptrsym==nsym==0 and flags==0x22 and optsz==240
        opt=pe+24
        assert struct.unpack_from('<H',raw,opt)[0]==0x20b
        entry,size,header=u32(raw,opt+16),u32(raw,opt+56),u32(raw,opt+60)
        ibase=u64(raw,opt+24)
        assert struct.unpack_from('<H',raw,opt+68)[0]==10
        assert struct.unpack_from('<H',raw,opt+70)[0]&0x140==0x140
        assert u32(raw,opt+32)==P and u32(raw,opt+36)==512 and size%P==0 and header==1024 and header<=len(raw)
        assert u32(raw,opt+108)==16
        dirs=[struct.unpack_from('<II',raw,opt+112+i*8) for i in range(16)]
        assert all(v==(0,0) for i,v in enumerate(dirs) if i!=5)
        sec={}
        for i in range(count):
            name,vs,va,rs,ro,r1,r2,r3,r4,ch=struct.unpack_from('<8sIIIIIIHHI',raw,opt+optsz+40*i)
            name=name.rstrip(b'\0').decode()
            assert vs>0 and va%P==0 and ro%512==rs%512==0 and ro>=header and ro+rs<=len(raw)
            assert va+align(max(vs,rs))<=size and r1==r2==r3==r4==0 and name not in sec
            assert not(ch&0x20000000 and ch&0x80000000)
            sec[name]=(vs,va,rs,ro,ch)
        assert list(sec)==['.text','.rdata','.data','.reloc']
        last=P
        for vs,va,rs,ro,ch in sec.values():
            assert va>=last;last=va+align(max(vs,rs))
        assert last==size and entry==sec['.text'][1]
        self.memory=mmap.mmap(-1,size+2*P,prot=mmap.PROT_READ|mmap.PROT_WRITE)
        start=C.addressof(C.c_ubyte.from_buffer(self.memory));self.base=start+P
        C.memmove(self.base,raw,header)
        for vs,va,rs,ro,ch in sec.values():C.memmove(self.base+va,raw[ro:ro+rs],rs)
        self.report=self.base+sec['.data'][1];self.map=self.report+256
        assert sec['.data'][0]==256+65536+extra and C.string_at(self.report,96)==bytes(96)
        rva,rsize=dirs[5];assert rva==sec['.reloc'][1] and rsize==12
        page,block,typeoff,abs_zero=struct.unpack('<IIHH',C.string_at(self.base+rva,12))
        assert page==sec['.data'][1] and block==12 and typeoff==0xa060 and abs_zero==0
        assert readq(self.report+96)==ibase+page
        if relocate:writeq(self.report+96,(readq(self.report+96)+self.base-ibase)&((1<<64)-1))
        # Native machine code executes with actual OS-level RX/RO/RW sections, guard pages.
        protect(start,size+2*P,0)
        protect(self.base,P,mmap.PROT_READ)
        for vs,va,rs,ro,ch in sec.values():
            mode=mmap.PROT_READ|(mmap.PROT_WRITE if ch&0x80000000 else 0)|(mmap.PROT_EXEC if ch&0x20000000 else 0)
            protect(self.base+va,align(max(vs,rs)),mode)
        self.guard=self.map+65536
        C.memset(self.guard,0xa5,64)
        thunk=bytes.fromhex('4889f9 4889f2 48b8')+q(self.base+entry)+bytes.fromhex('4883ec28 ffd0 4883c428 c3')
        self.thunk_mem,self.run,_=execblock(thunk,2)
    def fields(self):
        return struct.unpack('<8sII6QII3Q',C.string_at(self.report,96))
    def close(self):
        self.thunk_mem.close();self.memory.close()
def desc(kind,phys,pages,virt=0,attr=8,stride=48):
    return struct.pack('<IIQQQQ',kind,0,phys,virt,pages,attr)+bytes([0x5a])*(stride-40)
NORMAL=desc(4,0x100000,16)+desc(7,0x200000,256)+desc(11,0x400000,1)
class Fixtures:
    def __init__(self,ld,**kw):
        self.ld=ld;self.kw=kw;self.calls=[];self.errors=[]
        self.handle=0x12345678
        self.st=C.create_string_buffer(120);self.bs=C.create_string_buffer(64);self.console=C.create_string_buffer(16)
        self.stp=C.addressof(self.st);self.bsp=C.addressof(self.bs);self.cp=C.addressof(self.console)
        for buf,sig,size in [(self.st,0x5453595320494249,120),(self.bs,0x56524553544f4f42,64)]:
            struct.pack_into('<QIIII',buf,0,sig,0x20064,size,0,0)
        def out(p,s):
            self.calls.append('console')
            if p!=self.cp:self.errors.append('console pointer mismatch')
            raw=C.string_at(s,88)
            if raw.decode('utf-16-le')!='Project Zero OS R31-A: UEFI boot snapshot\r\n\0':
                self.errors.append('console message mismatch')
            return kw.get('console_status',0)
        def memory(sizep,mapaddr,keyp,stridep,verp):
            self.calls.append('map')
            if (sizep,mapaddr,keyp,stridep,verp)!=(ld.report+40,ld.map,ld.report+48,ld.report+56,ld.report+64):self.errors.append('map ABI argument mismatch')
            if readq(sizep)!=65536:self.errors.append('capacity mismatch')
            raw=kw.get('raw',NORMAL)
            if len(raw)>65536:self.errors.append('fixture exceeds capacity')
            C.memmove(mapaddr,raw,len(raw))
            writeq(sizep,kw.get('used',len(raw)))
            writeq(keyp,0x1234)
            writeq(stridep,kw.get('stride',48))
            write32(verp,kw.get('version',1))
            return kw.get('map_status',0)
        self.outcb=C.CFUNCTYPE(U,U,U)(out)
        self.mapcb=C.CFUNCTYPE(U,U,U,U,U,U)(memory)
        self.ot,self.ofn,op=ms_callback(self.outcb,2);self.mt,self.mfn,mp=ms_callback(self.mapcb,5)
        struct.pack_into('<Q',self.st,64,self.cp if kw.get('console',True) else 0)
        struct.pack_into('<Q',self.st,96,self.bsp)
        struct.pack_into('<Q',self.console,8,op)
        struct.pack_into('<Q',self.bs,56,mp)
        for target,off,v,kind in kw.get('mutate',[]):
            obj={'st':self.st,'bs':self.bs,'con':self.console}[target]
            struct.pack_into('<'+kind,obj,off,v)
    def close(self):self.ot.close();self.mt.close()
def check_case(pe,name,expected=0,want=7,seen=('console','map'),relocate=True,**kw):
    ld=Loaded(pe,relocate)
    f=Fixtures(ld,**kw)
    try:
        got=ld.run(kw.get('handle',f.handle),kw.get('stptr',f.stp))
        assert got==expected,(name,hex(got),hex(expected))
        assert f.calls==list(seen),(name,f.calls,seen)
        assert not f.errors,(name,f.errors)
        assert C.string_at(ld.guard,64)==b'\xa5'*64
        ff=ld.fields()
        if relocate:
            assert ff[:3]==(b'PZBOOT01',1,96)
            assert ff[3:6]==(kw.get('stptr',f.stp),kw.get('handle',f.handle),ld.map)
            assert ff[-3]==expected and ff[-1]==want,(name,ff)
            if want&4:
                source=kw.get('raw',NORMAL);stride=kw.get('stride',48)
                assert ff[6:11]==(len(source),0x1234,stride,1,len(source)//stride),(name,ff)
                assert ff[-2]==f.bsp and C.string_at(ld.map,len(source))==source
        else:assert ff[0]==bytes(8) and ff[-1]==0
    finally:
        f.close();ld.close()
def main():
    p=argparse.ArgumentParser();p.add_argument('--image',type=Path);p.add_argument('--expected-status',type=lambda x:int(x,0),default=0);p.add_argument('--integrated',action='store_true');a=p.parse_args()
    if a.image:
        b=a.image.read_bytes();check_case(b,'external image',expected=a.expected_status)
        print('PASS external PE image: guarded, relocated, native Win64 EFI ABI and map/handoff')
        if a.integrated:
            check_case(b,'external no console',console=False,want=5,seen=('map',))
            check_case(b,'external overlap',raw=desc(4,0x100000,16)+desc(7,0x108000,256),expected=COMPROMISED)
            print('PASS integrated payload no-console handoff and overlapping descriptor refusal')
        return
    b=image();good=0
    for name,opts in [('default',{}),('no console',dict(console=False,want=5,seen=('map',))),('console refused',dict(console_status=ERR|7,want=5)),('unknown memory type preserved',dict(raw=desc(0x80000000,0x100000,1))),('40-byte stride',dict(raw=desc(7,0x200000,5,stride=40),stride=40)),('64KiB maximal snapshot',dict(raw=b''.join(desc(7,0x100000+i*4096,1,stride=64) for i in range(1024)),stride=64))]:
        check_case(b,name,**opts);good+=1
    # Payload hook distinctive native return verifies the call and arguments.
    # cmp [rcx+32],rdx; cmp [rcx+40],r8; cmp [rcx+56],r9; cmp [rcx+72],0; status.
    test_payload=bytes.fromhex('48395120 751d 4c394128 7517 4c394938 7511 4883794800 750a 48b8')+q(PAYLOAD_STATUS)+bytes.fromhex('c3 48b8')+q(INVALID)+b'\xc3'
    check_case(image(test_payload),'payload status',expected=PAYLOAD_STATUS);good+=1
    negatives=[
        ('unrelocated',dict(expected=LOAD_ERROR,relocate=False,seen=(),want=0)),
        ('null handle',dict(expected=INVALID,handle=0,seen=(),want=0)),
        ('null table',dict(expected=INVALID,stptr=0,seen=(),want=0)),
        ('unaligned table',dict(expected=INVALID,stptr=1,seen=(),want=0)),
        ('system signature',dict(expected=INVALID,mutate=[('st',0,0,'Q')],seen=(),want=0)),
        ('system header short',dict(expected=INVALID,mutate=[('st',12,119,'I')],seen=(),want=0)),
        ('system reserved',dict(expected=INVALID,mutate=[('st',20,1,'I')],seen=(),want=0)),
        ('missing boot services',dict(expected=INVALID,mutate=[('st',96,0,'Q')],seen=(),want=0)),
        ('unaligned boot services',dict(expected=INVALID,mutate=[('st',96,1,'Q')],seen=(),want=0)),
        ('boot services signature',dict(expected=INVALID,mutate=[('bs',0,0,'Q')],seen=(),want=0)),
        ('boot header short',dict(expected=INVALID,mutate=[('bs',12,63,'I')],seen=(),want=0)),
        ('boot reserved',dict(expected=INVALID,mutate=[('bs',20,1,'I')],seen=(),want=0)),
        ('map callback missing',dict(expected=INVALID,mutate=[('bs',56,0,'Q')],seen=(),want=0)),
        ('map buffer too small',dict(expected=TOO_SMALL,map_status=TOO_SMALL,used=65537,want=3)),
        ('map warning',dict(expected=1,map_status=1,want=3)),
    ]
    for name,opts in [('map zero',dict(used=0)),('map too large',dict(used=65537)),('stride short',dict(stride=32)),('stride too large',dict(stride=4104)),('stride unaligned',dict(stride=41)),('map remainder',dict(used=143)),('wrong descriptor version',dict(version=2)),('page count zero',dict(raw=desc(7,0x100000,0))),('physical unaligned',dict(raw=desc(7,0x100001,1))),('virtual unaligned',dict(raw=desc(7,0x100000,1,virt=1))),('page count overflow',dict(raw=desc(7,0,1<<52))),('physical end overflow',dict(raw=desc(7,0xfffffffffffff000,1)))]:
        negatives.append((name,dict(expected=COMPROMISED,want=3,**opts)))
    for name,opts in negatives:check_case(b,name,**opts)
    print(f'PASS {good} successful native handoffs (one payload-return status probe); {len(negatives)} refusal/status cases; PE relocation, guard pages, ABI, 64KiB map and exact console tested')
if __name__=='__main__':main()
