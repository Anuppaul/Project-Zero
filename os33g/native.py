"""R33-G direct byte layout. All SMP policy and execution reside in the guest."""
import sys,struct
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'os33f'))
import layout as f
from registry_abi import *
import scheduler_g,pack_g
MAX=8
MP=SIZE
APIC_PT=MP+4096
LOW_PT=MP+8192
BANK=MP+0x3000
EXTENT=BANK+(MAX-1)*0x10000
LAPIC=0xfee00000
# MP +0 total, +8 enabled, +16 trampoline PA, +24 protocol,
# +32 scratch, +96 online, +104 epoch, +112 command, +120 initialized,
# +128 ticket, +136 serving, +144 collisions, +152 joins, +160 owner bytes.
# Control extension +a0 cursor +a8 APIC id +b0 RSP0 +b8 ack epoch
# +c0 verified remote roots +c8 flush +d0 heap requests +d8 dispatched mask +e0 ready.
GUARDS=tuple(BANK+cpu*65536+n*4096 for cpu in range(MAX-1) for n in (4,8,10,12,14))
class Layer:
    def __init__(self,a):self.a=a
    def __getattr__(self,n):return getattr(self.a,n)

class Firmware(Layer):
    def h(self,s):
        self.a.h(s)
        if s!='4d897750':return
        h,j,L=self.a.h,self.a.r,self.a.l
        def ok():
            h('4885c0');j('0f85','error')
        j('488d0d','mp_guid');h('31d2 4d8d87'+d(MP+24)+'41ff9640010000');ok()
        h('498b8f'+d(MP+24)+'498d97'+d(MP)+'4d8d87'+d(MP+8)+'ff11');ok()
        h('498b87'+d(MP)+'493b87'+d(MP+8));j('0f85','invalid')
        h('48ffc8 4883f8'+f'{MAX:02x}');j('0f83','invalid')
        # OVMF profile requires healthy, dense xAPIC IDs, BSP zero.
        h('31db');L('mp_enumerate')
        h('498b8f'+d(MP+24)+'4889da 4d8d87'+d(MP+32)+'ff5108');ok()
        h('49399f'+d(MP+32));j('0f85','invalid')
        h('418b87'+d(MP+40)+'83e007 83fb01 83d800 83f806');j('0f85','invalid')
        h('48ffc3 493b9f'+d(MP));j('0f82','mp_enumerate')
        h('49c787'+d(MP+24)+d(0)+'4983bf'+d(MP)+'01');j('0f84','mp_reserved')
        # AllocateMaxAddress, EfiLoaderData, one low page before final map.
        h('49c787'+d(MP+16)+d(0x9ffff)+'b901000000 ba02000000 41b801000000 4d8d8f'+d(MP+16)+'41ff5628');ok()
        h('4981bf'+d(MP+16)+d(4096));j('0f82','invalid')
        L('mp_reserved')

class Hook(Layer):
    def l(self,label):
        if label=='pool_tick_end':
            self.a.l('mp_flush_step')
            self.a.r('e8','mp_finish')
        self.a.l(label)
    def r(self,op,label):
        if op=='e8' and label=='app_task_run':self.a.r('e8','mp_init')
        if label=='pool_tick_end' and 'scale_limit' in self.labels:label='mp_flush_step'
        self.a.r(op,{'app_slice':'mp_round'}.get(label,label))

class Checked(Layer):
    def h(self,s):
        if s=='498d87'+d(A)+' 4839d8':
            self.a.r('e8','mp_control_ptr');self.a.h('4839d8')
        else:self.a.h(s)
    def r(self,op,label):
        self.a.r(op,label)

def image(mod,mode='install'):
    k=f.k
    firmware=k.c.old.firmware
    session=f.session
    runtime=f.registry_runtime.emit
    services=f.services.emit
    memory=k.c.memory_code
    def code(a):
        runtime(Hook(a));emit(a)
    def route(a):
        for name in ('task_irq0','task_syscall','task_fault'):
            a.l(name)
            a.h('50');a.r('488d05','report')
            a.h('4883b8'+d(MP+120)+'01 58')
            a.r('0f84','app_'+name);a.r('e9','legacy_'+name)
    with patch.object(k.c,'memory_code',lambda a,size,g:memory(a,size,g+GUARDS)), \
         patch.object(k,'package',pack_g.package),patch.object(f,'SIZE',EXTENT),patch.object(f,'registry_scheduler',scheduler_g), \
         patch.object(k.c.old,'firmware',lambda a:firmware(Firmware(a))), \
         patch.object(f,'session',lambda a:session(Hook(a))),patch.object(k,'route',route), \
         patch.object(f.registry_runtime,'emit',code),patch.object(f.services,'emit',lambda a:services(Checked(a))):
        return f.image(mod,mode)

def emit(a):
    h,L,j=a.h,a.l,a.r
    def call(n):j('e8',n)
    def br(cc,n='panic'):j('0f'+cc,n)
    def go(n):j('e9',n)
    def setm(off,n):h('49c787'+d(MP+off)+d(n))
    def mmio(off,n):h('c783'+d(off)+d(n))
    def flush():h('0f20d8 0f22d8')
    def enable():
        h('b91b000000 0f32 85d2');br('85')
        h('89c3 81e300f4ffff 81fb0000e0fe');br('85')
        h('0d00080000 0f30 bb0000e0fe')
        mmio(0x80,0);mmio(0xf0,0x1ff)
    L('mp_guid');h('05a6dd3f6ea7464fad2912f4531b3d08')
    # 16-bit SIPI reset state. CS-relative parameters are filled only by BSP.
    L('mp_stub')
    h('fa fc 2e660f01168000 66b820000000 0f22e0 2e66a18a00 0f22d8')
    h('66b9800000c0 0f32 660d00090000 0f30 0f20c0 6625ffffff9f 660d01000180 0f22c0')
    h('2e66ff2e9000')
    L('mp_stub_end')
    L('mp_init');h('9c fa 53 55 4154 4155 4156 4157 fc')
    setm(96,1)
    # Create a supervisor UC/NX LAPIC leaf. No large-page aliases.
    h('4983bf'+d(0x128fb8)+'00');br('85')
    h('48b8'+q((1<<63)|LAPIC|27)+'498987'+d(APIC_PT))
    h('498d87'+d(APIC_PT)+'4883c803 498987'+d(0x128fb8))
    enable();mmio(0x350,0x700)
    h('837b2000');br('85')
    # Assign runtime slots round-robin beginning at CPU 1. 0/1 stay pinned.
    h('b902000000')
    L('mp_assign');h('8d41ff 31d2 41f7b7'+d(MP)+'4188940f'+d(MP+160)+'ffc1 83f910');br('82','mp_assign')
    h('4983bf'+d(MP)+'01');br('84','mp_online')
    # Map the UEFI-reserved SIPI page RW/NX, populate it, then seal RX.
    h('4983bf'+d(0x125000)+'00');br('85')
    h('498d87'+d(LOW_PT)+'4883c803 498987'+d(0x125000))
    h('4d8ba7'+d(MP+16)+'4c89e0 48c1e80c 4d8dacC7'+d(LOW_PT))
    h('4c89e0 4883c803 480fbae83f 49894500 4c89e7 31c0 b900020000 f348ab')
    j('488d35','mp_stub');h('4c89e7 b9'+d(a.labels['mp_stub_end']-a.labels['mp_stub'])+'f3a4')
    h('6641c78424800000003700 498d8700101300 4189842482000000')
    h('498d8700301200 418984248a000000')
    j('488d05','mp_land');h('4189842490000000 6641c78424940000000800')
    h('4c89e0 4883c801 49894500');flush()
    # INIT and SIPIs to all excluding self. Wait with a bounded deadline.
    h('b800c50c00');call('mp_send')
    h('b900000100');L('mp_settle');h('f390 ffc9');br('85','mp_settle')
    for x in range(2):
        h('4489e0 c1e80c 0d00060c00');call('mp_send')
        h('b900080000');L('mp_delay'+str(x));h('f390 ffc9');br('85','mp_delay'+str(x))
    h('b900000004')
    L('mp_count');h('498b87'+d(MP+96)+'493b87'+d(MP));br('84','mp_remove')
    h('f390 ffc9');br('85','mp_count');go('panic')
    L('mp_remove')
    h('4c89e0 4883c803 480fbae83f 49894500');flush()
    h('4c89e7 31c0 b900020000 f348ab')
    h('49c7450000000000 49c787'+d(0x125000)+d(0));flush()
    setm(112,2);call('mp_kick');call('mp_join')
    L('mp_online');setm(120,1)
    h('415f 415e 415d 415c 5d 5b 9d c3')
    L('mp_send');h('898300030000 b900001000')
    L('mp_sent');h('f7830003000000100000');br('84','mp_sent_ok')
    h('f390 ffc9');br('85','mp_sent');go('panic')
    L('mp_sent_ok');h('c3')
    L('mp_land')
    h('66b81000 8ed8 8ec0 8ed0 31c0 8ee0 8ee8')
    j('4c8d3d','report')
    enable()
    for off in (0x320,0x350,0x360,0x370):mmio(off,0x10000)
    mmio(0x3e0,3) # divide by 16
    h('8b4320 c1e818 85c0');br('84')
    h('413b87'+d(MP));br('83')
    h('89c2 c1e010 498d9c07'+d(BANK-65536)+'488993a8000000')
    h('488da300000100 4889dd')
    # Private GDT, TSS, IDT, IST1/2/3 and RSP0, separate idle stack.
    h('498db700101300 488dbb00100000 b907000000 f348a5')
    h('498db700201300 488dbb00200000 b900020000 f348a5')
    h('488d8300300000 6689831a100000 48c1e810 88831c100000 88a31f100000 c6831d10000089')
    for off,top in ((4,0x8000),(36,0xa000),(44,0xc000),(52,0xe000)):
        h('488d83'+d(top)+'488983'+d(0x3000+off))
        if off==4:h('488983b0000000')
    h('66c783663000006800')
    for vector,target in ((0x40,'mp_wake'),(0x41,'mp_timer'),(0xff,'mp_spurious'),(2,'mp_nmi')):
        h('488dbb'+d(0x2000+vector*16));j('488d05',target);call('gate')
    h('c6832420000003')
    for off,addr,limit in ((0x1040,0x1000,55),(0x1050,0x2000,4095)):
        h('66c783'+d(off)+struct.pack('<H',limit).hex()+'488d83'+d(addr)+'488983'+d(off+2))
    h('0f019340100000 66b81800 0f00d8 0f019b50100000')
    for off in (0x1000,0x2000):
        h('488dbb'+d(off));call('seal_descriptor');h('4885c0');br('85')
    h('48b8'+b'PZAPSC01'.hex()+'488903 48c783a000000001000000')
    h('48c783e000000001000000 f049ff87'+d(MP+96))
    L('mp_idle')
    h('fa 498b87'+d(MP+104)+'483b85b8000000');br('85','mp_event')
    h('fb f4');go('mp_idle')
    L('mp_event');flush()
    h('4983bf'+d(MP+112)+'01');br('85','mp_observe')
    h('498b87'+d(C+8)+'48898588000000')
    call('app_slice')
    h('b80000e0fe c7808003000000000000')
    go('mp_ack')
    # At the quiescent barrier check the immutable PDPT pointer through
    # each live supervisor alias against the freshly published frame map.
    L('mp_observe')
    h('b902000000 48be'+q(ARENA+2*0x20000)+'498dbf'+d(PTA+512))
    L('mp_observe_next')
    h('490fa38f'+d(C+8));br('83','mp_absent')
    h('8b4708 2500f0ffff');br('84')
    h('83c807 488b5608 4883e2df 4839d0');br('85')
    h('48ff85c0000000');go('mp_checked')
    L('mp_absent');h('48833f00');br('85')
    L('mp_checked')
    h('4881c600000200 4881c700010000 ffc1 83f910');br('82','mp_observe_next')
    L('mp_ack');flush();h('48ff85c8000000 498b87'+d(MP+104)+'488785b8000000');go('mp_idle')
    L('mp_wake')
    h('50 b80000e0fe c780b000000000000000 58 48cf')
    L('mp_timer')
    h('50 b80000e0fe c780b000000000000000 58');go('app_task_irq0')
    L('mp_spurious');L('mp_nmi');h('48cf')
    # The MMIO ID is not writable by Ring 3. Return the current supervisor
    # control record, preserving the interrupted register frame.
    L('mp_control_ptr')
    h('b80000e0fe 8b4020 c1e818 85c0');br('84','mp_bsp')
    h('413b87'+d(MP));br('83')
    h('c1e010 498d8407'+d(BANK-65536)+'c3')
    L('mp_bsp');h('498d87'+d(A)+'c3')
    # Rendezvous once per resident tick. User roots stay bound to a single
    # CPU. End the dispatch epoch before lifecycle writes and before reuse.
    L('mp_round')
    h('53');setm(112,1);call('mp_kick');call('app_slice');call('mp_join')
    h('4983bf'+d(MP+184)+'00');br('85')
    h('5b 31c0 c3')
    L('mp_finish')
    h('9c fa 50 53 51 52')
    setm(112,2);call('mp_kick');call('mp_join')
    h('5a 59 5b 58 9d c3')
    L('mp_kick')
    h('4983bf'+d(MP)+'01');br('84','mp_skip')
    h('f049ff87'+d(MP+104));br('84')
    h('bb0000e0fe b840000c00');go('mp_send')
    L('mp_skip');h('c3')
    L('mp_join')
    h('498b87'+d(MP+104)+'498b8f'+d(MP)+'ffc9');br('84','mp_joined')
    h('498d97'+d(BANK+0xb8)+'41b800000004')
    L('mp_wait');h('483902');br('84','mp_next')
    h('f390 41ffc8');br('85','mp_wait');go('panic')
    L('mp_next');h('4881c200000100 ffc9');br('85','mp_wait')
    L('mp_joined');flush();h('49ff87'+d(MP+152)+'c3')
    # Do not hold the service ticket across a rendezvous. Manager operations
    # may close slots, so drain APs first. No AP can hold manager authority.
    L('mp_dispatch')
    h('48837b1001');br('85','mp_ticket')
    call('mp_join')
    L('mp_ticket')
    h('b801000000 f0490fc187'+d(MP+128)+'493b87'+d(MP+136));br('84','mp_owned')
    h('f049ff87'+d(MP+144))
    L('mp_wait_ticket');h('f390 493b87'+d(MP+136));br('85','mp_wait_ticket')
    L('mp_owned');h('49837e502f');br('85','mp_sdk')
    h('48ff83d0000000')
    L('mp_sdk');h('53');call('app_dispatch');h('5b f049ff87'+d(MP+136)+'c3')

if __name__=='__main__':
    import argparse,hashlib
    cli=argparse.ArgumentParser(description='Place resident and boot records for R33-G')
    cli.add_argument('--modulus',type=Path,required=True)
    cli.add_argument('--mode',choices=f.MODES,default='reboot')
    cli.add_argument('--output',type=Path,required=True)
    args=cli.parse_args()
    modulus=args.modulus.read_bytes()
    if len(modulus)!=256:cli.error('Expected a 256-byte little-endian public modulus')
    raw,_=image(modulus,args.mode)
    args.output.write_bytes(raw)
    print(len(raw),hashlib.sha256(raw).hexdigest())
