"""Actual native SDK-linked Bengali shape CLI and original raster sample."""
import sys,struct,subprocess,tarfile
from pathlib import Path
from build import ROOT,HERE,Image,imm,sha,entries,unit,run,raster,SHAPE_SIZE,MASK_SIZE,GRAPHEME_SIZE
W,H=640,320;N=W*H
def enc(ids):
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(op,i,offset=0):h(op);rs.append((0,len(a.b),ids.index(i)+1,offset,1,0));h("00000000")
    return a,h,L,j,rs,ext
def scene():
    def r(x,y,w,h,rad,a,b=None,o=256,axis=2):return [W,H,x,y,w,h,rad,a,a if b is None else b,o,0,axis]
    rects=[r(0,0,W,H,0,0xfff7ec,0xe9e1f4,256,1)]
    for i in range(5,0,-1):rects.append(r(18-i,18-i+2,604+2*i,282+2*i,18+i,0x39334c,None,11))
    rects+= [r(18,18,604,282,18,0xfffdf8),r(38,76,564,55,10,0xefe5f8),r(38,139,564,1,0,0xd8cde2),r(38,206,564,1,0,0xd8cde2)]
    text=[(42,58,0x382f48,"বাংলা"),(54,112,0x593d85,"বাংলাদেশ শিক্ষা প্রগতি"),(42,181,0x382f48,"স্কুল জ্ঞান ক্ষতি"),(42,249,0x382f48,"কা কি কী কু কূ কৃ কে কৈ কো কৌ"),(42,282,0x776480,"ক্ষ ক্ত ন্দ জ্ঞ শ্র ক্র স্ত্র ত্র")]
    return rects,text
def init_desc(h,ext):
    ext("488d05",137);h("498907 49c74708"+imm(SHAPE_SIZE))
    ext("488d05",133);h("49894710 49c74718"+imm(GRAPHEME_SIZE))
def cli():
    ids=[100,101,139,137,133];a,h,L,j,rs,ext=enc(ids)
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l)
    h("48833c2401");nz("usage");h("4881ec00400100 4989e7 4531f6")
    init_desc(h,ext)
    L("read");h("ba01040000 4429f2 31ff 4b8db43700010000");ext("e8",100);h("4885c0");neg("io");z("eof")
    h("4101c6 4181fe00040000");ja("invalid");go("read")
    L("eof");h("498dbf00010000 4489f6 4c89fa b920000000 4d8d8700100000 41b9000c0000");ext("e8",139);h("4885c0");neg("invalid")
    h("8d1c40 c1e303 4531f6")
    L("write");h("4439f3");z("ok");h("89da 4429f2 81fa00000100");j("0f86","write.size");h("ba00000100")
    L("write.size");h("bf01000000 4b8db43700100000");ext("e8",101);h("4885c0");neg("io");z("io");h("4101c6");go("write")
    L("ok");h("31ff");go("exit");L("usage");h("bf01000000");go("exit");L("invalid");h("bf02000000");go("exit");L("io");h("bf03000000")
    L("exit");h("b83c000000 0f05 0f0b");return a.finish(),rs,ids
def render():
    ids=[101,118,139,141,133,137,140];a,h,L,j,rs,ext=enc(ids)
    def neg(l):j("0f88",l)
    def checked():h("4885c0");neg("fail")
    def put(off,v):h("41c787"+imm(off)+imm(v))
    rects,lines=scene()
    h("48833c2401");j("0f85","fail");h("4881ec00000f00 4989e7 4d8da700400100 4c89e7 31c0 b9"+imm(N)+" fc f3ab")
    init_desc(h,ext)
    for i,c in enumerate(rects):
        h("4c89e7 be"+imm(N));j("488d15","rect."+str(i));ext("e8",118);checked()
    # Descriptor at 0x40, private run at 0x1000, canvas at 0x14000.
    for off,v in ((0x40,W),(0x44,H),(0x54,256),(0x60,MASK_SIZE),(0x64,0),(0x68,0),(0x6c,0)):put(off,v)
    ext("488d05",140);h("49894758")
    for i,(x,y,color,text) in enumerate(lines):
        j("488d3d","line."+str(i));h("be"+imm(len(text.encode()))+" 4c89fa b920000000 4d8d8700100000 41b9000c0000");ext("e8",139);checked()
        h("4989c1");put(0x48,x);put(0x4c,y);put(0x50,color)
        h("4c89e7 be"+imm(N)+" 498d5740 b930000000 4d8d8700100000");ext("e8",141);checked()
    for off in range(0,N*4,65536):
        h("bf01000000 498db424"+imm(off)+" ba"+imm(min(65536,N*4-off)));ext("e8",101);checked()
    h("31ff");j("e9","exit");L("fail");h("bf01000000");L("exit");h("b83c000000 0f05 0f0b")
    for i,c in enumerate(rects):L("rect."+str(i));a.b.extend(struct.pack("<12I",*c))
    for i,(_,_,_,t) in enumerate(lines):L("line."+str(i));a.b.extend(t.encode())
    return a.finish(),rs,ids
def link(out,name,body,rs,ids,sdk,core,tab):
    cat=(out/"bengali.pzc").read_bytes();cs=[(0,0,body,len(body),16,0)]
    for i in ids:
        v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
    wire=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),len(cs),len(rs),0,0,len(body),0)+cat+b"".join(struct.pack("<6I",i,v,len(b),m,al,k)+sha(b) for i,v,b,m,al,k in cs)+b"".join(struct.pack("<6I",*r) for r in rs)+body
    p=subprocess.run([sdk,sha(cat).hex()],input=wire,capture_output=True,timeout=15);assert p.returncode==0,(name,p.returncode,p.stderr)
    elf=p.stdout;subprocess.run([core,"inspect"],input=elf,check=True,capture_output=True,timeout=15)
    (out/(name+".pzs")).write_bytes(wire);(out/name).write_bytes(elf);(out/name).chmod(0o755);print(name,len(elf),sha(elf).hex())
def build(out):
    base=entries((ROOT/"r30cb/fixtures/grapheme.pzc").read_bytes())
    for i,name in ((137,"bengali.pzb"),(140,"bengali.pzm")):base.append((i,1,(out/name).read_bytes(),16,1))
    base += [(138,1,unit(),16,0),(139,1,run(),16,0),(141,1,raster(),16,0)]
    tab={i:(v,b,al,k) for i,v,b,al,k in base}
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as f:
        for tool in ("pz-sdk","pz-core"):
            n=next(n for n in f.getnames() if n.endswith("/bin/"+tool) or n=="bin/"+tool)
            p=out.parent/(".tool-"+tool);p.write_bytes(f.extractfile(n).read());p.chmod(0o700)
    sdk=out.parent/".tool-pz-sdk";core=out.parent/".tool-pz-core"
    try:
        for name,(body,rs,ids) in (("bengali-shape",cli()),("bengali-render",render())):link(out,name,body,rs,ids,sdk,core,tab)
    finally:sdk.unlink();core.unlink()
if __name__=="__main__":build(Path(sys.argv[1]))
