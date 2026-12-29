"""Official Unicode 15.1 test vectors + independent lookback oracle, native RX execution."""
import ctypes as C,mmap,random,json,struct,sys,subprocess,tarfile,tempfile,hashlib
from pathlib import Path
from ucd_data import properties
HERE=Path(__file__).resolve().parent
P=C.c_void_p;Q=C.c_uint64;U=C.c_uint32;S=C.c_int64
maps=[]
def native(i,*args):
    b=(HERE/"fixtures"/f"{i}.bin").read_bytes();m=mmap.mmap(-1,len(b),prot=mmap.PROT_READ|mmap.PROT_WRITE);m.write(b)
    p=C.addressof(C.c_char.from_buffer(m));assert C.CDLL(None).mprotect(P(p),C.c_size_t(len(b)),5)==0
    maps.append(m);return C.CFUNCTYPE(S,*args)(p)
def vectors():
    for line in (HERE/"ucd/break-test.txt").read_text().splitlines():
        if line.startswith("#") or not line:continue
        parts=line.split();seq=[int(x,16) for x in parts[1::2]]
        bounds=[i for i,x in enumerate(parts[::2]) if x=="÷"]
        yield "".join(map(chr,seq)),bounds,line
def oracle(s,props):
    p=[props[ord(c)] for c in s];g=[x&15 for x in p];b=[0]
    for i in range(1,len(s)):
        l,r=g[i-1],g[i]
        if l==1 and r==2:continue
        if l in (1,2,3) or r in (1,2,3):b.append(i);continue
        if l==9 and r in (9,10,12,13):continue
        if l in (10,12) and r in (10,11):continue
        if l in (11,13) and r==11:continue
        if r in (4,5,8) or l==7:continue
        if p[i]&96==32:
            j=i-1;link=False
            while j>=0 and p[j]&96 in (64,96):
                link|=p[j]&96==96;j-=1
            if link and j>=0 and p[j]&96==32:continue
        if p[i]&16 and l==5:
            j=i-2
            while j>=0 and g[j]==4:j-=1
            if j>=0 and p[j]&16:continue
        if r==6:
            j=i-1
            while j>=0 and g[j]==6:j-=1
            if (i-1-j)%2:continue
        b.append(i)
    if s:b.append(len(s))
    return b
def pair_offsets(s,b):
    offsets=[0]
    for ch in s:offsets.append(offsets[-1]+len(ch.encode()))
    return [(offsets[i],i) for i in b]
def main():
    props=properties();data=(HERE/"fixtures/grapheme.pzg").read_bytes();tab=C.create_string_buffer(data)
    lookup=native(134,P,Q,U);seg=native(135,P,Q,P,Q,P,Q)
    rows={}
    for c in range(0x110000):
        e=-22 if 0xd800<=c<=0xdfff else props[c]
        assert lookup(tab,len(data),c)==e,(hex(c),lookup(tab,len(data),c),e)
    rows["all_codepoint_properties"]=0x110000
    def check(s,b,context):
        raw=s.encode();src=C.create_string_buffer(raw);n=len(b)
        assert seg(src,len(raw),tab,len(data),None,0)==n,context
        buf=(C.c_uint64*(n+2))(*([0xabababababababab]*(n+2)))
        actual=seg(src,len(raw),tab,len(data),C.byref(buf,8),n)
        assert actual==n,(context,actual,n)
        got=list(struct.iter_unpack("<II",bytes(buf)[8:-8]))
        assert got==pair_offsets(s,b),(context,got,pair_offsets(s,b))
        assert buf[0]==buf[-1]==0xabababababababab
    n=0
    for s,b,ctx in vectors():
        assert oracle(s,props)==b,ctx
        check(s,b,ctx);n+=1
    rows["official_break_vectors"]=n
    rng=random.Random(30135)
    groups={}
    for i,p in enumerate(props):
        if not 0xd800<=i<=0xdfff:groups.setdefault(p,[]).append(i)
    keys=sorted(groups)
    for i in range(18000):
        s="".join(chr(rng.choice(groups[rng.choice(keys)])) for _ in range(rng.randrange(36)))
        check(s,oracle(s,props),repr(s))
    rows["randomized_property_balanced_sequences"]=18000
    for s in ("","a"*65536,"\u0301"*32768,"🇮🇳"*8192,"ক্"+"ষ"*100,"👩\u200d❤️\u200d💋\u200d👨","\r\n","a\x00b"):
        check(s,oracle(s,props),repr(s[:20]))
    rows["length_and_script_edges"]=8
    out=(C.c_uint64*10)(*([0x1234567890abcdef]*10));before=bytes(out)
    for raw in (b"\xff",b"a\xff",b"\xc0\xaf",b"\xed\xa0\x80",b"\xf4\x90\x80\x80",b"abc\xe2\x82"):
        src=C.create_string_buffer(raw)
        assert seg(src,len(raw),tab,len(data),out,10)==-84 and bytes(out)==before
    src=C.create_string_buffer(b"ab");bad=C.create_string_buffer(b"x"+data[1:])
    for ptr,n,tp,tn,dst,cap,err in [
      (src,2,tab,len(data),out,2,-28),(src,2,tab,len(data),out,0,-22),(src,2,tab,len(data),None,1,-22),
      (None,1,tab,len(data),out,10,-22),(src,65537,tab,len(data),out,10,-22),
      (src,2,tab,len(data)-1,out,10,-22),(src,2,bad,len(data),out,10,-22),
      (src,2,tab,len(data),src,3,-22),(src,2,tab,len(data),tab,3,-22),(src,2,tab,len(data),out,65538,-22)]:
        assert seg(ptr,n,tp,tn,dst,cap)==err and bytes(out)==before
    rows["segmentation_refusals"]=16
    action=native(136,P,Q,U,U,P,Q)
    class Desc(C.Structure):_fields_=[("table",P),("table_len",Q),("insert",P),("insert_len",Q)]
    def state(s,c,a,clip):
        raw=s.encode();cl=clip.encode()
        return struct.pack("<4I",len(raw),c,a,len(cl))+bytes(16)+raw+bytes(1024-len(raw))+cl+bytes(1024-len(cl))
    def read(b):
        n,c,a,k=struct.unpack_from("<4I",b);return b[32:32+n].decode(),c,a,b[1056:1056+k].decode()
    def edit_ref(s,c,a,clip,kind,shift,t):
        b=oracle(s,props);ci=b.index(c);ai=b.index(a);lo,hi=sorted((c,a))
        if kind<=4:
            dest={1:min(c,a) if not shift and c!=a else b[max(0,ci-1)],2:max(c,a) if not shift and c!=a else b[min(len(b)-1,ci+1)],3:0,4:len(s)}[kind]
            return s,dest,a if shift else dest,clip
        if kind==5:return s,len(s),0,clip
        if kind==9:return s,c,a,s[lo:hi] if lo!=hi else clip
        if kind==10:
            if lo==hi:return s,c,a,clip
            clip=s[lo:hi]
        if kind==7 and lo==hi:
            if ci==0:return s,c,a,clip
            lo=b[ci-1]
        if kind==8 and lo==hi:
            if ci==len(b)-1:return s,c,a,clip
            hi=b[ci+1]
        if kind==11:
            if not clip:return s,c,a,clip
            t=clip
        elif kind!=6:t=""
        res=s[:lo]+t+s[hi:]
        if len(res.encode())>1024:return None
        at=lo+len(t);at=next(x for x in oracle(res,props) if x>=at)
        return res,at,at,clip
    def operate(buf,op,shift,raw=b""):
        inp=C.create_string_buffer(raw) if raw else None
        d=Desc(C.addressof(tab),len(data),C.addressof(inp) if inp else None,len(raw))
        return action(buf,2080,op,shift,C.byref(d),32)
    # Every official vector: navigate across each cluster in both directions, shift select, delete/backspace.
    n=0
    for s,b,ctx in vectors():
        for lo,hi in zip(b,b[1:]):
            for op,start,end in ((1,hi,lo),(2,lo,hi),(7,hi,lo),(8,lo,lo)):
                raw=state(s,start,start,"");buf=C.create_string_buffer(raw,2080)
                assert operate(buf,op,0)==0,(ctx,op,start)
                assert read(buf.raw)==edit_ref(s,start,start,"",op,0,""),(ctx,op,start,read(buf.raw),edit_ref(s,start,start,"",op,0,""))
                n+=1
            for op,start in ((1,hi),(2,lo)):
                buf=C.create_string_buffer(state(s,start,start,""),2080)
                assert operate(buf,op,1)==0 and read(buf.raw)==edit_ref(s,start,start,"",op,1,""),(ctx,op,start)
                n+=1
    rows["official_boundary_edit_actions"]=n
    pool=["a","e\u0301","ক্","ষ","বাংলা","👩\u200d❤️\u200d💋\u200d👨","🇮🇳","🇺","\u0300","\r\n","각","‍","😀","\x00"]
    n=0
    for _ in range(250):
        s="".join(rng.choices(pool,k=rng.randrange(12)));b=oracle(s,props);c=rng.choice(b);a=rng.choice(b);clip="".join(rng.choices(pool,k=rng.randrange(4)))
        buf=C.create_string_buffer(b"\x55"+state(s,c,a,clip)+b"\xaa",2082)
        for __ in range(60):
            op=rng.randrange(1,12);shift=rng.randrange(2) if op<=4 else 0;t="".join(rng.choices(pool,k=rng.randrange(4))) if op==6 else ""
            before=buf.raw;expect=edit_ref(s,c,a,clip,op,shift,t);result=operate(C.byref(buf,1),op,shift,t.encode())
            if expect is None:assert result==-28 and buf.raw==before,(op,result)
            else:
                assert result==0,(s,c,a,clip,op,shift,t,result)
                assert read(buf.raw[1:-1])==expect,(repr(s),c,a,op,shift,repr(t),read(buf.raw[1:-1]),expect)
                s,c,a,clip=expect
            assert buf.raw[0]==0x55 and buf.raw[-1]==0xaa
            n+=1
    rows["randomized_grapheme_editor_actions"]=n
    for s,c,a,clip,op,raw,e in [
        ("e\u0301",1,1,"",1,b"",-34),("e\u0301",0,1,"",9,b"",-34),
        ("a",2,0,"",2,b"",-34),("a",0,0,"",6,b"\xff",-84),
        ("a"*1024,0,0,"",6,b"x",-28),("a"*1024,0,0,"x",11,b"",-28)]:
        before=state(s,c,a,clip);buf=C.create_string_buffer(before,2080)
        assert operate(buf,op,0,raw)==e and buf.raw==before,(s,c,a,op,e)
    rows["grapheme_editor_refusals"]=6
    for ptr,ln,cp in ((None,len(data),0),(tab,len(data)-1,0),(tab,len(data),0x110000),(bad,len(data),0),(tab,len(data),0xffffffff)):
        assert lookup(ptr,ln,cp)==-22
    rows["property_refusals"]=5
    # Real native segmentation CLI; raw UTF-8 stdin, LE byte/scalar pairs stdout.
    exe=HERE/"fixtures/grapheme-offsets";n=0
    for s,b,_ in vectors():
        p=subprocess.run([exe],input=s.encode(),capture_output=True,timeout=3)
        assert p.returncode==0 and list(struct.iter_unpack("<II",p.stdout))==pair_offsets(s,b)
        n+=1
    for s in ("","a"*65536,"\u0301"*32768,"🇮🇳"*8192,"ক্"+"ষ"*100):
        p=subprocess.run([exe],input=s.encode(),capture_output=True,timeout=3)
        assert p.returncode==0 and list(struct.iter_unpack("<II",p.stdout))==pair_offsets(s,oracle(s,props));n+=1
    for raw in (b"\xff",b"a\xff",b"\xf4\x90\x80\x80",b"a"*65537):
        p=subprocess.run([exe],input=raw,capture_output=True,timeout=3);assert p.returncode==2 and not p.stdout;n+=1
    p=subprocess.run([exe,"extra"],capture_output=True,timeout=3);assert p.returncode==1 and not p.stdout;n+=1
    rows["native_offset_cli"]=n
    root=HERE.parent;base=(root/"r30ca/fixtures/editable.pzc").read_bytes();cat=(HERE/"fixtures/grapheme.pzc").read_bytes()
    assert cat[24:24+56*38]==base[24:24+56*38]
    assert cat[24+56*42:24+56*42+len(base)-24-56*38]==base[24+56*38:]
    with tarfile.open(root/"r26g/dist/project-zero-sdk-1.1.0-lab.1-linux-x86_64.tar.gz","r:gz") as tf,tempfile.TemporaryDirectory() as td:
        def member(name):return tf.extractfile(next(n for n in tf.getnames() if n==name or n.endswith("/"+name))).read()
        sdk=Path(td)/"sdk";sdk.write_bytes(member("bin/pz-sdk"));sdk.chmod(0o700)
        def rebuild(wire,expected):
            ln=struct.unpack_from("<I",wire,12)[0];new=wire[:12]+struct.pack("<I",len(cat))+wire[16:40]+cat+wire[40+ln:]
            p=subprocess.run([sdk,hashlib.sha256(cat).hexdigest()],input=new,capture_output=True,timeout=10)
            assert p.returncode==0 and p.stdout==expected
        for n in ("exportquery-v10","exportquery-v11","native-relay","service-probe","note-mirror","textcount","signal-panel","text-summary","text-fingerprint"):
            rebuild(member("requests/"+n+".pzs"),member("examples/"+n))
        for d,n in (("r30a","graphics-demo"),("r30b","surface-demo"),("r30c","text-editor"),("r30c","text-renderer"),("r30ca","native-editor")):
            rebuild((root/d/"fixtures"/(n+".pzs")).read_bytes(),(root/d/"fixtures"/n).read_bytes())
    rows["legacy_exact_rebuilds"]=14
    return rows
if __name__=="__main__":
    r=main();print(r,flush=True);Path(sys.argv[1]).write_text(json.dumps(r,indent=2)+"\n")
