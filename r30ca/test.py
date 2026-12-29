"""Independent Python oracles; machine code executed under RX memory."""
import ctypes as C,mmap,random,json,struct,sys,tarfile,tempfile,subprocess,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
P=C.c_void_p;Q=C.c_uint64;U=C.c_uint32;S=C.c_int64
maps=[]
def native(i,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),C.c_size_t(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def state(s,c,a,clip):
    raw=s.encode();cl=clip.encode();return struct.pack("<4I",len(raw),c,a,len(cl))+bytes(16)+raw+bytes(1024-len(raw))+cl+bytes(1024-len(cl))
def read(b):
    n,c,a,k=struct.unpack_from("<4I",b);return b[32:32+n].decode(),c,a,b[1056:1056+k].decode()
def oracle(s,c,a,clip,op,shift,t):
    lo,hi=sorted((c,a))
    if op<=4:
        n={1:lo if not shift and lo!=hi else max(0,c-1),2:hi if not shift and lo!=hi else min(len(s),c+1),3:0,4:len(s)}[op]
        return s,n,a if shift else n,clip
    if op==5:return s,len(s),0,clip
    if op==9:return s,c,a,s[lo:hi] if lo!=hi else clip
    if op==10:
        if lo==hi:return s,c,a,clip
        clip=s[lo:hi]
    if op==7 and lo==hi:
        if not lo:return s,c,a,clip
        lo-=1
    if op==8 and lo==hi:
        if hi==len(s):return s,c,a,clip
        hi+=1
    if op==11:
        if not clip:return s,c,a,clip
        t=clip
    elif op!=6:t=""
    result=s[:lo]+t+s[hi:]
    if len(result.encode())>1024:return None
    return result,lo+len(t),lo+len(t),clip
def main():
    rng=random.Random(30131);rows={}
    edit=native(131,P,Q,U,U,P,Q);key=native(132,U,U)
    pool=["a","Z","é","Ω","中","😀","\u0301","\x00"," "]
    count=0
    for seq in range(250):
        s="".join(rng.choices(pool,k=rng.randrange(20)));c=rng.randrange(len(s)+1);a=rng.randrange(len(s)+1);clip="".join(rng.choices(pool,k=rng.randrange(20)))
        b=C.create_string_buffer(bytes([0x55])+state(s,c,a,clip)+bytes([0xaa]),2082)
        for _ in range(80):
            op=rng.randrange(1,12);shift=rng.randrange(2) if op<=4 else 0;t="".join(rng.choices(pool,k=rng.randrange(10))) if op==6 else "";raw=t.encode();inp=C.create_string_buffer(raw) if raw else None
            expected=oracle(s,c,a,clip,op,shift,t);before=b.raw
            actual=edit(C.byref(b,1),2080,op,shift,inp,len(raw))
            if expected is None:assert actual==-28 and b.raw==before,(seq,op,actual,len(s.encode()),len(clip.encode()),c,a,len(t.encode()),b.raw==before)
            else:
                assert actual==0,(seq,op,s,c,a,clip,t,actual)
                assert read(b.raw[1:-1])==expected,(op,s,c,a,clip,t,read(b.raw[1:-1]),expected)
                s,c,a,clip=expected
            assert b.raw[0]==0x55 and b.raw[-1]==0xaa
            count+=1
    rows["editor_state_transitions"]=count
    for raw,op,shift,ins,n,size,e in [
        (state("abc",0,0,""),0,0,None,0,2080,-22),
        (state("abc",0,0,""),1,2,None,0,2080,-22),
        (state("abc",0,0,""),5,1,None,0,2080,-22),
        (state("abc",4,0,""),1,0,None,0,2080,-34),
        (state("abc",0,4,""),1,0,None,0,2080,-34),
        (state("abc",0,0,""),1,0,None,0,2079,-22),
        (state("abc",0,0,""),6,0,C.create_string_buffer(b"\xff"),1,2080,-84),
        (state("a"*1024,0,0,""),6,0,C.create_string_buffer(b"b"),1,2080,-28),
        (state("a"*1024,0,0,"b"),11,0,None,0,2080,-28),
        (state("abc",0,0,""),6,0,None,1,2080,-22),
        (state("abc",0,0,""),1,0,C.create_string_buffer(b"b"),1,2080,-22),
        (state("abc",0,0,"")[:32]+b"\xff"+state("abc",0,0,"")[33:],1,0,None,0,2080,-84),
        (state("abc",0,0,"x")[:1056]+b"\xff"+state("abc",0,0,"x")[1057:],1,0,None,0,2080,-84)]:
        b=C.create_string_buffer(raw,2080);assert edit(b,size,op,shift,ins,n)==e and b.raw==raw
    b=C.create_string_buffer(state("abc",0,0,""),2080);before=b.raw
    assert edit(b,2080,6,0,C.byref(b,32),1)==-22 and b.raw==before
    rows["editor_refusals"]=14
    for sym in list(range(256))+[0xff51,0xff53,0xff50,0xff57,0xff08,0xffff,0xff0d,0x1001f600]:
        for flags in range(256):
            exp=0
            if not flags&0xe8:
                if flags&4:exp={97:5,99:9,120:10,118:11}.get(sym|32,0)
                elif sym in (0xff51,0xff53,0xff50,0xff57):exp={0xff51:1,0xff53:2,0xff50:3,0xff57:4}[sym]|((flags&1)<<8)
                elif sym in (0xff08,0xffff):exp={0xff08:7,0xffff:8}[sym]
                elif 32<=sym<=126:exp=(sym<<32)|0x10006
            assert key(sym,flags)==exp,(sym,flags,key(sym,flags),exp)
    rows["keysym_mapping"]=264*256
    root=HERE.parent;base=(root/"r30c/fixtures/text.pzc").read_bytes();cat=(HERE/"fixtures/editable.pzc").read_bytes()
    assert cat[24:24+56*36]==base[24:24+56*36]
    assert cat[24+56*38:24+56*38+len(base)-24-56*36]==base[24+56*36:]
    with tarfile.open(root/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer")):
            rebuild((root/d/"fixtures"/(n+".pzs")).read_bytes(),(root/d/"fixtures"/n).read_bytes())
    rows["legacy_exact_rebuilds"]=13
    return rows
if __name__=="__main__":
    r=main();print(r);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
