"""R31-J QEMU standard VGA, Bochs DISPI, literal x86-64 byte runtime.
No PCI writes, no BIOS services, no user mappings or guest DMA. The only
MMIO admitted is the exact 640x480x32 linear framebuffer extent. Python
places literal bytes/labels; it does not implement display operations.
"""
import struct
C=0x1a6000;BACK=0x1b0000;PAGES=300;WIDTH=640;HEIGHT=480;PITCH=2560;SIZE=1228800
STATE=8;BDF=16;LFB=24;W=32;H=40;BPP=48;STRIDE=56;LENGTH=64
PRESENTS=72;COPIED=80;RESULT=88;ID=96;ENABLE=104;MAPPED=112;DENIED=120

def emit(a):
    h,L,j=a.h,a.l,a.r
    def d(n):return struct.pack('<I',n&0xffffffff).hex()
    def q(n):return struct.pack('<Q',n&0xffffffffffffffff).hex()
    def br(cc,name):j('0f'+cc,name)
    def go(name):j('e9',name)
    def setc(off,val):h('49c787'+d(C+off)+d(val))
    def store(off):h('498987'+d(C+off))
    def load(off):h('498b87'+d(C+off))
    def cmpc(off,val):h('4983bf'+d(C+off)+f'{val&255:02x}')
    def inc(off):h('49ff87'+d(C+off))
    def status(n):h('48c7c0'+d(n))
    def index(i):h('66bace01 66b8'+struct.pack('<H',i).hex()+' 66ef 66ff c2')
    def read(i):index(i);h('31c0 66ed')
    def write(i,value):index(i);h('66b8'+struct.pack('<H',value).hex()+' 66ef')
    def expect(i,value):read(i);h('3d'+d(value));br('85','display_mode_bad')
    def prologue():h('9c fa 53 55 4154 4155 4156 fc')
    L('display_init');prologue()
    cmpc(0,0);br('85','display_repeat')
    h('498dbf'+d(C)+' 31c0 b900020000 f348ab')
    h('48b8'+b'PZDIS001'.hex());store(0)
    # Validate complete inventory, then find exactly one standard VGA ID.
    h('498db7'+d(0x192000)+' 48b8'+b'PZDEV001'.hex()+' 483906');br('85','display_absent')
    h('48817e2800010000');br('85','display_absent')
    h('4c8b6e08 4d85ed');br('84','display_absent')
    h('4981fd00010000');br('87','display_absent')
    h('498d9f'+d(0x192100)+' 4531f6 31ed')
    L('display_scan');h('817b04'+d(0x11111234));br('85','display_next')
    h('ffc5 4989de')
    L('display_next');h('4883c32c 49ffcd');br('85','display_scan')
    h('83fd00');br('84','display_absent')
    h('83fd01');br('85','display_ambiguous')
    h('418b4608 250000ffff 3d00000003');br('85','display_invalid')
    h('41f7461000007f00');br('85','display_invalid')
    # Both I/O and memory decode must be enabled; type-0 32-bit BAR0.
    h('418b460c 83e003 83f803');br('85','display_invalid')
    h('418b4614 89c1 83e10f 83f908');br('85','display_invalid')
    h('83e0f0 3d00000080');br('82','display_invalid')
    h('3d000000f0');br('87','display_invalid')
    h('a9ffffff00');br('85','display_invalid')
    h('4189c4');store(LFB)
    h('418b06');store(BDF)
    # CPUID.PAT and IA32_PAT entry 3 must be architectural UC (0).
    # Do not globally rewrite the system PAT or rely on reset defaults.
    h('b801000000 0fa2 f7c200000100');br('84','display_invalid')
    h('b977020000 0f32 c1e818 85c0');br('85','display_invalid')
    # Require all framebuffer physical frames to be reserved; none may be
    # allocated, free or mapped RAM. No mutation on rejection.
    h('4489e0 c1e80c 498dbf'+d(0x23000)+' 4801c7 31c0 b9'+d(PAGES)+' f3ae');br('85','display_invalid')
    # Validate existing identity hierarchy and target PD slot; one unused
    # 4KiB PT is sufficient because LFB is 2MiB aligned and size <2MiB.
    h('4489e0 c1e81e c1e00c 498d9f'+d(0x125000)+' 4801c3')
    h('4489e0 c1e815 25ff010000 488d1cc3 48833b00');br('85','display_invalid')
    # Dedicated display PT is outside the four ordinary identity PTs.
    h('4d8daf'+d(0x372000))
    h('4c89ef 31c0 b900020000 f348af');br('85','display_invalid')
    # Proprietary VGA DISPI on the isolated, explicitly admitted QEMU VGA.
    # QEMU std VGA supports current DISPI interface ID B0C5.
    read(0);store(ID);h('3dc5b00000');br('85','display_mode_refused')
    write(4,0);write(1,WIDTH);write(2,HEIGHT);write(3,32)
    write(6,WIDTH);write(8,0);write(9,0);write(4,0x41)
    expect(1,WIDTH);expect(2,HEIGHT);expect(3,32);expect(6,WIDTH)
    expect(8,0);expect(9,0);read(4);store(ENABLE);h('3d41000000');br('85','display_mode_bad')
    # Publish only now, after all checks and hardware mode verification.
    # Exactly 300 contiguous leaves: P,RW,PWT,PCD,NX; supervisor-only.
    h('4c89ef 4c89e0 48ba'+q(0x800000000000001b)+' 4809d0 b9'+d(PAGES))
    L('display_map');h('48ab 480500100000 ffc9');br('85','display_map')
    h('4c89e8 4883c803 488903 0f20d8 0f22d8')
    for off,val in ((W,WIDTH),(H,HEIGHT),(BPP,32),(STRIDE,PITCH),(LENGTH,SIZE),(MAPPED,PAGES),(STATE,1)):
        setc(off,val)
    h('31c0');go('display_done')
    L('display_mode_bad');write(4,0)
    L('display_mode_refused');setc(STATE,2);status(-5);go('display_done')
    L('display_absent');status(-19);go('display_done')
    L('display_ambiguous');status(-17);go('display_done')
    L('display_invalid');status(-22);go('display_done')
    L('display_repeat');status(-22);go('display_denied')
    L('display_present');prologue();cmpc(STATE,1);br('85','display_offline')
    # Backbuffer is normal RAM; copy exactly width*height*4 native pixels
    # into the admitted device. UC stores complete before success publication.
    load(LFB);h('4889c7 498db7'+d(BACK)+' b9'+d(SIZE//8)+' f348a5 0faef8')
    inc(PRESENTS);h('498187'+d(C+COPIED)+d(SIZE)+' 31c0');go('display_done')
    L('display_offline');status(-19)
    L('display_denied');inc(DENIED)
    L('display_done');store(RESULT);h('415e 415d 415c 5d 5b 9d c3')
