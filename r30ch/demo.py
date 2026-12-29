"""Actual SDK-linked native document query and clipped/scrolling scene."""
import sys,struct,subprocess,tarfile
from pathlib import Path
from build import ROOT,HERE,Image,imm,sha,entries,property_code,breaks,word_wrap,SIZE
from ucd_data import asset
SHAPE_SIZE=348008;GRAPHEME_SIZE=15656
W,H=768,448;N=W*H;SW,SH=1024,64;MASK_SIZE=292257
TEXT="বাংলাদেশ শিক্ষা প্রগতি স্কুল জ্ঞান ক্ষতি প্রকৃতি\nবাংলা শিক্ষা প্রগতি"
PANELS=[(24,84,348,300,280),(396,84,348,300,280)]
def rect(x,y,w,h,r,a,b=None,o=256,axis=2):return [W,H,x,y,w,h,r,a,a if b is None else b,o,0,axis]
def scene():
    return [rect(0,0,W,H,0,0xfff7ec,0xe9e1f4,256,1),rect(16,20,736,410,18,0x39334c,None,22),rect(18,17,732,409,18,0xfffdf8),rect(24,84,348,300,0,0xf4edf9),rect(396,84,348,300,0,0xf4edf9),rect(384,44,1,340,0,0xd8cde2)]
def labels():return [(35,43,0x382f48,"Cluster wrap"),(407,43,0x382f48,"Word-aware wrap"),(35,397,0x776480,"Unicode break opportunities + native shaping")]
def enc(ids):
    a=Image();h,L,j=a.h,a.label,a.rel;rs=[]
    def ext(op,i,offset=0):h(op);rs.append((0,len(a.b),ids.index(i)+1,offset,1,0));h("00000000")
    return a,h,L,j,rs,ext
def init_desc(h,ext):
    ext("488d05",137);h("498907 49c74708"+imm(SHAPE_SIZE))
    ext("488d05",133);h("49894710 49c74718"+imm(GRAPHEME_SIZE))
def cli():
    ids=[100,101,147,149,150,156,157,137,133,154];a,h,L,j,rs,ext=enc(ids)
    z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);neg=lambda l:j("0f88",l);ja=lambda l:j("0f87",l);go=lambda l:j("e9",l)
    h("48833c2401");nz("usage");h("4881ec00c00100 4989e7 4531f6");init_desc(h,ext)
    # 32-byte header then <=1024 bytes exact EOF. result header offset 0x13000; stops 0x13010.
    L("read");h("ba21040000 4429f2 31ff 4b8db43700010000");ext("e8",100);h("4885c0");neg("io");z("eof")
    h("4101c6 4181fe20040000");ja("invalid");go("read")
    L("eof");h("4183fe20");j("0f82","invalid");h("4183bf1c01000000");nz("invalid");h("4183ee20")
    h("498dbf20010000 4489f6");ext("488d15",154);h("b9"+imm(SIZE)+" 4d8d8700060000 41b901040000");ext("e8",156);h("4885c0");neg("invalid")
    h("4189872c0a0000 498d8700060000 498987200a0000 418b8700010000 418987280a0000")
    h("498dbf20010000 4489f6 4c89fa b920000000 4d8d8700100000 41b9000c0000");ext("e8",147);h("4885c0");neg("invalid")
    h("498dbf00100000 4889c6 4489f2 498d8f200a0000 4d8d8710300100 41b901080000");ext("e8",157);h("4885c0");neg("invalid");h("4989c6 4189870c300100")
    h("498dbf10300100 4c89f6 418b970c010000 418b8f10010000 4d638714010000 4d638f18010000");ext("e8",149);h("4885c0");neg("invalid");h("41898700300100")
    h("498dbf10300100 4c89f6 4889c2 418b8f0c010000 458b8710010000 4d8b8f04010000");ext("e8",150);h("4885c0");neg("invalid");h("49898704300100")
    h("4489f3 c1e304 83c310 4531f6")
    L("write");h("4439f3");z("ok");h("89da 4429f2 bf01000000 4b8db43700300100");ext("e8",101);h("4885c0");neg("io");z("io");h("4101c6");go("write")
    L("ok");h("31ff");go("exit");L("usage");h("bf01000000");go("exit");L("invalid");h("bf02000000");go("exit");L("io");h("bf03000000")
    L("exit");h("b83c000000 0f05 0f0b");return a.finish(),rs,ids
def render():
    ids=[101,118,127,141,147,148,149,150,151,156,157,130,133,137,140,154];a,h,L,j,rs,ext=enc(ids)
    neg=lambda l:j("0f88",l);z=lambda l:j("0f84",l);nz=lambda l:j("0f85",l);jae=lambda l:j("0f83",l);go=lambda l:j("e9",l)
    def checked():h("4885c0");neg("fail")
    def put(off,v):h("41c787"+imm(off)+imm(v))
    def load(off):h("418b87"+imm(off))
    def store(off):h("418987"+imm(off))
    def arg(reg,off):h({"rdi":"498dbf","rsi":"498db7","rdx":"498d97","rcx":"498d8f","r8":"4d8d87"}[reg]+imm(off))
    # frame 3MiB: glyphs 0x1000, stops 0x13000, scratch 0x20000 (256KiB),
    # canvas 0x60000 (1.38MiB). glyph/rect desc 0x40, blit desc 0x80.
    h("48833c2401");nz("fail");h("4881ec00003000 4989e7 4d8da700000600 4c89e7 31c0 b9"+imm(N)+" fc f3ab")
    init_desc(h,ext)
    for i,c in enumerate(scene()):
        h("4c89e7 be"+imm(N));j("488d15","rect."+str(i));ext("e8",118);checked()
    font=(ROOT/"r30c/fixtures/font.pzf").read_bytes();count=struct.unpack_from("<I",font,8)[0];keys=struct.unpack_from("<"+"I"*count,font,24)
    for x,y,col,line in labels():
        for off,v in ((0x40,W),(0x44,H),(0x4c,y),(0x50,12),(0x54,20),(0x58,col),(0x5c,256),(0x68,240),(0x6c,0)):put(off,v)
        for i,ch in enumerate(line):
            put(0x48,x+12*i);ext("488d05",130,24+4*count+240*keys.index(ord(ch)));h("49894760")
            h("4c89e7 be"+imm(N));arg("rdx",0x40);ext("e8",127);checked()
    j("488d3d","text");h("be"+imm(len(TEXT.encode()))+" 4c89fa b920000000 4d8d8700100000 41b9000c0000");ext("e8",147);checked();store(0x20)
    j("488d3d","text");h("be"+imm(len(TEXT.encode())));ext("488d15",154);h("b9"+imm(SIZE)+" 4d8d8700060000 41b901040000");ext("e8",156);checked();store(0xa2c)
    h("498d8700060000 498987200a0000")
    for p,(vx,vy,vw,vh,width) in enumerate(PANELS):
        put(0xa28,width);arg("rdi",0x1000);h("418b7720 ba"+imm(len(TEXT.encode())))
        if p:arg("rcx",0xa20)
        else:h("b9"+imm(width))
        arg("r8",0x13000);h("41b901080000");ext("e8",157 if p else 148);checked();store(0x24)
        # caret is last stop; reveal from zero with viewport text width (left pad 32).
        h("ffc8");store(0x28);arg("rdi",0x13000);h("418b7724 89c2 31c9 4531c0 49b9"+struct.pack("<Q",(vh<<32)|(vw-64)).hex());ext("e8",150);checked();h("49894730")
        # Verify hit at revealed caret using dynamic row/x and scroll.
        load(0x28);h("48c1e004 498d840700300100 448b4008 452b4730 448b4804 41c1e106 4183c120 452b4f34")
        h("4d63c0 4d63c9");arg("rdi",0x13000);h("418b7724 418b5730 418b4f34");ext("e8",149);checked();h("413b4728");nz("fail")
        # row iterator first index 0x38, end index 0x3c, row number 0xb0.
        put(0x38,0)
        L("row."+str(p));load(0x38);h("413b4724");jae("panel.done."+str(p))
        h("48c1e004 498d840700300100 8b5004 418997b0000000 8b500c 418997b4000000")
        load(0x38);store(0x3c)
        L("end.scan."+str(p));load(0x3c);h("ffc0 413b4724");jae("end.found."+str(p))
        h("4889c1 48c1e104 418b940f04300100 413b97b0000000");nz("end.found."+str(p))
        store(0x3c);go("end.scan."+str(p))
        L("end.found."+str(p))
        load(0xb0);h("c1e006 05"+imm(vy)+" 412b4734");store(0xb8)
        # skip entirely invisible rows before allocating/rasterizing.
        h("3d"+imm(vy+vh));j("0f8d","row.next."+str(p));h("83c040 3d"+imm(vy));j("0f8e","row.next."+str(p))
        arg("rdi",0x20000);h("b8"+imm(0xf4edf9)+" b9"+imm(SW*SH)+" fc f3ab")
        # line glyph pointer/count from first+last stop (hard LF sentinel excluded).
        load(0x3c);h("48c1e004 418b84070c300100 412b87b4000000");store(0xbc)
        for off,v in ((0x40,SW),(0x44,SH),(0x48,32),(0x4c,42),(0x50,0x382f48),(0x54,256),(0x60,MASK_SIZE),(0x64,0),(0x68,0),(0x6c,0)):put(off,v)
        ext("488d05",140);h("49894758")
        load(0xb4);h("8d0440 4d8d84c700100000")
        arg("rdi",0x20000);h("be"+imm(SW*SH));arg("rdx",0x40);h("b930000000 458b8fbc000000");ext("e8",141);checked()
        # last row's active caret, native x from stop. Draw it on scratch before clipping.
        load(0x28);h("413b473c");nz("no.caret."+str(p));h("48c1e004 418b840708300100 83c020");store(0x48)
        for off,v in ((0x40,SW),(0x44,SH),(0x4c,8),(0x50,2),(0x54,48),(0x58,0),(0x5c,0x7451a1),(0x60,0x7451a1),(0x64,256),(0x68,0),(0x6c,2)):put(off,v)
        arg("rdi",0x20000);h("be"+imm(SW*SH));arg("rdx",0x40);ext("e8",118);checked()
        L("no.caret."+str(p))
        for off,v in ((0x80,W),(0x84,H),(0x88,SW),(0x8c,SH),(0x98,vx),(0x9c,vy),(0xa0,vx+vw),(0xa4,vy+vh)):put(off,v)
        h("b8"+imm(vx)+" 412b4730");store(0x90);load(0xb8);store(0x94)
        h("4c89e7 be"+imm(N));arg("rdx",0x20000);h("b9"+imm(SW*SH));arg("r8",0x80);h("41b928000000");ext("e8",151);checked()
        L("row.next."+str(p));load(0x3c);h("ffc0");store(0x38);go("row."+str(p))
        L("panel.done."+str(p))
    h("bb"+imm(N*4)+" 4531f6")
    L("write");h("4439f3");z("ok");h("89da 4429f2 81fa00000100");j("0f86","write.size");h("ba00000100")
    L("write.size");h("bf01000000 4b8d3434");ext("e8",101);checked();h("4885c0");z("fail");h("4101c6");go("write")
    L("ok");h("31ff");go("exit");L("fail");h("bf01000000");L("exit");h("b83c000000 0f05 0f0b")
    for i,c in enumerate(scene()):L("rect."+str(i));a.b.extend(struct.pack("<12I",*c))
    L("text");a.b.extend(TEXT.encode())
    return a.finish(),rs,ids
def link(out,name,body,rs,ids,sdk,core,tab):
    cat=(out/"word-layout.pzc").read_bytes();cs=[(0,0,body,len(body),16,0)]
    for i in ids:
        v,b,al,k=tab[i];cs.append((i,v,b,len(b),al,k))
    wire=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),len(cs),len(rs),0,0,len(body),0)+cat+b"".join(struct.pack("<6I",i,v,len(b),m,al,k)+sha(b) for i,v,b,m,al,k in cs)+b"".join(struct.pack("<6I",*r) for r in rs)+body
    p=subprocess.run([sdk,sha(cat).hex()],input=wire,capture_output=True,timeout=15);assert p.returncode==0,(name,p.returncode,p.stderr)
    elf=p.stdout;subprocess.run([core,"inspect"],input=elf,check=True,capture_output=True,timeout=15)
    (out/(name+".pzs")).write_bytes(wire);(out/name).write_bytes(elf);(out/name).chmod(0o755);print(name,len(elf),sha(elf).hex())
def build(out):
    base=entries((ROOT/"r30cg/fixtures/multiline-edit.pzc").read_bytes())
    base += [(154,1,asset(),16,1),(155,1,property_code(),16,0),(156,1,breaks(),16,0),(157,1,word_wrap(),16,0)]
    tab={i:(v,b,al,k) for i,v,b,al,k in base}
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as f:
        for tool in ("pz-sdk","pz-core"):
            n=next(n for n in f.getnames() if n.endswith("/bin/"+tool) or n=="bin/"+tool)
            p=out.parent/(".tool-"+tool);p.write_bytes(f.extractfile(n).read());p.chmod(0o700)
    sdk=out.parent/".tool-pz-sdk";core=out.parent/".tool-pz-core"
    try:
        for name,(body,rs,ids) in (("word-query",cli()),("word-render",render())):link(out,name,body,rs,ids,sdk,core,tab)
    finally:sdk.unlink();core.unlink()
if __name__=="__main__":build(Path(sys.argv[1]))
