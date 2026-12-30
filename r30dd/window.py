"""Native editable X11 surface; direct instruction bytes, no runtime Xlib."""
import sys,struct,subprocess,tarfile
from pathlib import Path
from byte_layout import Image,imm
SIZE,SHAPE_SIZE,MASK_SIZE,LB_SIZE=15656,387272,427212,29656
W,H,N=640,544,640*544
VX,VY,VW,VH=24,78,592,128
ORIGIN,BASELINE,MAX_WIDTH=32,42,528
SW,SH=1024,64
def u(*v):return struct.pack("<"+"I"*len(v),*v)
def req(op,minor,data):assert len(data)%4==0;return struct.pack("<BBH",op,minor,1+len(data)//4)+data
def pad(b):return b+b"\0"*(-len(b)%4)
def rect(x,y,w,h,r,a,b=None,o=256,axis=2):return [W,H,x,y,w,h,r,a,a if b is None else b,o,0,axis]
# Theme slots: background, panel, field, ink, accent, selection, action, muted
THEMES=(0xfff7ec,0xfffdf8,0xede7f6,0x382f48,0x7451a1,0xc5b6e5,0xe0d2f4,0x69567c,
        0x101922,0x1b2934,0x233746,0xf5f7fa,0x66dbcc,0x396578,0x314c60,0xb5d4e0)
# Widget records and chart state are disjoint from the text editor.
REC,EV,GRAPH=0x8d00,0x8c40,0x8f00
CW,CH=288,224
RECORDS=[
 (1,2,24,78,592,128,0,0),(1,0,270,20,176,50,0,0),(4,0,548,26,66,36,0,0),
 (2,0,32,235,32,32,1,0),(3,0,32,290,32,32,1,1),(3,0,160,290,32,32,0,1),
 (5,0,32,387,232,26,65,100),(1,0,304,244,CW,CH,0,0),
 (1,1,32,460,232,50,0,0),(6,0,32,428,232,10,65,100),(7,0,288,222,320,284,0,0)]
BOXES=[(0,0,W,H,0,0),(16,12,608,516,16,1)]
LABELS=[(32,54,3,'Notes বাংলা'),(289,54,3,'Select all'),(465,54,3,'Dark'),
        (78,263,3,'Highlight'),(76,318,3,'Bar'),(204,318,3,'Line'),
        (32,373,3,'Sample value'),(79,495,7,'Disabled')]
def val(i):return REC+i*32+24
def code():
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[];data={}
    ids=[100,104,105,118,120,121,122,209,210,211,212,217,218,214,215,216,135,182,181,149,150,151,167,183,184,133,177,178,161]
    z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);neg=lambda x:j("0f88",x);ja=lambda x:j("0f87",x);jb=lambda x:j("0f82",x);go=lambda x:j("e9",x);call=lambda x:j("e8",x)
    def sc(n):h("b8"+imm(n)+" 0f05")
    def svc(i):h("e8");rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h("00000000")
    def ext(op,i,offset=0):h(op);rs.append((0,len(a.b),ids.index(i)+1,offset,1,0));h("00000000")
    def checked():h("4885c0");neg("io")
    def put(off,v):h("41c787"+imm(off)+imm(v))
    def load(off):h("418b87"+imm(off))
    def store(off):h("418987"+imm(off))
    def arg(reg,off):h({"rdi":"498dbf","rsi":"498db7","rdx":"498d97","rcx":"498d8f","r8":"4d8d87"}[reg]+imm(off))
    def nextseq():h("41ff8758000000")
    def emit(name,b,patches=()):
        data[name]=b;j("488d35","d."+name);arg("rdi",0x100);h("b9"+imm(len(b))+" f3a4")
        for dest,src in patches:load(src);store(0x100+dest)
        arg("rsi",0x100);h("ba"+imm(len(b)));call("send");nextseq()
    # frame: win4 gc8 root16 white20 visual24 setup size28 W32 H36 phase40
    # atom protocol44/delete48, seq88, deadline128, cookie 0x300,
    # source0x40000, destination0x1a0000 (max 768x768), row scratch0x380000, stack 4 MiB.
    h("fc 48833c2401");nz("usage");h("4881ec00004000 4989e7")
    h("4c89ff 31c0 b900020000 f348ab")
    put(0x8c00,0);put(0x8c04,0);put(0,3);put(32,W);put(36,H);put(0x8820,0)
    j("488d35","records");arg("rdi",REC);h("b9"+imm(len(RECORDS)*4)+" f348a5")
    j("488d35","chart");arg("rdi",GRAPH);h("b908000000 f348a5")
    put(0x8c50,0);put(0x8c54,0)
    arg("rdi",0x9000);h("31c0 b904010000 f348ab")
    ext("488d05",177);h("498987008a0000");put(0x8a08,SHAPE_SIZE);put(0x8a0c,0)
    ext("488d05",133);h("498987108a0000");put(0x8a18,SIZE);put(0x8a1c,0)
    put(0x8a30,MAX_WIDTH);put(0x8a34,0);ext("488d05",161);h("498987388a0000");put(0x8a40,LB_SIZE);put(0x8a44,0);put(0x8b20,0);put(0x8b18,0xffffffff)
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
    for atom,off in (("WM_PROTOCOLS",44),("WM_DELETE_WINDOW",48),("CLIPBOARD",96),("UTF8_STRING",100),("TARGETS",104),("PZ_EDITOR_PASTE",124)):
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
    h("410faf4774 413b8704020000");nz("io");h("c1e002 3d00800000");ja("io");h("89c2");arg("rsi",0xa000);call("recv")
    emit("window",req(1,0,struct.pack("<IIhhHHHHII",0,0,20,20,W,H,0,1,0,0x802)+u(0,0x2810d)),[(4,4),(8,16),(32,20)])
    title=b"Project Zero Controls"
    emit("title",req(18,0,u(0,39,31)+bytes([8,0,0,0])+u(len(title))+pad(title)),[(4,4)])
    emit("protocols",req(18,0,u(0,0,4)+bytes([32,0,0,0])+u(1,0)),[(4,4),(8,44),(24,48)])
    emit("gc",req(55,0,u(0,0,0)),[(4,8),(8,4)])
    emit("map",req(8,0,u(0)),[(4,4)]);call("draw")
    # Event wait repeated with 5s idle deadline; disconnect/HUP handled
    # by exact nonblocking recv with separate 3s framing deadline.
    L("event");call("deadline5");h("bf03000000 be01000000 498b9780000000");svc(105);checked();h("85c0");nz("event.read");load(0x8820);h("83f802");z("timeout");put(0x8820,0);go("event")
    L("event.read");call("deadline");arg("rsi",0x200);h("ba20000000");call("recv")
    h("410fb68700020000 83e07f")
    for ev,label in ((12,"expose"),(22,"configure"),(4,"button"),(5,"release"),(6,"motion"),(2,"key"),(17,"destroy"),(33,"client"),(29,"selection.clear"),(30,"selection.request"),(31,"selection.notify"),(1,"reply")):
        h("83f8"+f"{ev:02x}");z(label)
    for ev in (0,35):h("83f8"+f"{ev:02x}");z("io")
    go("event")
    L("expose");load(0x204);h("413b4704");nz("event");h("664183bf1002000000");nz("event");call("draw");go("event")
    L("configure");put(0x8b20,0);h("4180bf0002000080");j("0f83","event");load(0x208);h("413b4704");nz("event")
    put(EV,5);put(EV+4,0);put(EV+8,0);call("dispatch")
    h("410fb78714020000");store(32);h("410fb78716020000");store(36);call("draw");go("event")
    L("button");load(0x20c);h("413b4704");nz("event");h("4180bf0102000003");z("quit")
    h("4180bf0102000004");z("wheel");h("4180bf0102000005");z("wheel")
    h("4180bf0102000001");nz("event")
    emit("focus",req(42,1,u(0,0)),[(4,4),(8,0x204)])
    # Focus, then place caret only in the editable viewport. Shift keeps anchor.
    load(0x8820);h("85c0");nz("event");put(0x8b20,0)
    for off in (32,36):
        load(off);h("85c0");z("event");h("3d00030000");ja("event")
    put(EV,1);call("pointer");load(0x8c00);h("85c0");nz("refresh")
    call("mouse.pick");store(0x9004);h("6641f7871c0200000100");nz("button.keep");store(0x9008)
    L("button.keep");put(0x8b38,0);put(0x8b20,1);call("draw");go("event")
    L("wheel");
    for off in (32,36):
        load(off);h("85c0");z("event");h("3d00030000");ja("event")
    h("4180bf0102000005");z("wheel.down")
    L("wheel.up");load(0x8820);h("85c0");nz("event");load(0x8b34);h("83e840");j("0f89","wheel.set");h("31c0");go("wheel.set")
    L("wheel.down");load(0x8820);h("85c0");nz("event");load(0x8b04);h("ffc8 48c1e004 418b840704600200 ffc0 c1e006 2d"+imm(VH));j("0f89","wheel.max");h("31c0")
    L("wheel.max");h("418b97348b0000 83c240 39c2 0f42c2")
    L("wheel.set");store(0x8b34);put(0x8b38,1);call("draw");go("event")
    L("motion");load(0x8c50);h("85c0");z("event");load(0x20c);h("413b4704");nz("event")
    put(EV,3);call("pointer");load(0x8b20);h("85c0");z("refresh")
    call("mouse.pick");store(0x9004);put(0x8b38,0);go("refresh")
    L("release");h("4180bf0102000001");nz("event");load(0x8c50);h("85c0");z("event")
    load(0x20c);h("413b4704");nz("event");put(EV,2);call("pointer")
    load(0x8b20);h("85c0");z("released");put(0x8b20,0);call("mouse.pick");store(0x9004);put(0x8b38,0);go("refresh")
    L("released");load(0x8c54);h("3d02000100");z("select");h("3d08000100");nz("refresh")
    load(EV+4);h("2d30010000 4189c0 b901000000");go("pick.chart")
    L("refresh");call("draw");go("event")
    L("key");load(0x8c50);h("85c0");nz("event")
    for off in (32,36):
        load(off);h("85c0");z("event");h("3d00030000");ja("event")
    load(0x8820);h("85c0");nz("event");load(0x20c);h("413b4704");nz("event")
    h("410fb68701020000 412b4770");jb("event");h("413b4774");j("0f83","event")
    h("410faf4778 498d8c87 00a00000 8b39 410fb7b71c020000")
    # Shift and CapsLock handling for basic two-level keymap; Bengali UCS keysyms passed through.
    h("f7c601000000");z("key.caps");h("41837f7802");jb("key.caps");h("8b4104 85c0");z("key.caps");h("89c7")
    L("key.caps");h("f7c602000000");z("key.map");h("83ff61");jb("key.upper");h("83ff7a");ja("key.upper");h("83ef20");go("key.map")
    L("key.upper");h("83ff41");jb("key.map");h("83ff5a");ja("key.map");h("83c720")
    L("key.map");store_key=0x8c58;h("4189bf"+imm(store_key)+" 31d2 4183bf008c000000 0f95c2");svc(216)
    for tag,k in ((-1,1),(-2,2),(-3,3)):
        h("483d"+imm(tag));z("control."+str(k))
    h("4885c0");nz("edit")
    load(0x8c00);h("83f806");z("arrows");h("83f807");nz("event")
    L("arrows");load(store_key)
    for k,sym in enumerate((0xff51,0xff53,0xff50,0xff57),5):
        h("3d"+imm(sym));z("control."+str(k))
    go("event")
    for k in (1,2,3,5,6,7,8):
        L("control."+str(k))
        if k>=5:
            load(0x8c00);h("83f807");nz("widget."+str(k))
            h("4531c0 b9"+imm(k-3));go("pick.chart");L("widget."+str(k))
        put(EV,4);put(EV+4,k);put(EV+8,0);call("dispatch")
        load(0x8c54);h("3d02000100");z("select");go("refresh")
    L("pick.chart");h("bf08000000 418bb7"+imm(GRAPH+20)+" ba"+imm(CW));svc(211);checked();store(GRAPH+20)
    h("418b8487"+imm(GRAPH+32));store(val(6));go("refresh")
    L("select");put(0x9008,0);load(0x8b10);h("ffc8 418b84c704f00200");store(0x9004);put(0x8b18,0xffffffff);put(0x8b38,0);call("draw");go("event")
    L("edit")
    h("4889c2 48c1e820");store(0x8800)
    h("89d0 25ff000000");store(0x8804)
    h("89d1 c1e908 83e101 41898f08880000")
    h("c1ea10 81e2ff000000 4189970c880000")
    load(0x8804);h("83f80c");z("vertical.up");h("83f80d");z("vertical.down")
    # Copy/cut takes ownership only if selection was nonempty. Paste uses local
    # owned selection or bounded external UTF8_STRING conversion.
    put(0x8810,0);load(0x8804);h("83f809");z("key.copy.check");h("83f80a");nz("key.action")
    L("key.copy.check");load(0x9004);h("413b8708900000");z("key.action");put(0x8810,1)
    L("key.action");load(0x8804);h("83f80b");nz("key.args");load(108);h("85c0");z("paste.external")
    L("key.args");h("31c0 498987208a0000");load(0x880c);h("498987288a0000 85c0");z("key.invoke");h("498d8700880000 498987208a0000")
    L("key.invoke");arg("rdi",0x9000);h("be20080000 418b9704880000 418b8f08880000 4d8d87008a0000 41b948000000");svc(184);h("4885c0");neg("event")
    load(0x8804);h("83f809");z("key.keep");put(0x8b18,0xffffffff);put(0x8b38,0)
    L("key.keep");load(0x8810);h("85c0");z("key.draw")
    emit("owner",req(22,0,u(0,0,0)),[(4,4),(8,96),(12,0x204)])
    put(108,1)
    L("key.draw");call("draw");go("event")
    L("vertical.up");h("b8c0ffffff");go("vertical")
    L("vertical.down");h("b840000000")
    L("vertical");store(0x8b3c);load(0x8b18);h("48c1e004 498d840700600200 448b4008 448b4804 41c1e106 45038f3c8b0000 4d63c0 4d63c9")
    arg("rdi",0x26000);h("418bb7048b0000 31d2 31c9");svc(149);checked();call("stop.scalar");store(0x9004)
    load(0x8808);h("85c0");nz("vertical.draw");load(0x9004);store(0x9008)
    L("vertical.draw");put(0x8b38,0);call("draw");go("event")
    L("paste.external");load(0x204);store(0x8824)
    # ConvertSelection: bounded one outstanding request, timestamp correlated.
    call("deadline");emit("convert",req(24,0,u(0,0,0,0,0)),[(4,4),(8,96),(12,100),(16,124),(20,0x8824)])
    put(0x8820,1);go("event")
    L("selection.notify");load(0x8820);h("83f801");nz("event")
    load(0x204);h("413b8724880000");nz("event");load(0x208);h("413b4704");nz("event")
    load(0x20c);h("413b4760");nz("event");load(0x210);h("413b4764");nz("event")
    load(0x214);h("85c0");z("paste.refuse");h("413b477c");nz("paste.refuse")
    call("deadline");emit("getpaste",req(20,1,u(0,0,0,0,256)),[(4,4),(8,124),(12,100)])
    load(88);store(0x8828);put(0x8820,2);go("event")
    L("reply");load(0x8820);h("83f802");nz("io")
    h("410fb78702020000 410fb79728880000 39d0");nz("io")
    # Drain bounded data before validating property format/type and exact length.
    load(0x204);h("3d00010000");ja("io");h("c1e002");store(0x882c);h("85c0");z("paste.data")
    h("89c2");arg("rsi",0x3000);call("recv")
    L("paste.data");put(0x8820,0)
    h("4180bf0102000008");nz("event");load(0x208);h("413b4764");nz("event")
    load(0x20c);h("85c0");nz("event");load(0x210);h("3d00040000");ja("event")
    h("83c003 83e0fc 413b872c880000");nz("event")
    h("498d8700300000 498987208a0000 418b8710020000 498987288a0000")
    arg("rdi",0x9000);h("be20080000 ba06000000 31c9 4d8d87008a0000 41b948000000");svc(184);h("4885c0");neg("event")
    put(0x8b18,0xffffffff);put(0x8b38,0);call("draw");go("event")
    L("paste.refuse");put(0x8820,0);go("event")
    L("selection.clear");load(0x208);h("413b4704");nz("event");load(0x20c);h("413b4760");nz("event");put(108,0);go("event")
    L("selection.request");call("deadline")
    load(108);h("85c0");z("event");load(0x208);h("413b4704");nz("event");load(0x210);h("413b4760");nz("event")
    load(0x20c);h("85c0");z("event")
    load(0x218);h("85c0");nz("sel.property");load(0x214)
    L("sel.property");store(0x8814)
    load(0x214);h("413b4764");z("sel.utf8");h("413b4768");z("sel.targets");go("sel.refuse")
    L("sel.targets")
    emit("targets",req(18,0,u(0,0,4)+bytes([32,0,0,0])+u(2,0,0)),[(4,0x20c),(8,0x8814),(24,104),(28,100)])
    go("sel.notify")
    L("sel.utf8")
    # Build ChangeProperty total length, zero padding, copy selected UTF-8.
    j("488d35","d.utf8");arg("rdi",0x2000);h("b918000000 f3a4");load(0x20c);store(0x2004);load(0x8814);store(0x2008);load(100);store(0x200c)
    load(0x900c);store(0x2014);h("83c003 83e0fc 83c018");store(0x8818);h("c1e802 6641898702200000")
    arg("rdi",0x2018);h("31c0 b900010000 f3ab");arg("rsi",0x9420);arg("rdi",0x2018);h("418b8f0c900000 f3a4")
    arg("rsi",0x2000);h("418b9718880000");call("send");nextseq();go("sel.notify")
    L("sel.refuse");put(0x8814,0)
    L("sel.notify")
    emit("notify",req(25,0,u(0,0)+bytes([31,0,0,0])+u(0,0,0,0,0,0,0)),[(4,0x20c),(16,0x204),(20,0x20c),(24,0x210),(28,0x214),(32,0x8814)])
    go("event")
    L("destroy");load(0x208);h("413b4704");z("quit");go("event")
    L("client");h("4180bf0102000020");nz("event");load(0x204);h("413b4704");nz("event");load(0x208);h("413b472c");nz("event");load(0x20c);h("413b4730");z("quit");go("event")
    L("quit");h("31ff");go("exit");L("usage");h("bf01000000");go("exit")
    L("timeout");h("bf04000000");go("exit");L("io");h("bf03000000");L("exit");sc(60);h("0f0b")
    L("deadline");h("4883ec08");svc(104);h("4883c408");checked();h("b9005ed0b2 4801c8 49898780000000 c3")
    L("deadline5");h("4883ec08");svc(104);h("4883c408");checked();h("48b900f2052a01000000 4801c8 49898780000000 c3")
    for name,mode in (("send",1),("recv",0)):
        L(name);h("4883ec08 bf03000000 b9"+imm(mode)+" 4d8b8780000000");svc(122);h("4883c408 4883f892");z("timeout");checked();h("c3")
    # Draw native source, resize to current window, upload strips within one 3s deadline.
    # Scale signed pointer coordinates. A configure event cancels capture.
    L("pointer");h("4883ec08")
    for off,dim,dst,extent in [(0x218,32,EV+4,W),(0x21a,36,EV+8,H)]:
        h("410fbfbf"+imm(off)+" 418bb7"+imm(dim)+" ba"+imm(extent));svc(217);checked();store(dst)
    h("4883c408")
    L("dispatch");h("4883ec08");arg("rdi",REC);h("be"+imm(len(RECORDS)));arg("rdx",EV)
    h("4889f9 41b8"+imm(len(RECORDS)));svc(209);checked();store(0x8c54)
    put(0x8c00,0xffffffff);put(0x8c50,0)
    for i in range(8):
        load(REC+32*i+4);h("a902000000");z("unfocused"+str(i));h("83e004");store(0x8c50);put(0x8c00,i);go("synced");L("unfocused"+str(i))
    L("synced");h("4883c408 c3")
    L("draw");h("4883ec08");call("deadline")
    for off in (32,36):
        load(off);h("85c0");z("blank");h("3d00030000");ja("blank")
    h("4d8da700000400 4c89e7 31c0 b9"+imm(N)+" f3ab")
    load(val(2));store(0x8c04);load(val(5));store(GRAPH+16)
    load(GRAPH+20);h("89c1");load(val(6));store(val(9));h("4189848f"+imm(GRAPH+32))
    j("488d3d","themes");h("418bb7048c0000");arg("rdx",0x8c10);h("b908000000");svc(214);checked()
    def color(index,dst):
        load(0x8c10+4*index);store(dst)
    for i,(x,y,w,ht,r,slot) in enumerate(BOXES):
        for off,v in enumerate(rect(x,y,w,ht,r,0)):put(0x800+4*off,v)
        color(slot,0x81c);store(0x820)
        h("4c89e7 be"+imm(N));arg("rdx",0x800);svc(118);checked()
    h("4c89e7 be"+imm(N));arg("rdx",REC);h("b9"+imm(len(RECORDS))+" 41b8"+imm(W)+" 41b9"+imm(H));svc(210);checked()
    h("4c89e7 be"+imm(N));arg("rdx",0x8c10);h("b908000000");svc(218);checked()
    # Slider thumb center follows the [0, 231] track, including both end stops.
    for off,v in enumerate(rect(0,382,16,36,8,0)):put(0x800+4*off,v)
    load(val(6));h("69c0e7000000 31d2 b964000000 f7f1 83c018");store(0x808)
    color(3,0x81c);store(0x820)
    h("4c89e7 be"+imm(N));arg("rdx",0x800);svc(118);checked()
    for x,y,w,ht in ((VX,VY,VW,VH),(304,244,CW,CH)):
        for off,v in enumerate(rect(x,y,w,ht,0,0)):put(0x800+4*off,v)
        color(2,0x81c);store(0x820)
        h("4c89e7 be"+imm(N));arg("rdx",0x800);svc(118);checked()
    for i,(_,_,x,y,w,ht,_,_) in enumerate(RECORDS[:8]):
        load(0x8c00);h("3d"+imm(i));nz("skip"+str(i))
        for off,v in enumerate(rect(x,y+ht+3,w,3,1,0)):put(0x800+4*off,v)
        color(4,0x81c);store(0x820)
        h("4c89e7 be"+imm(N));arg("rdx",0x800);svc(118);checked();L("skip"+str(i))
    color(4,GRAPH+24);store(GRAPH+28);load(val(3));h("85c0");z("plain")
    color(3,GRAPH+28)
    L("plain");arg("rdi",0x380000);load(0x8c18);h("b9"+imm(CW*CH)+" f3ab")
    arg("rdi",0x380000);h("be"+imm(CW*CH));arg("rdx",GRAPH);h("b910000000");svc(212);checked()
    arg("rsi",0x380000);arg("rdi",0x40000+4*(244*W+304));h("ba"+imm(CH))
    L("copy.chart");h("b9"+imm(CW)+" f3a5 4881c7"+imm(4*(W-CW))+" ffca");nz("copy.chart")
    for i,(x,y,slot,line) in enumerate(LABELS):
        for off,v in enumerate((W,H,x,y,0,256,0,0,MASK_SIZE,0,0,0)):put(0x800+4*off,v)
        color(slot,0x810);ext("488d05",178);h("49898718080000")
        h("4c89e7 be"+imm(N));arg("rdx",0x800);j("488d0d","text"+str(i))
        h("41b8"+imm(len(line.encode()))+" 4d8d8f008a0000");svc(215);checked()
    # Shape, wrap and segment into disjoint spans; absolute line stops.
    arg("rdi",0x9020);h("418bb700900000");arg("rdx",0x8a00);h("b920000000 4d8d8700400100 41b9000c0000");svc(181);checked();store(0x8b00)
    # Map is separate from glyphs, stops, grapheme offsets and source pixels.
    arg("rdi",0x9020);h("418bb700900000");ext("488d15",161);h("b9"+imm(LB_SIZE)+" 4d8d8700200300 41b901040000");svc(167);checked();store(0x8a5c)
    h("498d8700200300 498987508a0000");put(0x8a58,MAX_WIDTH)
    arg("rdi",0x14000);h("418bb7008b0000 418b9700900000 498d8f508a0000 4d8d8700600200 41b901080000");svc(183);checked();store(0x8b04)
    arg("rdi",0x9020);h("418bb700900000");ext("488d15",133);h("b9"+imm(SIZE)+" 4d8d8700f00200 41b901040000");svc(135);checked();store(0x8b10)
    # Find scalar endpoints in segment records; then canonical last stop unless saved affinity matches.
    put(0x8b08,0xffffffff);put(0x8b0c,0xffffffff);h("31c9")
    L("find");h("413b8f108b0000");j("0f83","find.end")
    h("418b94cf04f00200 418b84cf00f00200 413b9704900000");nz("find.anchor");store(0x8b08)
    L("find.anchor");h("413b9708900000");nz("find.next");store(0x8b0c)
    L("find.next");h("ffc1");go("find")
    L("find.end");load(0x8b08);h("83f8ff");z("io");load(0x8b0c);h("83f8ff");z("io")
    # Save sorted byte range and choose active stop.
    load(0x8b08);h("418b970c8b0000 39d0 89c1 0f47ca 0f42c2 41898f508b0000");store(0x8b54)
    load(0x8b18);h("413b87048b0000");j("0f83","pick.scan")
    h("48c1e004 418b840700600200 413b87088b0000");z("pick.done")
    L("pick.scan");put(0x8b18,0xffffffff);h("31c9")
    L("pick.loop");h("413b8f048b0000");j("0f83","pick.end")
    h("4889c8 48c1e004 418b840700600200 413b87088b0000");nz("pick.next");h("41898f188b0000")
    L("pick.next");h("ffc1");go("pick.loop")
    L("pick.end");load(0x8b18);h("83f8ff");z("io")
    L("pick.done");load(0x8b38);h("85c0");nz("no.reveal")
    arg("rdi",0x26000);h("418bb7048b0000 418b97188b0000 418b8f308b0000 458b87348b0000 49b9"+struct.pack("<Q",(VH<<32)|MAX_WIDTH).hex());svc(150);checked();h("498987308b0000")
    L("no.reveal")
    # Row iterator start/end indexes, row number, first glyph, screen y.
    put(0x8b40,0)
    L("row");load(0x8b40);h("413b87048b0000");j("0f83","rows.done")
    h("48c1e004 498d840700600200 8b5004 418997588b0000 8b500c 4189975c8b0000")
    load(0x8b40);store(0x8b44)
    L("row.scan");load(0x8b44);h("ffc0 413b87048b0000");j("0f83","row.found")
    h("4889c1 48c1e104 418b940f04600200 413b97588b0000");nz("row.found");store(0x8b44);go("row.scan")
    L("row.found");load(0x8b58);h("c1e006 05"+imm(VY)+" 412b87348b0000");store(0x8b60)
    h("3d"+imm(VY+VH));j("0f8d","row.next");h("83c040 3d"+imm(VY));j("0f8e","row.next")
    arg("rdi",0x380000);load(0x8c18);h("b9"+imm(SW*SH)+" fc f3ab")
    # Selection spans positive width only, including wrapped rows. Find first/last selected pixel.
    put(0x8b64,0);put(0x8b68,0);load(0x8b40);h("89c1")
    L("sel.scan");h("4889c8 48c1e004 498d840700600200 8b10 8b4008 413b97508b0000");ja("sel.hi");store(0x8b64)
    L("sel.hi");h("413b97548b0000");ja("sel.next");store(0x8b68)
    L("sel.next");h("413b8f448b0000");z("sel.end");h("ffc1");go("sel.scan")
    L("sel.end");load(0x8b68);h("412b87648b0000");j("0f86","row.glyphs");store(0x810)
    load(0x8b64);h("83c020");store(0x808)
    for off,v in ((0x800,SW),(0x804,SH),(0x80c,8),(0x814,48),(0x818,0),(0x81c,0xc5b6e5),(0x820,0xc5b6e5),(0x824,256),(0x828,0),(0x82c,2)):put(off,v)
    color(5,0x81c);store(0x820)
    arg("rdi",0x380000);h("be"+imm(SW*SH));arg("rdx",0x800);svc(118);checked()
    L("row.glyphs");load(0x8b44);h("48c1e004 418b84070c600200 412b875c8b0000");store(0x8b6c)
    for off,v in ((0x800,SW),(0x804,SH),(0x808,ORIGIN),(0x80c,BASELINE),(0x810,0x382f48),(0x814,256),(0x820,MASK_SIZE),(0x824,0),(0x828,0),(0x82c,0)):put(off,v)
    color(3,0x810);ext("488d05",178);h("49898718080000")
    load(0x8b5c);h("8d0440 4d8d84c700400100")
    arg("rdi",0x380000);h("be"+imm(SW*SH));arg("rdx",0x800);h("b930000000 458b8f6c8b0000");svc(182);checked()
    load(0x8c00);h("85c0");nz("no.caret");load(0x8b18);h("413b87408b0000");jb("no.caret");h("413b87448b0000");ja("no.caret")
    h("48c1e004 418b840708600200 83c020");store(0x808)
    for off,v in ((0x800,SW),(0x804,SH),(0x80c,8),(0x810,2),(0x814,48),(0x818,0),(0x81c,0x7451a1),(0x820,0x7451a1),(0x824,256),(0x828,0),(0x82c,2)):put(off,v)
    color(4,0x81c);store(0x820)
    arg("rdi",0x380000);h("be"+imm(SW*SH));arg("rdx",0x800);svc(118);checked()
    L("no.caret")
    for off,v in ((0x840,W),(0x844,H),(0x848,SW),(0x84c,SH),(0x858,VX),(0x85c,VY),(0x860,VX+VW),(0x864,VY+VH)):put(off,v)
    h("b8"+imm(VX)+" 412b87308b0000");store(0x850);load(0x8b60);store(0x854)
    h("4c89e7 be"+imm(N));arg("rdx",0x380000);h("b9"+imm(SW*SH));arg("r8",0x840);h("41b928000000");svc(151);checked()
    L("row.next");load(0x8b44);h("ffc0");store(0x8b40);go("row")
    L("rows.done")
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
    L("mouse.pick");h("4883ec08 410fbf8718020000 69c0"+imm(W)+" 99 41f77f20 2d"+imm(VX+ORIGIN)+" 4c63c0")
    h("410fbf871a020000 69c0"+imm(H)+" 99 41f77f24 2d"+imm(VY)+" 4c63c8")
    arg("rdi",0x26000);h("418bb7048b0000 418b97308b0000 418b8f348b0000");svc(149);checked();call("stop.scalar");h("4883c408 c3")
    L("stop.scalar");store(0x8b18);h("48c1e004 418b940700600200 31c9")
    L("mouse.find");h("413b8f108b0000");j("0f83","io");h("413b94cf00f00200");z("mouse.found");h("ffc1");go("mouse.find")
    L("mouse.found");h("418b84cf04f00200 c3")
    L("auth");a.b.extend(bytes.fromhex("6c000b000000120010000000")+pad(b"MIT-MAGIC-COOKIE-1"))
    for n,b in data.items():L("d."+n);a.b.extend(b)
    L("d.utf8");a.b.extend(req(18,0,u(0,0,0)+bytes([8,0,0,0])+u(0)))
    L("records");a.b.extend(b"".join(u(*r) for r in RECORDS))
    L("chart");a.b.extend(u(CW,CH,8,100,0,3,0,0,22,48,33,65,57,91,42,72))
    L("themes");a.b.extend(u(*THEMES))
    for i,(_,_,_,line) in enumerate(LABELS):
        L("text"+str(i));a.b.extend(line.encode())
    return a.finish(),rs,ids
