"""Two native SDK-linked text consumers; offline byte packing only."""
import sys,struct,subprocess,tarfile
from pathlib import Path
from build import ROOT,Image,imm,sha,entries,components
W,H,N=384,256,384*256
def encoder(ids):
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(op,i,offset=0):
        h(op);rs.append((0,len(a.b),ids.index(i)+1,offset,1,0));h("00000000")
    return a,h,L,j,rs,ext
def editor():
    ids=[100,101,125,126,129];a,h,L,j,rs,ext=encoder(ids)
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l)
    def arg(reg,off):h({"rdi":"498dbf","rsi":"498db7","rdx":"498d97","r8":"4d8d87","r9":"4d8d8f"}[reg]+imm(off))
    def load(reg,off):h({"eax":"418b87","edi":"418bbf","esi":"418bb7","edx":"418b97","ecx":"418b8f","r8d":"458b87"}[reg]+imm(off))
    def store(off):h("418987"+imm(off))
    def svc(i):ext("e8",i)
    h("48833c2401");nz("usage");h("4881ec00300000 4989e7 4531f6 fc")
    L("read");h("ba11080000 4429f2");z("invalid");h("31ff 4b8d3437");svc(100);h("4885c0");neg("io");z("eof");h("4101c6");go("read")
    L("eof");h("4183fe10");j("0f82","invalid");load("eax",0);h("3d00040000");ja("invalid")
    load("edx",12);h("81fa00040000");ja("invalid");h("8d440210 4439f0");nz("invalid")
    # Original payload to private editor buffer; insertion remains disjoint.
    arg("rsi",16);arg("rdi",0x1000);load("ecx",0);h("f3a4")
    load("eax",0);h("498d440710 49898700200000");load("eax",12);h("49898708200000")
    arg("rdi",0x1000);load("esi",0);load("edx",4);load("ecx",8);arg("r8",0x2100);h("41b900040000");svc(126);h("4885c0");neg("invalid");store(0x2034)
    arg("rdi",0x1000);h("be00080000");load("edx",0);load("ecx",4);load("r8d",8);arg("r9",0x2000);svc(125);h("4885c0");neg("invalid");store(0x2030)
    arg("rdi",0x1000);load("esi",0x2030);h("ba0c000000");svc(129);h("4885c0");neg("invalid");store(0x2038)
    for off,size in ((0x2030,12),(0x1000,None),(0x2100,None)):
        h("bf01000000");arg("rsi",off)
        if size is not None:h("ba"+imm(size))
        else:load("edx",0x2030 if off==0x1000 else 0x2034)
        svc(101);h("4885c0");neg("io")
    h("31ff");go("exit");L("usage");h("bf01000000");go("exit");L("invalid");h("bf02000000");go("exit");L("io");h("bf03000000");L("exit");h("b83c000000 0f05 0f0b")
    return a.finish(),rs,ids
def scene():
    def r(x,y,w,h,rad,c0,c1=None,o=256,axis=2):return [W,H,x,y,w,h,rad,c0,c0 if c1 is None else c1,o,0,axis]
    out=[r(0,0,W,H,0,0xfff7ec,0xebe5f5,256,1)]
    for i in range(5,0,-1):out.append(r(16-i,15-i+3,352+2*i,226+2*i,13+i,0x39334c,None,11))
    out.extend([r(16,15,352,226,13,0xfffdf8,0xf5f0fa,256,1),r(28,80,328,44,8,0xede7f6),r(42,92,60,22,4,0xc5b6e5),r(28,153,328,1,0,0xd7cfdd)])
    texts=[(32,30,0x382f48,"Project Zero"),(32,54,0x776480,"Native text engine"),(42,93,0x382f48,"Café  Ωμέγα  Жизнь"),(32,129,0x776480,"Selection / clipboard"),(32,166,0x382f48,"Direct machine code"),(32,195,0x776480,"UTF-8: scalar aware"),(32,216,0x776480,"Fallback: 中文 😀")]
    return out,texts
def renderer(font):
    count,fw,fh,adv=struct.unpack_from("<4I",font,8);assert (fw,fh,adv)==(12,20,12)
    keys=struct.unpack_from("<"+"I"*count,font,24);fallback=keys.index(0xfffd)
    ids=[101,118,123,127,128,129,130];a,h,L,j,rs,ext=encoder(ids)
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l)
    def svc(i):ext("e8",i)
    def arg(reg,off):h({"rdi":"498dbf","rsi":"498db7","rdx":"498d97"}[reg]+imm(off))
    def put(off,v):h("41c787"+imm(off)+imm(v))
    def store(off):h("418987"+imm(off))
    def load(off):h("418b87"+imm(off))
    def checked():h("4885c0");neg("fail")
    rects,texts=scene()
    h("48833c2401");nz("fail");h("4881ec00100600 4989e7 4d8da700100000 4c89e7 31c0 b9"+imm(N)+" fc f3ab")
    for i,c in enumerate(rects):
        h("4c89e7 be"+imm(N));j("488d15","r."+str(i));svc(118);checked()
    for i,(x,y,color,text) in enumerate(texts):
        j("488d35","t."+str(i));h("498937 ba"+imm(len(text.encode()))+" 41895708")
        put(16,x);put(20,y);put(24,color);j("e8","text")
    for off in range(0,N*4,65536):
        h("bf01000000 498db424"+imm(off)+" ba"+imm(min(65536,N*4-off)));svc(101);checked()
    h("31ff");go("exit");L("fail");h("bf01000000");L("exit");h("b83c000000 0f05 0f0b")
    L("text");h("4883ec08 498b3f 418b7708 ba0c000000");svc(129);checked();h("41034710 3d80010000");ja("fail")
    load(20);h("83c014 3d00010000");ja("fail")
    L("char");load(8);h("85c0");z("text.done");h("498b3f 89c6");svc(123);checked();h("89c2 48c1e820");store(28)
    ext("488d3d",130,24);h("be"+imm(count));svc(128);h("4883f8fe");nz("key");h("b8"+imm(fallback))
    L("key");checked();h("4869c0f0000000");ext("488d0d",130,24+count*4);h("4801c1 49898f20010000")
    for off,v in ((0x100,W),(0x104,H),(0x110,fw),(0x114,fh),(0x11c,256),(0x128,fw*fh),(0x12c,0)):put(off,v)
    for src,dst in ((16,0x108),(20,0x10c),(24,0x118)):load(src);store(dst)
    h("4c89e7 be"+imm(N));arg("rdx",0x100);svc(127);checked()
    load(28);h("490107 41294708 418347100c");go("char")
    L("text.done");h("4883c408 c3")
    for i,c in enumerate(rects):L("r."+str(i));a.b.extend(struct.pack("<12I",*c))
    for i,(_,_,_,t) in enumerate(texts):L("t."+str(i));a.b.extend(t.encode())
    return a.finish(),rs,ids
def link(out,name,code,rs,ids,allentries,sdk,core):
    cat=(out/"text.pzc").read_bytes();cs=[(0,0,code,len(code),16,0)]
    for i in ids:
        v,b,al,k=allentries[i];cs.append((i,v,b,len(b),al,k))
    wire=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),len(cs),len(rs),0,0,len(code),0)+cat+b"".join(struct.pack("<6I",i,v,len(b),m,al,k)+sha(b) for i,v,b,m,al,k in cs)+b"".join(struct.pack("<6I",*r) for r in rs)+code
    q=subprocess.run([sdk,sha(cat).hex()],input=wire,capture_output=True);assert q.returncode==0,(name,q.returncode,q.stderr)
    subprocess.run([core,"inspect"],input=q.stdout,check=True,capture_output=True)
    (out/(name+".pzs")).write_bytes(wire);p=out/name;p.write_bytes(q.stdout);p.chmod(0o755)
    print(name,len(q.stdout),sha(q.stdout).hex())
def build(out):
    font=(out/"font.pzf").read_bytes();base=entries((ROOT/"r30b/fixtures/surface.pzc").read_bytes())
    tab={i:(v,b,al,k) for i,v,b,al,k in base+[(i,1,b,16,0) for i,b in components()]+[(130,1,font,16,1)]}
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as f:
        for name in ("pz-sdk","pz-core"):
            n=next(n for n in f.getnames() if n.endswith("/bin/"+name) or n=="bin/"+name);p=out.parent/(".tool-"+name);p.write_bytes(f.extractfile(n).read());p.chmod(0o700)
    sdk=out.parent/".tool-pz-sdk";core=out.parent/".tool-pz-core"
    try:
        for name,(code,rs,ids) in (("text-editor",editor()),("text-renderer",renderer(font))):link(out,name,code,rs,ids,tab,sdk,core)
    finally:sdk.unlink();core.unlink()
if __name__=="__main__":build(Path(sys.argv[1]))
