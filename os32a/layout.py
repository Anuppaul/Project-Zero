"""External byte placement of R32-A bounded isolated service recovery lab."""
from pathlib import Path
import sys,struct,importlib.util
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('r32_base',ROOT/'os31k/layout.py')
k=importlib.util.module_from_spec(spec);spec.loader.exec_module(k)
J=0x38b000
C=0x38a000
A=0x373000
R=0x374000
S=0x38c000
PRIVATE=0x375000+2*0x7000+0x4000
RESULT=0x325a
def d(x):return struct.pack('<I',x&0xffffffff).hex()
def q(x):return struct.pack('<Q',x).hex()
def program():
    # Two actual executions of same immutable code, distinguished by private
    # bootstrap value; grant requests travel through authenticated INT80.
    # Bytes uses image RVA labels; use a local byte buffer for short branches.
    b=bytearray();slots={};refs=[]
    def h(s):b.extend(bytes.fromhex(s))
    def L(s):slots[s]=len(b)
    def branch(op,s):h(op);refs.append((len(b),s));h('00')
    def request(gen):h('b823000000 ba'+d(gen)+' cd80')
    def check(val):h('4883f8'+f'{val&255:02x}');branch('75','bad')
    h('48bf'+q(0x8000001000)+' 48833f02');branch('74','restart')
    h('48833f00');branch('75','bad')
    request(1);check(0)
    h('48c7470834120000')
    L('fault');h('0f0b')
    L('restart');h('48837f0800');branch('75','bad')
    request(1);check(-13)
    request(2);check(0)
    h('ba'+d(RESULT)+' b802000000 cd80')
    L('bad');h('0f0b')
    for p,s in refs:
        delta=slots[s]-p-1;assert -128<=delta<=127;b[p]=delta&255
    assert len(b)<=160
    return bytes(b),slots['fault']
def packages():
    b,_=program()
    return [k.apps.package(0),k.apps.package(1),struct.pack('<8s6I',b'PZAPP001',1,2,0,len(b),0,0)+b+bytes(160-len(b))]
class Loader:
    def __init__(self,a):self.a=a;self.init=False
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        if n=="loader_init":self.init=True
        if n=="loader_cleanup":self.init=False
        self.a.l(n)
    def h(self,s):
        for i in (0,1) if self.init else ():
            if s=='4d8da7'+d(0x375000+i*0x7000):
                self.a.h('4983bf'+d(J+8)+'02')
                self.a.r('0f84',f'loader_slot_{i}_done')
        self.a.h(s)
class Scheduler:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def h(self,s):
        if s=='4983be'+d(0x50)+'22':s='4983be'+d(0x50)+'23'
        self.a.h(s)
class Dispatch:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_service_core':
            # This entry is reached only after original scheduler/CR3/slot
            # authentication; bind the new narrow grant to the service slot.
            self.a.h('49837e5023')
            self.a.r('0f84','r32_grant')
class Session:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)
    def l(self,n):
        self.a.l(n)
        if n=='app_session':
            # No calls yet; this executes before original stack alignment.
            self.a.h('4983bf'+d(J)+'00');self.a.r('0f85','panic')
            self.a.h('48b8'+b'PZREC001'.hex()+'498987'+d(J))
            self.a.h('49c787'+d(J+8)+d(1))
        if n=='apps_retired':
            # A real private secret was written before the contained fault.
            self.a.h('4981bf'+d(PRIVATE+8)+d(0x1234));self.a.r('0f85','panic')
            self.a.h('49c787'+d(J+16)+d(1))
        if n=='apps_cleaned':
            self.a.r('e8','r32_restart');self.a.h('4885c0');self.a.r('0f85','panic')
def emit(a):
    h,L,j=a.h,a.l,a.r
    def expect(off,val):
        h('4983bf'+d(off)+f'{val&255:02x}');j('0f85','panic')
    def setv(off,val):h('49c787'+d(off)+d(val))
    def copy(src,dst,n):
        h('498db7'+d(src)+'498dbf'+d(dst)+'b9'+d(n)+'fc f348a5')
    def clear(off,n):h('498dbf'+d(off)+'31c0 b9'+d(n)+'fc f348ab')
    def call(n):j('e8',n);h('4885c0');j('0f85','panic')
    L('r32_grant')
    # Saved RDX is requested generation; deny all other authenticated subjects.
    h('48b8'+b'PZREC001'.hex()+'493987'+d(J));j('0f85','panic')
    h('4983fc02');j('0f85','r32_denied')
    h('498b4668 493b87'+d(J+8));j('0f85','r32_denied')
    h('4983bf'+d(J+16)+'00');j('0f85','r32_denied')
    h('49ff87'+d(J+24)+'31c0');j('e9','r32_grant_return')
    L('r32_denied');h('49ff87'+d(J+32)+'48c7c0f3ffffff')
    L('r32_grant_return');h('49894650 415d 415c 5d c3')
    L('r32_restart')
    h('9c fa 53 55 4154 4155 4156 4157') # preserved; call alignment
    for off,val in ((C+8,7),(C+40,3),(C+48,7),(A+8,0),(A+0x30,2),(A+0x38,1),(R,3),(R+0x100,3),(R+0x200,4),(R+0x230,6),(J+16,1),(J+24,1),(J+32,0)):expect(off,val)
    h('48b8'+q(0x8000000000+program()[1])+'493b87'+d(R+0x240));j('0f85','panic')
    # Immutable historical copies kept outside resettable scheduler pages.
    copy(R,J+0x100,96);copy(S+0x100,J+0x400,24);copy(C,J+0x500,20)
    # Cleaned physical pages must be independently verified before reuse.
    h('498dbf'+d(0x375000)+'31c0 b9'+d(3*0x7000//8)+'fc f348af');j('0f85','panic')
    # Close old authority before resetting control records; generation is
    # supervisor-only and finite for this one-retry lab (never wraps).
    setv(J+16,1);setv(J+8,2)
    clear(C,512);clear(A,1024);clear(S,512)
    call('loader_init');expect(C+8,4);expect(C+16,1)
    # The only newly allocated private data page starts entirely zero.
    h('498dbf'+d(PRIVATE)+'31c0 b900020000 f348af');j('0f85','panic')
    setv(PRIVATE,2);setv(J+16,0)
    call('app_service_init');call('app_task_run')
    for off,val in ((A+0x30,1),(A+0x38,0),(R+0x200,3),(J+24,2),(J+32,1)):expect(off,val)
    h('4981bf'+d(R+0x268)+d(RESULT));j('0f85','panic')
    setv(J+16,1)
    call('loader_cleanup');expect(C+40,1);expect(C+48,4)
    h('498dbf'+d(0x375000)+'31c0 b9'+d(3*0x7000//8)+'f348af');j('0f85','panic')
    setv(J+40,1)
    h('31c0 415f415e415d415c5d5b9dc3')
def image():
    old=(k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata)
    def service(a):old[2](Dispatch(a));emit(a)
    def rodata(a,base,mode='fault'):
        out=bytearray()
        for i,b in enumerate(packages()):a.labels[f'app_package_{i}']=base+len(out);out.extend(b)
        return bytes(out)
    try:
        k.loader.emit=lambda a:old[0](Loader(a))
        k.app_scheduler.emit=lambda a:old[1](Scheduler(a))
        k.apps.emit=service;k.app_session=lambda a:old[3](Session(a));k.apps.rodata=rodata
        return k.image()
    finally:k.loader.emit,k.app_scheduler.emit,k.apps.emit,k.app_session,k.apps.rodata=old
if __name__=='__main__':
    import argparse,hashlib
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path)
    args=parser.parse_args();b,_=image()
    if args.output:
        args.output.mkdir(parents=True,exist_ok=True)
        (args.output/'BOOTX64.EFI').write_bytes(b)
        for i,pkg in enumerate(packages()):(args.output/f'app{i}.pza').write_bytes(pkg)
    print('EFI',len(b),hashlib.sha256(b).hexdigest())
