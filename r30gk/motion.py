"""Literal scheduler, interpolation and native X11 consumer."""
from byte_layout import Image,imm
import struct
name='motion-window'

def schedule():
    # rdi state [start64,next64,duration32,period32,last64], esi op, rdx now, ecx duration, r8d period
    a=Image();h,j,L=a.h,a.rel,a.label
    h('4885ff');j('0f84','bad');h('488d4720 4839f8');j('0f82','bad')
    h('83fe02');j('0f84','cancel');h('85f6');j('0f84','tick')
    h('83fe01');j('0f85','bad');h('85c9');j('0f84','bad')
    h('4585c0');j('0f84','bad');h('89c9 4589c0 4889d0 4801c8');j('0f82','bad')
    h('488917 48895718 894f10 44894714 4139c8 440f47c1 4c01c2 48895708 31c0 c3')
    L('tick');h('48837f0800');j('0f84','wait')
    h('483b5718');j('0f82','bad');h('483b17');j('0f82','bad')
    h('448b4710 8b4f14 4585c0');j('0f84','bad');h('85c9');j('0f84','bad')
    h('488b07 4c01c0');j('0f82','bad');h('48394708');j('0f87','bad')
    h('48895718 483b5708');j('0f82','wait')
    h('482b17 4c39c2');j('0f83','end')
    # Next phase-locked deadline, skipping over missed intervals.
    h('4989d1 4889d0 31d2 48f7f1 48ffc0 480fafc1 4c39c0 490f47c0 480307 48894708')
    h('4c89c8 48c1e010 31d2 49f7f0 c3')
    L('wait');h('b801000100 c3')
    L('end');h('b800000100');j('e9','off')
    L('cancel');h('b802000100')
    L('off');h('48c7470800000000 c3')
    L('bad');h('48c7c0eaffffff c3')
    return a.finish()

def lerp():
    a=Image();a.h('81fa00000100');a.rel('0f87','bad')
    a.h('89ff 89f6 89d2 b800000100 4829d0 480fafc7 480faff2 4801f0 48c1e810 c3')
    a.label('bad');a.h('48c7c0eaffffff c3')
    return a.finish()

def records(t):return [(225,schedule()),(226,lerp())]
W,H,N=560,264,560*264
def u(*v):return struct.pack("<"+"I"*len(v),*v)
def req(op,minor,data):assert len(data)%4==0;return struct.pack("<BBH",op,minor,1+len(data)//4)+data
def pad(b):return b+b"\0"*(-len(b)%4)
def code():
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[];data={}
    ids=[100,104,105,121,122,118,116,215,225,226,133,177,178]
    z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);neg=lambda x:j("0f88",x);ja=lambda x:j("0f87",x);jb=lambda x:j("0f82",x);go=lambda x:j("e9",x);call=lambda x:j("e8",x)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def svc(i):h("e8");rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h("00000000")
    def checked():h("4885c0");neg("io")
    def put(off,v):h("41c787"+imm(off)+imm(v))
    def load(off):h("418b87"+imm(off))
    def store(off):h("418987"+imm(off))
    def arg(reg,off):h({"rdi":"498dbf","rsi":"498db7","rdx":"498d97"}[reg]+imm(off))
    def nextseq():h("41ff8758000000")
    def emit(name,b,patches=()):
        data[name]=b;j("488d35","d."+name);arg("rdi",0x100);h("b9"+imm(len(b))+" f3a4")
        for dest,src in patches:load(src);store(0x100+dest)
        arg("rsi",0x100);h("ba"+imm(len(b)));call("send");nextseq()
    # frame: win4 gc8 root16 white20 visual24 setup size28 W32 H36 selection40
    # atom protocol44/delete48, seq88, deadline128, cookie 0x300,
    # source0x40000, destination0x1a0000 (max 768x768), stack 4 MiB.
    h("fc 48833c2401");nz("usage");h("4881ec00004000 4989e7")
    h("4c89ff 31c0 b900020000 f348ab")
    put(0,3);put(32,W);put(36,H);put(40,0)
    def asset(i,dest):
        h("488d05");rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h("00000000 498987"+imm(dest))
    asset(177,0xa00);put(0xa08,387272);asset(133,0xa10);put(0xa18,15656)
    asset(178,0x818);put(0x820,427212)
    # Check borrowed FD3 connected stream type/family before any writes.
    put(0x704,4);h("bf03000000 be01000000 ba03000000 4d8d9700070000 4d8d8704070000");sc(55);checked();load(0x704);h("83f804");nz("io");load(0x700);h("83f801");nz("io")
    put(0x710,128);h("bf03000000");arg("rsi",0x720);arg("rdx",0x710);sc(52);checked()
    load(0x710);h("83f802");jb("io");h("3d80000000");ja("io")
    h("410fb78720070000 83f801");z("family");h("83f802");z("family");h("83f80a");nz("io")
    L("family");call("deadline");h("4531f6")
    L("cookie");h("31ff be01000000 498b9780000000");svc(105);checked();h("85c0");z("timeout")
    h("31ff 4b8db43700030000 ba11000000 4429f2");svc(100);checked();h("4885c0");z("cookie.end")
    h("4101c6 4183fe11");z("usage");go("cookie")
    L("cookie.end");h("4183fe10");nz("usage")
    # MIT-MAGIC-COOKIE-1 48-byte setup, exact auth required.
    call("deadline");j("488d35","auth");arg("rdi",0x100);h("b920000000 f3a4");arg("rsi",0x300);h("b910000000 f3a4")
    arg("rsi",0x100);h("ba30000000");call("send");h("31c0 49898700030000 49898708030000 49898720010000 49898728010000")
    arg("rsi",0x200);h("ba08000000");call("recv")
    h("4180bf0002000001");nz("io");h("664183bf020200000b");nz("io")
    h("410fb79706020000 c1e202 83fa20");jb("io");h("81fa00400000");ja("io");h("4189571c");arg("rsi",0x1000);call("recv")
    # little endian RGBX, max request >= 16384 units, root/pixmap format present.
    h("4180bf1610000000");nz("io");h("664181bf121000000040");jb("io")
    h("4180bf1410000000");z("io");h("410fb78710100000 83c003 83e0fc 83c020 410fb69715100000 8d0cd0 83c128 413b4f1c");ja("io")
    # rsi points to first pixmap format; exact 24/32/32 format must occur.
    h("498db40700100000 89d1 4531ed")
    L("formats");h("85c9");z("formats.end");h("803e18");nz("formats.next");h("66817e012020");nz("formats.next");h("41bd01000000")
    L("formats.next");h("4883c608 ffc9");go("formats")
    L("formats.end");h("4585ed");z("io")
    # rsi now first screen, validate root 24 depth and visual masks.
    h("807e2618");nz("io");h("8b06 41894710 8b4608 41894714 8b4620 41894718 440fb66e27 4883c628")
    h("418b471c 498d9c0700100000")
    L("depth");h("4585ed");z("io");h("488d4608 4839d8");ja("io");h("440fb77602 4883c608")
    L("visual");h("4585f6");z("depth.next");h("488d4618 4839d8");ja("io");h("8b06 413b4718");nz("visual.next")
    h("807e0404");nz("io");h("817e080000ff00");nz("io");h("817e0c00ff0000");nz("io");h("817e10ff000000");nz("io");go("visual.ok")
    L("visual.next");h("4883c618 41ffce");go("visual")
    L("depth.next");h("41ffcd");go("depth")
    L("visual.ok");h("418b8708100000 83e003 83f803");nz("io");h("418b8704100000 a903000000");nz("io");h("89c2 83ca01 41895704 89c2 83ca02 41895708")
    # Intern WM atoms, no windows/events exist yet; strict reply sequence.
    for atom,off in (("WM_PROTOCOLS",44),("WM_DELETE_WINDOW",48)):
        b=atom.encode();emit("atom."+atom,req(16,0,struct.pack("<HH",len(b),0)+pad(b)))
        arg("rsi",0x200);h("ba20000000");call("recv")
        h("4180bf0002000001");nz("io");h("410fb78702020000 410fb75758 39d0");nz("io")
        h("4183bf0402000000");nz("io");load(0x208);h("85c0");z("io");store(off)
    load(44);h("413b4730");z("io")
    # Initial keyboard mapping while no window events can interleave.
    h("410fb6871a100000 83f808");jb("io");store(112)
    h("410fb6871b100000 412b4770");jb("io");h("ffc0 3df8000000");ja("io");store(116)
    put(0x100,0x00020065);load(112);h("410fb65774 c1e208 09d0");store(0x104)
    arg("rsi",0x100);h("ba08000000");call("send");nextseq()
    arg("rsi",0x200);h("ba20000000");call("recv")
    h("4180bf0002000001");nz("io");h("410fb78702020000 410fb75758 39d0");nz("io")
    h("410fb68701020000 85c0");z("io");h("83f820");ja("io");store(120)
    h("410faf4774 413b8704020000");nz("io");h("c1e002 3d00800000");ja("io");h("89c2");arg("rsi",0x10000);call("recv")
    emit("window",req(1,0,struct.pack("<IIhhHHHHII",0,0,20,20,W,H,0,1,0,0x802)+u(0,0x28005)),[(4,4),(8,16),(32,20)])
    title=b"Project Zero Motion"
    emit("title",req(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
    emit("protocols",req(18,0,u(0,0,4)+bytes([32,0,0,0])+u(1,0)),[(4,4),(8,44),(24,48)])
    emit("gc",req(55,0,u(0,0,0)),[(4,8),(8,4)])
    emit("map",req(8,0,u(0)),[(4,4)])
    # 0x600 clock, 620 current travel, 624 from, 628 destination
    def run(op):
        svc(104);checked();h('4889c2');arg('rdi',0x600)
        h('be'+imm(op)+' b9'+imm(900000000)+' 41b8'+imm(16666667));svc(225);checked()
    L('event');run(0);h('3d01000100');z('wait')
    h('89c7');svc(116);checked();h('89c2 418bbf24060000 418bb728060000');svc(226);checked()
    h('413b8720060000');z('wait');store(0x620);call('track');call('deadline')
    put(60,104);put(64,24);call('upload')
    L('wait');call('deadline5');h('498b8708060000 4885c0');z('idle');h('49898780000000')
    L('idle');h("bf03000000 be01000000 498b9780000000");svc(105);checked();h("85c0");z("event")
    call("deadline");arg("rsi",0x200);h("ba20000000");call("recv")
    h("410fb68700020000 83e07f")
    for ev,label in ((12,"expose"),(22,"configure"),(2,"key"),(4,"button"),(17,"destroy"),(33,"client")):
        h("83f8"+f"{ev:02x}");z(label)
    for ev in (0,1,35):h("83f8"+f"{ev:02x}");z("io")
    go("event")
    L("expose");load(0x204);h("413b4704");nz("event");h("664183bf1002000000");nz("event");call("draw");go("event")
    L("configure");h("4180bf0002000080");j("0f83","event");load(0x208);h("413b4704");nz("event")
    h("410fb78714020000");store(32);h("410fb78716020000");store(36);call("draw");go("event")
    def eq(n,label):h("3d"+imm(n));z(label)
    L("key");load(0x20c);h("413b4704");nz("event")
    h("410fb68701020000 412b4770");jb("event");h("413b4774");j("0f83","event")
    h("410faf4778 418b848700000100")
    eq(0xff51,'back');eq(0xff53,'forward');eq(32,'stop');go('event')
    L('button');load(0x20c);h('413b4704');nz('event');h('4180bf0102000001');nz('event')
    emit('focus',req(42,1,u(0,0)),[(4,4),(8,0x204)])
    h('410fb7871a020000 2d'+imm(166)+' 83f838');j('0f83','event')
    h('410fb78718020000')
    for x,dest in [(36,'back'),(204,'stop'),(372,'forward')]:
        h('89c1 81e9'+imm(x)+' 81f998000000');jb(dest)
    go('event')
    L('back');put(0x628,0);go('arm')
    L('forward');put(0x628,456)
    L('arm');load(0x620);store(0x624);run(1);go('event')
    L('stop');run(2);go('event')
    L("destroy");load(0x208);h("413b4704");z("quit");go("event")
    L("client");h("4180bf0102000020");nz("event");load(0x204);h("413b4704");nz("event");load(0x208);h("413b472c");nz("event");load(0x20c);h("413b4730");z("quit");go("event")
    L("quit");h("31ff");go("exit");L("usage");h("bf01000000");go("exit")
    L("timeout");h("bf04000000");go("exit");L("io");h("bf03000000");L("exit");sc(60);h("0f0b")
    L("deadline");h("4883ec08");svc(104);h("4883c408");checked();h("b9005ed0b2 4801c8 49898780000000 c3")
    L("deadline5");h("4883ec08");svc(104);h("4883c408");checked();h("48b900f2052a01000000 4801c8 49898780000000 c3")
    for name,mode in (("send",1),("recv",0)):
        L(name);h("4883ec08 bf03000000 b9"+imm(mode)+" 4d8b8780000000");svc(122);h("4883c408 4883f892");z("timeout");checked();h("c3")
    L("draw");h("4883ec08");call("deadline")
    h("4d8da700000400 4c89e7 b8f1f7fb00 b9"+imm(N)+" f3ab")
    ink,muted,accent,light,paper,sel=0x232f3e,0x4b5970,0x196957,0xe3eae9,0xffffff,0xbce7d5
    def box(x,y,w,ht,col,r=8,dynamic=False):
        tag='box'+str(len(data));data[tag]=u(W,H,x,y,w,ht,r,col,col,256,0,2)
        j('488d15','d.'+tag)
        if dynamic:
            h("4889d6");arg("rdi",0x900);h("b906000000 f348a5");load(0x620);h("83c018");store(0x910);arg("rdx",0x900)
        h("4c89e7 be"+imm(N));svc(118);checked()
    def text(x,y,content,color=ink,index=None):
        tag='label'+str(len(data))
        words=[content] if index is None else content
        assert all(len(v.encode())<32 for v in words)
        data[tag]=b''.join(u(len(v.encode()))+v.encode().ljust(32,b'\0') for v in words)
        j("488d0d","d."+tag)
        if index is not None:
            load(index);h("6bc024 4801c1")
        h('448b01 4883c104')
        for off,v in enumerate((W,H,x,y,color,256)):put(0x800+4*off,v)
        h("4c89e7 be"+imm(N));arg("rdx",0x800);h("4d8d8f000a0000");svc(215);checked()
    text(36,62,'Smooth transition')
    for x,title,dx in [(36,'Back',38),(204,'Stop',40),(372,'Forward',12)]:
        box(x,166,152,56,accent if x==372 else light,12)
        text(x+dx,205,title,paper if x==372 else ink)
    call('track')
    for y in range(0,H,24):
        put(60,y);put(64,24);call('upload')
    h('4883c408 c3')
    L('track');h('4883ec08 4d8da700000400')
    box(40,104,480,24,light,12)
    box(40,104,24,24,accent,12,True)
    h('4883c408 c3')
    L('upload');h('4883ec08')
    arg('rdi',0x100);h('418b7704 418b5708 b9'+imm(W+(24<<16)));load(60);h('c1e010 4189c0');svc(121);checked()
    arg('rsi',0x100);h('ba18000000');call('send');nextseq()
    load(60);h('69c0'+imm(W)+' 498db48700000400 ba'+imm(W*24*4));call('send')
    h('4883c408 c3')
    L("auth");a.b.extend(bytes.fromhex("6c000b000000120010000000")+pad(b"MIT-MAGIC-COOKIE-1"))
    for n,b in data.items():L("d."+n);a.b.extend(b)
    return a.finish(),rs,ids
