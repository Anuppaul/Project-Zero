"""Reuse R30-B native X11 transport and upload loop for navigation."""
import struct
from byte_layout import Image,imm
W,H,N=640,544,640*544
def u(*v):return struct.pack("<"+"I"*len(v),*v)
def req(op,minor,data):assert len(data)%4==0;return struct.pack("<BBH",op,minor,1+len(data)//4)+data
def pad(b):return b+b"\0"*(-len(b)%4)
def code():
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[];data={}
    ids=[100,104,105,120,121,122,118,213,215,217,219,220,221,133,177,178]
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
    put(0,3);put(32,W);put(36,H);put(40,3)
    # Focus 40, overlay 68, choice records, grid and mapped pointer.
    TAB,DROP,MENU,MODAL,G,X,Y=0x600,0x610,0x620,0x630,0x640,0x660,0x664
    def asset(i,dest):
        h("488d05");rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h("00000000 498987"+imm(dest))
    asset(177,0xa00);put(0xa08,387272);asset(133,0xa10);put(0xa18,15656)
    asset(178,0x818);put(0x820,427212)
    for off,words in [(TAB,[2,1,0,1]),(DROP,[2,0,0,0]),(MENU,[3,0,0,0]),(MODAL,[2,0,0,0]),(G,[12,6,2,0,0,0])]:
        for i,v in enumerate(words):put(off+i*4,v)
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
    title=b"Project Zero Navigator"
    emit("title",req(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
    emit("protocols",req(18,0,u(0,0,4)+bytes([32,0,0,0])+u(1,0)),[(4,4),(8,44),(24,48)])
    emit("gc",req(55,0,u(0,0,0)),[(4,8),(8,4)])
    emit("map",req(8,0,u(0)),[(4,4)])
    # Event wait repeated with 5s idle deadline; disconnect/HUP handled
    # by exact nonblocking recv with separate 3s framing deadline.
    L("event");call("deadline5");h("bf03000000 be01000000 498b9780000000");svc(105);checked();h("85c0");z("event")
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
    def hit(x,y,w,ht,cols,rows):
        h("418bbf"+imm(X)+" 418bb7"+imm(Y)+" ba"+imm(x)+" b9"+imm(y)+" 41b8"+imm(w+ht*65536)+" 41b9"+imm(cols+rows*65536));svc(221);h("4885c0")
    def action(op):
        arg("rdi",G);h("be"+imm(op))
        if op!=9:h("31d2 31c9")
        svc(219);checked();go("refresh")
    def choose(off,op):
        arg("rdi",off);h("be"+imm(op))
        if op!=6:h("31d2")
        svc(220);checked()
    L("button");load(0x20c);h("413b4704");nz("event")
    for dim,ev,dest,size in [(32,0x218,X,W),(36,0x21a,Y,H)]:
        load(dim);h("85c0");z("event");h("3d00030000");ja("event")
        h("89c6 410fbfbf"+imm(ev)+" ba"+imm(size));svc(217);checked();store(dest)
    h("4180bf0102000001");nz("wheel")
    emit("focus",req(42,1,u(0,0)),[(4,4),(8,0x204)])
    load(68)
    for i in (1,2,3):eq(i,"pop.hit"+str(i))
    hit(24,20,132,56,2,1);neg("dropdown");put(40,0);go("tab.pick")
    L("dropdown");hit(308,20,154,56,1,1);j("0f89","open1")
    hit(480,20,136,56,1,1);j("0f89","open2")
    hit(32,152,270,56,2,6);neg("track")
    h("89c2 c1ea10 0fb7c8 4183bf"+imm(TAB+4)+"00");nz("cell");h("31c9")
    L("cell");put(40,3);action(9)
    L("track");hit(580,152,36,168,1,2);neg("event");put(40,3);h("85c0");z("grid7");go("grid8")
    L("wheel");load(68);h("85c0");nz("event")
    hit(32,152,584,336,1,1);neg("event")
    h("4180bf0102000004");z("grid10");h("4180bf0102000005");z("grid11");go("event")
    for i,box in enumerate([(308,80,154,54,1,2),(372,80,244,54,1,3),(136,286,184,60,2,1)],1):
        L("pop.hit"+str(i));hit(*box);neg("event" if i==3 else "cancel")
        h("89c2")
        if i<3:h("c1ea10")
        go("pop6")
    L("key");load(0x20c);h("413b4704");nz("event")
    h("410fb68701020000 412b4770");jb("event");h("413b4774");j("0f83","event")
    h("410faf4778 418b848700000100")
    h("41837f4400");z("base.keys")
    for k,l in [(0xff1b,"cancel"),(0xff51,"pop2"),(0xff52,"pop2"),(0xff53,"pop3"),(0xff54,"pop3"),(0xff0d,"pop4"),(32,"pop4"),(0xff09,"pop3")]:eq(k,l)
    go("event")
    L("base.keys");eq(0xff09,"tab.key")
    h("41837f2800");z("tab.keys");h("41837f2803");nz("trigger")
    for op,k in enumerate([0xff52,0xff54,0xff51,0xff53,0xff50,0xff57,0xff55,0xff56],1):eq(k,"grid"+str(op))
    go("event")
    L("trigger");eq(32,"open.focus");eq(0xff0d,"open.focus");eq(0xff54,"open.focus");go("event")
    L("open.focus");load(40);eq(1,"open1");go("open2")
    L("tab.key");h("bf0f000000 418b7728 410fb7971c020000 83e201");svc(213);checked();store(40);go("refresh")
    L("tab.keys");eq(0xff51,"switch");eq(0xff53,"switch");go("event")
    L("switch");load(TAB+4);h("83f001")
    L("tab.pick");h("89c2");choose(TAB,6);store(G+8);put(G+16,0);go("refresh")
    for i in range(1,12):
        if i!=9:L("grid"+str(i));action(i)
    for i,off in enumerate([DROP,MENU,MODAL],1):
        L("open"+str(i))
        if i<3:put(40,i)
        else:put(MODAL+4,0);put(MODAL+12,0)
        choose(off,1);put(68,i);go("refresh")
    L("cancel");go("pop5")
    for op in range(2,7):
        L("pop"+str(op));h("be"+imm(op))
        if op!=6:h("31d2")
        go("popup")
    L("popup");h("41897748");load(68);h("c1e004 498dbc07"+imm(TAB));svc(220);checked()
    h("4189c2");load(68);h("4585d2");z("pop.idle")
    put(68,0);eq(1,"grid5");eq(3,"decision")
    h("4489d0");eq(1,"grid5");eq(2,"grid6");go("open3")
    L("decision");h("4183fa02");nz("refresh")
    put(G+16,0);put(DROP+4,0);put(DROP+12,0);put(40,3)
    h("ba01000000");choose(TAB,6);store(G+8);go("grid5")
    L("pop.idle");h("41837f4805");nz("refresh");put(68,0)
    L("refresh");call("draw");go("event")
    L("destroy");load(0x208);h("413b4704");z("quit");go("event")
    L("client");h("4180bf0102000020");nz("event");load(0x204);h("413b4704");nz("event");load(0x208);h("413b472c");nz("event");load(0x20c);h("413b4730");z("quit");go("event")
    L("quit");h("31ff");go("exit");L("usage");h("bf01000000");go("exit")
    L("timeout");h("bf04000000");go("exit");L("io");h("bf03000000");L("exit");sc(60);h("0f0b")
    L("deadline");h("4883ec08");svc(104);h("4883c408");checked();h("b9005ed0b2 4801c8 49898780000000 c3")
    L("deadline5");h("4883ec08");svc(104);h("4883c408");checked();h("48b900f2052a01000000 4801c8 49898780000000 c3")
    for name,mode in (("send",1),("recv",0)):
        L(name);h("4883ec08 bf03000000 b9"+imm(mode)+" 4d8b8780000000");svc(122);h("4883c408 4883f892");z("timeout");checked();h("c3")
    # Draw native source, resize to current window, upload strips within one 3s deadline.
    L("draw");h("4883ec08");call("deadline")
    for off in (32,36):
        load(off);h("85c0");z("blank");h("3d00030000");ja("blank")
    h("4d8da700000400 4c89e7 b8f1f7fb00 b9"+imm(N)+" f3ab")
    ink,muted,accent,light,paper,sel=0x232f3e,0x4b5970,0x196957,0xe3eae9,0xffffff,0xbce7d5
    titles=['Spring','Autumn']
    names=['Iris','Tulip','Orchid','Lily','Rose','Poppy','Daisy','Lotus','Aster','Peony','Lilac','Jasmine']
    counts=['%d stems'%v for v in (18,24,9,16,32,22,19,13,28,31,16,23,30,8,14,20,12,15,34,27,12,18,17,10)]
    def box(x,y,w,ht,col,r=8,dynamic=False):
        tag='box'+str(len(data));data[tag]=u(W,H,x,y,w,ht,r,col,col,256,0,2)
        j('488d15','d.'+tag)
        if dynamic:
            h('4889d6');arg('rdi',0x900);h('b906000000 f348a5');load(G+20);h('6bc01c 0598000000');store(0x90c);arg('rdx',0x900)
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
    def when(off,n,fn):
        tag='skip'+str(len(a.b));load(off);h("3d"+imm(n));nz(tag);fn();L(tag)
    box(24,20,264,56,light)
    for i,t in enumerate(['List','Table']):
        x=24+132*i
        when(TAB+4,i,lambda:box(x,20,132,56,sel))
        text(x+26,60,t)
    box(308,20,154,56,light);text(315,60,titles,ink,DROP+4)
    for t in range(5):box(439+t,45+2*t,12-2*t,2,muted,0)
    box(480,20,136,56,light);text(505,60,'Menu')
    for i,(x,y,w) in enumerate([(24,80,264),(308,80,154),(480,80,136),(32,498,540)]):
        when(40,i,lambda:box(x,y,w,4,accent,1))
    text(46,132,['Flowers','Flower'],muted,TAB+4)
    when(TAB+4,1,lambda:text(316,132,'Stock',muted))
    box(32,152,540,336,paper)
    for i in range(6):
        y=152+56*i
        load(G+20);h('83c0%02x'%i);store(0x680)
        if i%2:box(32,y,540,56,0xf2f5f4,0)
        load(G+12);h('413b8780060000');nz('other'+str(i))
        box(32,y,540,56,sel,0)
        when(TAB+4,1,lambda:when(G+16,0,lambda:box(32,y,270,4,accent,0)))
        when(G+16,1,lambda:box(302,y,270,4,accent,0))
        L('other'+str(i))
        load(DROP+4);h('6bc00c 41038780060000');store(0x684)
        text(46,y+39,names+names[::-1],ink,0x684)
        when(TAB+4,1,lambda:text(316,y+39,counts,ink,0x684))
    box(590,152,16,336,light);box(590,152,16,168,accent,8,True)
    for overlay,off,x,w,items in [(1,DROP,308,154,titles),(2,MENU,372,244,['First row','Last row','Reset view'])]:
        load(68);h('83f8%02x'%overlay);nz('no'+str(overlay))
        box(x-5,75,w+10,54*len(items)+10,accent)
        for i,t in enumerate(items):
            y=80+i*54
            box(x,y,w,54,paper,0)
            when(off+12,i,lambda:box(x,y,w,54,sel,0))
            text(x+12,y+39,t)
        L('no'+str(overlay))
    load(68);h('83f803');nz('painted')
    box(98,174,444,210,ink,18);box(104,180,432,198,paper,14)
    text(222,248,'Reset view?')
    for i,t in enumerate(['Cancel','Reset']):
        x=136+i*184
        box(x,286,184,60,light)
        when(MODAL+12,i,lambda:box(x,286,184,60,sel))
        text(x+34,327,t)
    L('painted')
    # resize args packed source W,H,dest W,H. count exact.
    arg("rdi",0x1a0000);load(32);h("410faf4724 89c6 4c89e2 b9"+imm(N))
    load(36);h("48c1e030 4989c0");load(32);h("48c1e020 4909c0 49b9"+struct.pack("<Q",W|(H<<16)).hex()+" 4d09c8");svc(120);checked()
    put(60,0)
    L("strip");load(36);h("412b473c 83f810");j("0f86","strip.height");h("b810000000")
    L("strip.height");store(64);h("c1e010 410b4720 89c1")
    arg("rdi",0x100);h("418b7704 418b5708");load(60);h("c1e010 4189c0");svc(121);checked()
    arg("rsi",0x100);h("ba18000000");call("send");nextseq()
    load(60);h("410faf4720 498db48700001a00");load(64);h("410faf4720 8d148500000000");call("send")
    load(60);h("41034740");store(60);h("413b4724");jb("strip");go("draw.end")
    L("blank");emit("clear",req(61,0,u(0)+struct.pack("<hhHH",0,0,0,0)),[(4,4)])
    L("draw.end");h("4883c408 c3")
    L("auth");a.b.extend(bytes.fromhex("6c000b000000120010000000")+pad(b"MIT-MAGIC-COOKIE-1"))
    for n,b in data.items():L("d."+n);a.b.extend(b)
    return a.finish(),rs,ids
