"""Independent external numerical oracle and native executable ABI tests."""
import ctypes as C,mmap,os,random,sys,json,hashlib,subprocess,struct
from pathlib import Path
from build import components,ROOT,parse,PIN
HERE=Path(__file__).resolve().parent
def req(v,msg):
    if not v:raise AssertionError(msg)
maps=[]
def native(i,restype,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes()
    m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE)
    m.write(b);p=C.addressof(C.c_char.from_buffer(m))
    libc=C.CDLL(None,use_errno=True);req(libc.mprotect(C.c_void_p(p),C.c_size_t(len(b)),5)==0,"RX protect")
    maps.append(m);return C.CFUNCTYPE(restype,*args)(p)
U=C.c_uint32;Q=C.c_uint64;S=C.c_int64;P=C.POINTER(U)
def mix(a,b,t):return sum((((a>>i&255)*(256-t)+(b>>i&255)*t)>>8)<<i for i in (0,8,16,24))
def reference(p,c):
    W,H,x,y,w,h,r,a,b,o,tex,axis=c
    for j in range(h):
        for i in range(w):
            dx=max(r-i,i-(w-1-r),0);dy=max(r-j,j-(h-1-r),0)
            if dx*dx+dy*dy>r*r:continue
            n,d=(i,w-1) if axis==0 else (j,h-1)
            color=a if axis==2 or not d else mix(a,b,n*256//d)
            if (i^j)&1:color=mix(color,0xffffff,tex)
            k=(y+j)*W+x+i;p[k]=mix(p[k]&0xffffff,color,o)
    return p
def line_ref(p,c):
    W,H,x,y,x1,y1,color=c;dx=x1-x;dy=y1-y;n=max(abs(dx),abs(dy))
    for i in range(n+1):
        a=x+(abs(dx*i)//n*(-1 if dx<0 else 1) if n else 0)
        b=y+(abs(dy*i)//n*(-1 if dy<0 else 1) if n else 0);p[b*W+a]=color
    return p
def main():
    rng=random.Random(20261229);rows={}
    blend=native(115,S,U,U,U);ease=native(116,S,U);scale=native(117,S,U,U,U)
    raster=native(118,S,P,Q,P);line=native(119,S,P,Q,P)
    for i in range(10000):
        a=rng.getrandbits(32);b=rng.getrandbits(32);t=rng.randrange(257)
        req(blend(a,b,t)==mix(a,b,t),"blend")
    for t in (257,0xffffffff):req(blend(0,0,t)==-22,"blend invalid")
    rows["rgba_mix"]=10002
    old=-1
    for t in range(65537):
        exp=(t*t*(196608-2*t))>>32
        val=ease(t);req(val==exp and val>=old,"ease");old=val
    req(ease(65537)==-22 and ease(0xffffffff)==-22,"ease invalid")
    rows["smoothstep_q16"]=65539
    for i in range(10000):
        w=rng.getrandbits(32);m=rng.randrange(1,2**32);v=rng.randrange(m+1)
        req(scale(w,v,m)==w*v//m,"scale")
    for w,v,m in ((1,1,0),(1,2,1),(0xffffffff,0xffffffff,0xffffffff)):
        req(scale(w,v,m)==(-22 if v>m or not m else w*v//m),"scale edge")
    rows["scale"]=10003
    for i in range(1200):
        W,H=rng.randrange(1,35),rng.randrange(1,35);x=rng.randrange(W);y=rng.randrange(H)
        w=rng.randrange(1,W-x+1);h=rng.randrange(1,H-y+1);r=rng.randrange(min(w,h)//2+1)
        c=[W,H,x,y,w,h,r,rng.randrange(1<<24),rng.randrange(1<<24),rng.randrange(257),rng.randrange(33),rng.randrange(3)]
        bg=[rng.randrange(1<<24) for _ in range(W*H)]
        buf=(U*(W*H+2))(0xdeadbeef,*bg,0xcafebabe);ptr=C.cast(C.byref(buf,4),P)
        req(raster(ptr,W*H,(U*12)(*c))==0,"raster status")
        req(list(buf)==[0xdeadbeef,*reference(bg,c),0xcafebabe],f"raster oracle {c}")
    c=[12,10,1,2,9,7,3,0x123456,0x654321,192,10,1]
    for index,val in ((0,0),(1,1025),(2,0xffffffff),(3,10),(4,0),(5,10),(6,4),(7,0xffffffff),(8,0x1000000),(9,257),(10,33),(11,3)):
        b=(U*120)(*([7]*120));bad=c.copy();bad[index]=val
        req(raster(b,120,(U*12)(*bad))==-22 and list(b)==[7]*120,f"invalid raster {index}")
    b=(U*120)();req(raster(b,119,(U*12)(*c))==-22 and raster(None,120,(U*12)(*c))==-22 and raster(b,120,None)==-22,"raster pointer/count")
    rows["rounded_raster"]=1215
    for i in range(1500):
        W,H=rng.randrange(1,55),rng.randrange(1,55)
        c=[W,H,rng.randrange(W),rng.randrange(H),rng.randrange(W),rng.randrange(H),rng.randrange(1<<24)]
        buf=(U*(W*H+2))(0xdeadbeef,*([7]*(W*H)),0xcafebabe);ptr=C.cast(C.byref(buf,4),P)
        req(line(ptr,W*H,(U*7)(*c))==0,"line status")
        req(list(buf)==[0xdeadbeef,*line_ref([7]*(W*H),c),0xcafebabe],f"line oracle {c}")
    c=[12,10,1,2,9,7,0x123456]
    for i,v in ((0,0),(1,1025),(2,12),(3,10),(4,12),(5,10),(6,0xff000000)):
        b=(U*120)(*([7]*120));bad=c.copy();bad[i]=v
        req(line(b,120,(U*7)(*bad))==-22 and list(b)==[7]*120,f"invalid line {i}")
    b=(U*120)();req(line(None,120,(U*7)(*c))==-22 and line(b,119,(U*7)(*c))==-22 and line(b,120,None)==-22,"line pointer/count")
    rows["line"]=1510
    from demo import W,H,N,S as SIZE,scene,graph,rect
    exe=HERE/"fixtures"/"graphics-demo"
    framehash=[]
    for t in (0,1,16384,32768,49152,65535,65536):
        q=subprocess.run([exe],input=struct.pack("<I",t),capture_output=True,timeout=10)
        req(q.returncode==0 and not q.stderr and len(q.stdout)==SIZE,"native frame")
        expected=[0]*N
        for c in scene():reference(expected,c)
        e=ease(t);w=320*e//65536
        if w:
            col=mix(0x758eaa,0xb96b86,e>>8)
            reference(expected,rect(32,54,w,19,min(w//2,9),col,0xc4a7e0,256,8,0))
        for c in graph():line_ref(expected,c)
        req(q.stdout==struct.pack("<"+"I"*N,*expected),f"native frame pixels {t}")
        framehash.append(hashlib.sha256(q.stdout).hexdigest())
    for input in (b"",b"x",bytes(5),struct.pack("<I",65537),struct.pack("<I",0xffffffff)):
        q=subprocess.run([exe],input=input,capture_output=True,timeout=10)
        req(q.returncode==1 and not q.stdout,"invalid frame")
    rows["sdk_linked_native_frames"]=12
    rows["frame_sha256"]=framehash
    # Reframe each of the nine canonical-compatible legacy requests with
    # the extended catalog and prove unchanged native native-linked bytes.
    import tarfile,tempfile
    cat=(HERE/"fixtures"/"graphics.pzc").read_bytes()
    with tarfile.open(ROOT/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        old=member("catalogs/catalog.pzc")
        req(cat[24:24+56*20]==old[24:24+56*20],"unchanged old catalog descriptors")
        req(cat[24+56*25:24+56*25+len(old)-24-56*20]==old[24+56*20:],"unchanged old payload")
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        names=("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint")
        for n in names:
            wire=member("requests/"+n+".pzs")
            ln=struct.unpack_from("<I",wire,12)[0]
            new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            q=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            req(q.returncode==0 and q.stdout==member("examples/"+n),"legacy compatibility "+n)
        rows["legacy_sdk_rebuilds"]=len(names)
    return rows
if __name__=="__main__":
    rows=main();print(rows,flush=True)
    Path(sys.argv[1]).write_text(json.dumps(rows,indent=2)+"\n")
