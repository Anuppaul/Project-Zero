"""Native SDK-linked RGBX frame authoring; external data packing only."""
import hashlib,struct,sys,subprocess,tarfile
from pathlib import Path
from build import ROOT,Image,imm,sha,components,parse,catalog
W,H=384,256
N=W*H
S=N*4
def rect(x,y,w,h,r,c0,c1=None,opacity=256,texture=0,axis=2):
    return [W,H,x,y,w,h,r,c0,c0 if c1 is None else c1,opacity,texture,axis]
def scene():
    colors=[]
    def add(*args,**kw):colors.append(rect(*args,**kw))
    add(0,0,W,H,0,0xfff7ec,0xebe5f5,texture=3,axis=1)
    # Layered translucent shadow and rounded cards.
    for x,y,w,h in ((20,20,344,75),(20,111,164,124),(196,111,168,124)):
        for i in range(5,0,-1):add(x-i,y-i+3,w+2*i,h+2*i,12+i,0x39334c,opacity=8)
        add(x,y,w,h,12,0xfffdf8,0xf1eafa,axis=1)
    add(32,32,64,10,5,0xb39380)
    add(32,54,320,19,9,0xe6ded6)
    for i,h in enumerate((22,42,31,62,49,80)):
        add(34+i*23,220-h,14,h,5,0x8873b7,0xd2bce8,axis=1)
    for y in (135,160,185,210):add(208,y,144,1,0,0xe9e1e5)
    return colors
def graph():
    pts=[(208,204),(232,180),(255,191),(279,153),(304,170),(327,142),(351,132)]
    return [[W,H,*a,*b,0x8264ae] for a,b in zip(pts,pts[1:])]
def author(out):
    a=Image();h,L,j=a.h,a.label,a.rel
    table=list(scene());lines=graph()
    ids=[101,115,116,117,118,119];rs=[]
    def svc(i):h("e8");rs.append((0,len(a.b),ids.index(i)+1,0,1,0));h("00000000")
    def check():h("4885c0");j("0f88","fail")
    # input u32 LE Q16, exact EOF, private stack buffers.
    h("48833c2401");j("0f85","fail")
    h("4881ec80000600 4c8da42480000000 4531ed")
    L("read");h("31ff 4a8d342c ba04000000 4429ea 31c0 0f05 4883f8fc");j("0f84","read");h("4885c0");j("0f8e","fail");h("4101c5 4183fd04");j("0f85","read")
    L("eof");h("31ff 488d742404 ba01000000 31c0 0f05 4883f8fc");j("0f84","eof");h("4885c0");j("0f85","fail")
    h("8b3c24");svc(116);check();h("4189c5")
    # clear canvas; no read of uninitialized pixels.
    h("4c89e7 31c0 b9"+imm(N)+" fc f3ab")
    for i,c in enumerate(table):
        h("4c89e7 be"+imm(N));j("488d15","rect."+str(i));svc(118);check()
    # Dynamic progress width and blended progress color.
    h("bf40010000 4489ee ba00000100");svc(117);check();h("4189c6 85c0");j("0f84","graph")
    j("488d35","progress");h("4889e7 b906000000 f348a5 4489742410 4489f0 d1e8 83f809");j("0f86","rad");h("b809000000")
    L("rad");h("89442418 bfaa8e7500 be866bb900 4489ea c1ea08");svc(115);check();h("8944241c 4c89e7 be"+imm(N)+" 4889e2");svc(118);check()
    L("graph")
    for i,c in enumerate(lines):
        h("4c89e7 be"+imm(N));j("488d15","line."+str(i));svc(119);check()
    for off in range(0,S,65536):
        size=min(65536,S-off);h("bf01000000 498db424"+imm(off)+" ba"+imm(size));svc(101);h("483d"+imm(size));j("0f85","fail")
    h("31ff");j("e9","exit")
    L("fail");h("bf01000000");L("exit");h("b83c000000 0f05 0f0b")
    for i,c in enumerate(table):L("rect."+str(i));a.b.extend(struct.pack("<12I",*c))
    L("progress");a.b.extend(struct.pack("<12I",*rect(32,54,320,19,9,0x8873b7,0xc4a7e0,256,8,0)))
    for i,c in enumerate(lines):L("line."+str(i));a.b.extend(struct.pack("<7I",*c))
    code=a.finish();cat=(out/"graphics.pzc").read_bytes()
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as f:
        base=parse(f.extractfile(next(n for n in f.getnames() if n.endswith("/catalogs/catalog.pzc") or n=="catalogs/catalog.pzc")).read())
        for name in ("pz-sdk","pz-core"):
            n=next(n for n in f.getnames() if n.endswith("/bin/"+name) or n=="bin/"+name)
            p=out.parent/(".tool-"+name);p.write_bytes(f.extractfile(n).read());p.chmod(0o700)
    allentries={i:(v,b,al,k) for i,v,b,al,k in base+[(i,1,b,16,0) for i,b in components()]}
    cs=[(0,0,code,len(code),16,0)]
    for i in ids:
        v,b,al,k=allentries[i];cs.append((i,v,b,len(b),al,k))
    wire=b"PZSDK01\0"+struct.pack("<8I",1,len(cat),len(cs),len(rs),0,0,len(code),0)+cat+b"".join(struct.pack("<6I",i,v,len(b),m,al,k)+sha(b) for i,v,b,m,al,k in cs)+b"".join(struct.pack("<6I",*r) for r in rs)+code
    sdk=out.parent/".tool-pz-sdk";core=out.parent/".tool-pz-core"
    try:
        p=subprocess.run([sdk,sha(cat).hex()],input=wire,capture_output=True)
        if p.returncode:raise RuntimeError(("sdk",p.returncode,p.stderr))
        elf=p.stdout
        subprocess.run([core,"inspect"],input=elf,check=True,capture_output=True)
    finally:
        sdk.unlink();core.unlink()
    (out/"graphics-demo.pzs").write_bytes(wire);(out/"graphics-demo").write_bytes(elf);(out/"graphics-demo").chmod(0o755)
    print("native demo",len(elf),sha(elf).hex())
if __name__=="__main__":author(Path(sys.argv[1]))
