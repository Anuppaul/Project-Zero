"""Literal native SDK surface and bounded display transport components."""
import struct,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(ROOT/"r24a"))
from byte_layout import Image,imm
sha=lambda b:hashlib.sha256(b).digest()
def catalog(entries):
    payload=b"".join(x[2] for x in entries)
    return b"PZCAT01\0"+struct.pack("<4I",1,len(entries),len(payload),0)+b"".join(struct.pack("<6I",i,v,len(b),al,k,0)+sha(b) for i,v,b,al,k in entries)+payload
PIN="a66a71f956f3ecb1b077495b367374504dd223229136456ad1367f27481dd2fa"
def entries(raw):
    assert sha(raw).hex()==PIN
    m,t,n,size,r=struct.unpack_from("<8s4I",raw);assert (m,t,n,r)==(b"PZCAT01\0",1,25,0)
    p=24+56*n;assert p+size==len(raw);out=[]
    for i in range(n):
        o=24+i*56;id,v,s,al,k,r=struct.unpack_from("<6I",raw,o);b=raw[p:p+s];p+=s
        assert r==0 and sha(b)==raw[o+24:o+56];out.append((id,v,b,al,k))
    assert p==len(raw);return out
def components():
    a=Image();h,L,j=a.h,a.label,a.rel
    z=lambda x:j("0f84",x);nz=lambda x:j("0f85",x);ja=lambda x:j("0f87",x);jb=lambda x:j("0f82",x);go=lambda x:j("e9",x)
    # 120: resize(dst,dcount,src,scount,packed four u16 dimensions).
    h("4885ff");z("early");h("4885d2");z("early")
    h("53 4154 4155 4156 4157 4883ec40 4989fc 4989d5 4889742420 48894c2428 4c89442430")
    for o in (0,4,8,12):
        h("410fb7c0 85c0");z("bad");h("3d00040000");ja("bad");h("894424"+f"{o:02x}"+" 49c1e810")
    # src dimensions at 0/4; destination at 8/12.
    h("8b0424 0faf442404 483b442428");nz("bad")
    h("498d448500 4c39e8");jb("bad");h("4889442418")
    h("8b442408 0faf44240c 483b442420");nz("bad")
    h("498d0484 4c39e0");jb("bad")
    # Refuse overlapping spans before mutation.
    h("4c39e8");j("0f86","distinct");h("4c3b642418");jb("bad")
    L("distinct");h("4531f6 4c89e3")
    L("row");h("4489f0 0faf442404 31d2 f774240c 0faf0424 498d448500 4889442410 4531ff")
    L("pixel");h("4489f8 0faf0424 31d2 f7742408 488b4c2410 8b0481 8903 4883c304 41ffc7 443b7c2408");jb("pixel")
    h("41ffc6 443b74240c");jb("row");h("31c0");go("done")
    L("bad");h("48c7c0eaffffff");L("done");h("4883c440 415f 415e 415d 415c 5b c3");L("early");h("48c7c0eaffffff c3")
    resize=a.finish()
    # 121: X11 ZPixmap 24-byte header, packed width/height and x/y.
    # output, drawable, gc, dimensions u32, signed coordinates packed u32
    a=Image();h,L,j=a.h,a.label,a.rel
    h("4885ff");z("invalid");h("85f6");z("invalid");h("85d2");z("invalid")
    h("4189c9 0fb7c1 85c0");z("invalid");h("41c1e910 4585c9");z("invalid")
    h("410fafc1 3dfa3f0000");ja("invalid") # <=16378 pixels
    h("83c006 c70748020000 66894702 897704 895708 894f0c 44894710 c7471400180000 48c1e002 c3")
    L("invalid");h("48c7c0eaffffff c3");header=a.finish()
    # 122: exact socket send/recv, caller gives monotonic absolute ns.
    # (fd, buffer, n, mode [0 read,1 write], deadline), nonblocking syscalls.
    a=Image();h,L,j=a.h,a.label,a.rel
    h("85ff");j("0f88","fd");h("83f901");ja("invalid");h("4881fa00000100");ja("invalid")
    h("4885d2");z("empty");h("4885f6");z("invalid");h("4889f0 4801d0");jb("invalid");h("4d85c0");j("0f8e","invalid")
    h("53 4154 4155 4156 4157 4883ec30 4189fc 4989f5 4989d6 4d89c7 89cb 4889542428")
    # pollfd; compute remaining deadline on all retries. No flag changes.
    h("44892424 66c74424040100 85db");z("clock");h("66c74424040400")
    L("clock");h("bf01000000 488d742418 b8e4000000 0f05 4885c0");j("0f88","done")
    h("488b442418 4869c000ca9a3b 4803442420 4c39f8");j("0f83","timeout")
    h("4c89fa 4829c2 48b8"+struct.pack("<Q",60_000_000_000).hex()+" 4839c2");ja("bad")
    h("4889d0 31d2 b900ca9a3b 48f7f1 4889442408 4889542410")
    h("66c74424060000 4889e7 be01000000 488d542408 4531d2 4531c0 b80f010000 0f05 4883f8fc");z("clock")
    h("4885c0");j("0f88","done");z("timeout")
    h("4489e7 4c89ee 4c89f2 4531c0 4531c9 85db");nz("send")
    h("41ba40000000 b82d000000 0f05");go("transfer")
    L("send");h("41ba40400000 b82c000000 0f05")
    L("transfer");h("4883f8fc");z("clock");h("4883f8f5");z("clock")
    h("4885c0");j("0f88","done");z("closed")
    h("4901c5 4929c6");nz("clock");h("488b442428");go("done")
    L("timeout");h("48c7c092ffffff");go("done")
    L("closed");h("48c7c0e0ffffff");go("done")
    L("bad");h("48c7c0eaffffff")
    L("done");h("4883c430 415f 415e 415d 415c 5b c3")
    L("fd");h("48c7c0f7ffffff c3");L("invalid");h("48c7c0eaffffff c3");L("empty");h("31c0 c3")
    stream=a.finish()
    return [(120,resize),(121,header),(122,stream)]
def build(out):
    out.mkdir(parents=True,exist_ok=True);base=entries((ROOT/"r30a/fixtures/graphics.pzc").read_bytes())
    new=components()
    for i,b in new:
        (out/f"{i}.bin").write_bytes(b);(out/f"{i}.hex").write_text(b.hex()+"\n")
    cat=catalog(base+[(i,1,b,16,0) for i,b in new]);(out/"surface.pzc").write_bytes(cat)
    print("catalog",sha(cat).hex(),"components",[(i,len(b)) for i,b in new])
if __name__=="__main__":build(Path(sys.argv[1]))
