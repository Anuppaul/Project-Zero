"""Native Wayland v1 surface and shared-memory transport."""
from program import Program,Image,imm,refuse
import struct
name='wayland-surface'
def words(*v):return struct.pack('<'+'I'*len(v),*v)

def pool():
    # Linux sendmsg, iovec and ancillary SCM_RIGHTS with the actual pool request.
    a=Image();h,j,L=a.h,a.rel,a.label
    for code,cc in [('85ff','88'),('85c9','88'),('85f6','84'),('85d2','84'),('39d6','84'),('81fe000000ff','83'),('81fa000000ff','83'),('418d40ff 3dffff3f00','87')]:
        h(code);j('0f'+cc,'bad')
    h('4883ec70 89742460 c744246400001000 89542468 448944246c')
    h('894c2458 c744245c00000000 48c744244814000000 c744245001000000 c744245401000000')
    h('488d442460 4889442438 48c744244010000000')
    h('31c0 48890424 4889442408 4889442430 488d442438 4889442410 48c744241801000000')
    h('488d442448 4889442420 48c744242818000000 4889e6 ba00400000')
    L('again');h('b82e000000 0f05 4883f8fc');j('0f84','again')
    h('4883c470 c3');refuse(a);return a.finish()

def global_id():
    # Input is the entire registry.global event, including its wire header.
    a=Image();h,j,L=a.h,a.rel,a.label
    for code,cc in [('4885ff','84'),('488d46e8 483de8010000','87'),('4889f0 4801f8','82'),
                    ('833f00','84'),('66837f0400','85'),('0fb74706 39f0','85'),
                    ('837f0800','84'),('8b570c 8d42ff 3deb010000','87'),
                    ('8d4217 83e0fc 39f0','85'),('807c170f00','85'),('837c37fc00','84')]:
        h(code);j('0f'+cc,'bad')
    h('448b4708 4883c710 31c0')
    for tag,iface in enumerate([b'wl_compositor\0',b'wl_shm\0'],1):
        h('83fa%02x'%len(iface));j('0f85','skip'+str(tag))
        j('488d35','iface'+str(tag));h('89d1 f3a6');j('0f85','none')
        h('b8'+imm(tag)+' 48c1e020 4c09c0 c3')
        L('skip'+str(tag))
    L('none');h('31c0 c3');refuse(a)
    L('iface1');a.b.extend(b'wl_compositor\0')
    L('iface2');a.b.extend(b'wl_shm\0')
    return a.finish()

def batch():
    # Output 96 bytes for pool.create_buffer, attach, damage, frame and commit.
    a=Image();h,j,L=a.h,a.rel,a.label
    for code,cc in [('4885ff','84'),('488d4760 4839f8','82'),('85f6','84'),('85d2','84'),
                    ('39f2','84'),('81fe000000ff','83'),('81fa000000ff','83'),('8d41ff 3dfdfffffe','87'),('39ce','84'),('39ca','84'),
                    ('8d4101 39c6','84'),('39c2','84'),
                    ('418d40ff 3dff030000','87'),('418d41ff 3dff030000','87')]:
        h(code);j('0f'+cc,'bad')
    h('8937 c7470400002000 894f08 31c0 89470c 44894710 44894f14 468d148500000000 44895718 c7471c01000000')
    h('895720 c7472401001400 894f28 89472c 894730')
    h('895734 c7473802001800 89473c 894740 44894744 44894f48')
    h('89574c c7475003000c00 ffc1 894f54 895758 c7475c06000800 b860000000 c3')
    refuse(a);return a.finish()

def records(t):return [(277,pool()),(278,global_id()),(279,batch())]

def code():
    a=Program([118,243,277,278,279]);h,j,L,e=a.h,a.rel,a.label,a.ext
    data={}
    def sc(n):h('b8'+imm(n)+' 0f05');a.guard()
    def send(n):
        h('bf03000000 ba'+imm(n)+' 31c9');e(243);a.guard()
    def packet(tag,b,patch=None):
        data[tag]=b;j('488d35',tag)
        if patch is not None:
            h('498d7f20 b9'+imm(len(b))+' f3a4 418b47%02x 41894728 498d7720'%patch)
        send(len(b))
    def bind(tag,iface,offset,new):
        s=iface.encode()+b'\0'
        b=words(0,len(s))+s+b'\0'*(-len(s)%4)+words(1,new)
        packet(tag,words(2,(8+len(b))<<16)+b,offset)
    h('fc 4881ec00040000 4989e7 4c89ff 31c0 b980000000 f348ab')
    # Per-call timeout for inherited AF_UNIX stream. Restrict the event backlog.
    for opt in (20,21):
        h('bf03000000 be01000000 ba'+imm(opt));j('4c8d15','timeout')
        h('41b810000000');sc(54)
    packet('query',words(1,0x000c0001,2,1,0x000c0000,3))
    L('registry');j('e8','next')
    h('83f802');j('0f85','registry.done')
    h('498d7f20 418b7714');e(278);a.guard();j('0f84','registry')
    h('4889c2 48c1ea20 41894497fc');j('e9','registry')
    L('registry.done');h('83f803');j('0f85','fail');h('41817f2400000c00');j('0f85','fail')
    for off in [0,4]:
        h('41837f%02x00'%off);j('0f84','fail')
    bind('comp','wl_compositor',0,4);bind('shm','wl_shm',4,5)
    packet('surface',words(4,0xc0000,6))
    j('488d3d','title');h('be01000000');sc(319);h('4189c4')
    size=128*72*4
    h('4489e7 be'+imm(size));sc(77)
    h('31ff be'+imm(size)+' ba03000000 41ba01000000 4589e0 4531c9');sc(9)
    h('4989c5 bf03000000 be05000000 ba07000000 4489e1 41b8'+imm(size));e(277)
    h('4883f810');j('0f85','fail')
    h('4489e7');sc(3)
    for k,(width,height,accent) in enumerate([(80,48,0x1a7258),(128,72,0x1a7258),(128,72,0xe67831)]):
        # No pool writes until the previous buffer has been released.
        h('4c89ef b8f1f7fb00 b9'+imm(width*height)+' f3ab')
        key='round'+str(k)
        data[key]=words(width,height,8,8,width-16,height-16,8,accent,accent,256,0,2)
        h('4c89ef be'+imm(width*height));j('488d15',key);e(118);a.guard()
        buf=8+2*k
        h('498d7f20 be07000000 ba06000000 b9'+imm(buf)+' 41b8'+imm(width)+' 41b9'+imm(height))
        e(279);a.guard();h('498d7720');send(96)
        h('41c7470800000000 41c7470c'+imm(buf));j('e8','ready')
        packet('del'+str(k),words(buf,0x80000))
    packet('teardown',words(7,0x80001,6,0x80000,1,0xc0000,14))
    L('drain');j('e8','next');h('83f80e');j('0f85','drain');h('41817f2400000c00');j('0f85','fail')
    h('4c89ef be'+imm(size));sc(11);h('bf03000000');sc(3);a.exits()
    L('ready');h('4883ec08')
    L('more');j('e8','next')
    h('412b470c 83f801');j('0f87','more')
    h('8d5002 c1e212 41395724');j('0f85','fail')
    h('410fab4708');j('0f82','fail');h('41837f0803');j('0f85','more')
    h('4883c408 c3')
    L('next');h('4883ec08 41ff4710 41817f1000010000');j('0f87','fail')
    h('bf03000000 498d7720 ba08000000 b901000000');e(243);a.guard()
    h('410fb75726 8d42f8 3df8010000');j('0f87','fail')
    h('a903000000');j('0f85','fail')
    h('41895714 85c0');j('0f84','header')
    h('89c2 bf03000000 498d7728 b901000000');e(243);a.guard()
    L('header');h('418b4720 85c0');j('0f84','fail')
    h('83f801');j('0f85','valid');h('6641837f2401');j('0f85','fail')
    L('valid');h('4883c408 c3')
    L('title');a.b.extend(b'PZ surface\0')
    L('timeout');a.b.extend(words(1,0,0,0))
    for label,raw in data.items():L(label);a.b.extend(raw)
    return a.result()
